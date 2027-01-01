#pragma once
#include "projects.h"
#include "filetools.h"
#include <QDesktopServices>
#include <QMessageBox>
#include <KUrlNavigator>
#include <QApplication>
#include <QFutureWatcher>
#include <QHBoxLayout>
#include <QMenu>
#include <QScrollArea>
#include <QSettings>
#include <QStandardPaths>
#include <QTimer>
#include <QToolBar>
#include <QToolButton>
#include <QtConcurrentRun>

namespace Yoru {
// Dolphin keeps the visible navigators in the toolbar, outside the tab page.
// Match each full-width status bar to its own navigator in split view.
inline KUrlNavigator* navigator(QWidget* widget, bool active)
{
    auto window = widget->window();
    const int x = widget->mapTo(window, widget->rect().center()).x();
    for (auto nav : window->findChildren<KUrlNavigator*>()) {
        if (!nav->isVisible() || !nav->inherits("DolphinUrlNavigator"))
            continue;
        const int left = nav->mapTo(window, QPoint()).x();
        if (active ? nav->isActive() : (left <= x && x < left + nav->width()))
            return nav;
    }
    return nullptr;
}

#ifdef YORU_PROJECTS
inline QSettings projectSettings()
{
    return QSettings(QStandardPaths::writableLocation(QStandardPaths::ConfigLocation)
                     + "/yoru-dolphin-projects.ini", QSettings::IniFormat);
}

inline void projectMenu(QToolBar* bar)
{
    auto button = new QToolButton(bar);
    button->setObjectName("yoruProjects");
    button->setIcon(QIcon::fromTheme("folder-favorites", QIcon::fromTheme("folder")));
    button->setText("Projects");
    button->setToolTip("Project bookmarks");
    button->setPopupMode(QToolButton::InstantPopup);
    auto menu = new QMenu(button);
    button->setMenu(menu);
    bar->insertWidget(bar->actions().isEmpty() ? nullptr : bar->actions().last(), button);
    QObject::connect(menu, &QMenu::aboutToShow, menu, [menu, bar] {
        menu->clear();
        const auto nav = navigator(bar, true);
        const QString current = nav ? nav->locationUrl().toLocalFile() : QString();
        auto settings = projectSettings();
        const auto pinned = settings.value("pinned").toStringList();
        auto roots = settings.value("roots", QStringList{QDir::homePath() + "/Setup",
                                                       QDir::homePath() + "/Projects"}).toStringList();
        auto toggle = [=](QString key, QStringList list, QString add, QString remove) {
            const bool exists = list.contains(current);
            menu->addAction(exists ? remove : add, [=]() mutable {
                if (exists) list.removeAll(current);
                else list.prepend(current);
                projectSettings().setValue(key, list);
            })->setEnabled(!current.isEmpty());
        };
        toggle("pinned", pinned, "Pin current folder", "Unpin current folder");
        toggle("roots", roots, "Discover projects here", "Stop discovering projects here");
        auto add = [menu, bar](const QString& path) {
            auto name = QDir::home().relativeFilePath(path);
            if (name == ".") name = "Home";
            if (name.startsWith("../")) name = path;
            menu->addAction(QIcon::fromTheme("folder"), name.replace("&", "&&"), [bar, path] {
                if (auto nav = navigator(bar, true))
                    nav->setLocationUrl(QUrl::fromLocalFile(path));
            });
        };
        if (!pinned.isEmpty()) {
            menu->addSection("Pinned");
            for (const auto& path : pinned) add(path);
        }
        menu->addSection("Discovered");
        auto pending = menu->addAction("Looking for projects…");
        pending->setEnabled(false);
        auto watcher = new QFutureWatcher<QStringList>(pending);
        QObject::connect(watcher, &QFutureWatcher<QStringList>::finished, pending, [=] {
            auto found = watcher->result();
            for (const auto& path : pinned) found.removeAll(path);
            pending->setVisible(found.isEmpty());
            pending->setText("No other projects found");
            for (const auto& path : found) add(path);
        });
        watcher->setFuture(QtConcurrent::run(discoverProjects, roots));
    });
}
#endif

#ifdef YORU_GIT
class Branch final : public QToolButton {
    QFutureWatcher<Summary> worker;
    QTimer timer;
    QString path;
    Summary result;
    QWidget* status;
    int ticks = 0;
    bool pending = false;

    QString location() const
    {
        auto nav = navigator(status, false);
        return nav ? nav->locationUrl().toLocalFile() : QString();
    }

    void refresh()
    {
        if (!status->isVisible() || !window()->isActiveWindow() || pending)
            return;
        auto dir = location();
        if (dir != path) {
            path = dir;
            hide();
            result = {};
            ticks = 0;
        }
        if (path.isEmpty()) return;
        if (ticks-- <= 0) {
            ticks = 9;
            pending = true;
            worker.setFuture(QtConcurrent::run(summary, path));
        } else if (!result.root.isEmpty()) {
            display();
        }
    }

    void display()
    {
        if (result.root.isEmpty() || result.branch.isEmpty()) {
            hide();
            return;
        }
        QStringList stats;
        if (!result.scanned) stats << "status unavailable";
        if (result.conflicts) stats << QString("%1 conflicts").arg(result.conflicts);
        if (result.modified) stats << QString("%1 modified").arg(result.modified);
        if (result.staged) stats << QString("%1 staged").arg(result.staged);
        if (result.untracked) stats << QString("%1 untracked").arg(result.untracked);
        if (stats.isEmpty()) stats << "clean";
        if (result.tracking) stats << QString("↑%1  ↓%2").arg(result.ahead).arg(result.behind);
        const auto full = result.branch + "   " + stats.join("   ");
        setToolTip((result.root + "\n" + full).toHtmlEscaped());
        auto label = fontMetrics().elidedText(full, Qt::ElideRight, qMax(64, status->width() - 410));
        setText(label.replace("&", "&&"));
        setVisible(status->width() >= 410);
    }
public:
    Branch(QWidget* parent, QWidget* bar) : QToolButton(parent), status(bar)
    {
        setObjectName("yoruGitStatus");
        setStyleSheet("QToolButton {border:0; background:#352d4c; color:#d9caff; border-radius:7px;"
                      "padding:3px 9px;} QToolButton:hover {background:#473a65;} QToolButton::menu-indicator {image:none;}");
        hide();
        connect(&worker, &QFutureWatcher<Summary>::finished, this, [this] {
            pending = false;
            if (path == location()) {
                result = worker.result();
                display();
            }
        });
        auto menu = new QMenu(this);
        setMenu(menu);
        setPopupMode(QToolButton::InstantPopup);
        connect(menu, &QMenu::aboutToShow, menu, [this, menu] {
            menu->clear();
            if (result.root.isEmpty() || location() != path) return;
            const auto root = result.root;
            menu->addAction("Open Git Root", [this, root] {
                if (auto nav = navigator(status, false))
                    nav->setLocationUrl(QUrl::fromLocalFile(root));
            });
            auto launch = [menu, root](QString title, QString name, QStringList args) {
                auto exe = QStandardPaths::findExecutable(name);
                if (!exe.isEmpty())
                    menu->addAction(title, [=] { QProcess::startDetached(exe, args, root); });
            };
            launch("Open in VS Code", "code", {root});
            launch("Open in Kitty", "kitty", {"--directory", root});
            if (!QStandardPaths::findExecutable("git").isEmpty()) {
                menu->addAction("Open on GitHub", [this, root] {
                    auto watch = new QFutureWatcher<QUrl>(this);
                    connect(watch, &QFutureWatcher<QUrl>::finished, this, [this, watch] {
                        auto url = watch->result();
                        watch->deleteLater();
                        if (!url.isValid() || !QDesktopServices::openUrl(url))
                            QMessageBox::information(this, "Yoru", "No accessible GitHub origin or upstream.");
                    });
                    watch->setFuture(QtConcurrent::run(githubRepository, root));
                });
            }
            menu->addAction("Refresh", [this] { ticks = 0; });
        });
        connect(&timer, &QTimer::timeout, this, &Branch::refresh);
        timer.start(650);
    }
};

inline void gitStatus(QWidget* status)
{
    auto scroll = status->findChild<QScrollArea*>();
    if (!scroll || !scroll->widget()) return;
    auto content = scroll->widget();
    if (auto row = qobject_cast<QHBoxLayout*>(content->layout()))
        row->insertWidget(1, new Branch(content, status));
}
#endif
}
