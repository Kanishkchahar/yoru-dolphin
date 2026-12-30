// Folder badges are view decorations. No per-directory files are needed.
#include <KCoreDirLister>
#include <KFileItem>
#include <KOverlayIconPlugin>
#include <QCoreApplication>
#include <QCache>
#include <QFileSystemWatcher>
#include <QFutureWatcher>
#include <QIcon>
#include <QTimer>
#include <QUrl>
#include <QtConcurrentRun>
#include "badges.h"

namespace {
QString folderBadge(const QString& name)
{
    if (name == "src")
        return "yoru-source";
    if (name == ".git")
        return "yoru-branch";
    if (name == "build")
        return "yoru-build";
    if (name == "node_modules")
        return "yoru-modules";
    return {};
}

#if defined(YORU_GIT) || defined(YORU_PROJECTS)
// Batch visible items per directory. Each lookup returns immediately, and
// KIO gets a notification only when the badge really changed.
class DirectoryBadges final : public QObject {
    QString parentPath;
    KOverlayIconPlugin* plugin;
    QSet<QString> folders, files;
    QHash<QString, QStringList> badges;
    QTimer timer;
    QFileSystemWatcher changes;
    QFutureWatcher<Yoru::Badges> worker;
    bool scanning = false;
    bool pending = false;

    void schedule()
    {
        if (!timer.isActive())
            timer.start();
    }

    void update()
    {
        if (scanning) {
            pending = true;
            return;
        }
        scanning = true;
        worker.setFuture(QtConcurrent::run(Yoru::scan, parentPath, folders, files));
    }

    void finished()
    {
        scanning = false;
        const auto result = worker.result();
        QDir dir(parentPath);
        QSet<QString> changed;
        for (auto it = badges.cbegin(); it != badges.cend(); ++it)
            if (it.value() != result.icons.value(it.key()))
                changed.insert(it.key());
        for (auto it = result.icons.cbegin(); it != result.icons.cend(); ++it)
            if (it.value() != badges.value(it.key()))
                changed.insert(it.key());
        badges = result.icons;
        for (const auto& name : changed)
            Q_EMIT plugin->overlaysChanged(QUrl::fromLocalFile(dir.filePath(name)), badges.value(name));

        // Bound the number of watches even in very large checkouts. Watch
        // the Git directory too, since staging replaces the index by rename.
        QStringList watch;
        if (!result.gitDirectory.isEmpty()) {
            watch << result.gitDirectory << parentPath;
            for (const auto& name : files) {
                if (watch.size() >= 128)
                    break;
                watch << dir.filePath(name);
            }
        }
        for (const auto& name : folders) {
            if (watch.size() >= 160)
                break;
            watch << dir.filePath(name);
        }
        QStringList obsolete;
        for (const auto& existing : changes.directories() + changes.files())
            if (!watch.removeAll(existing))
                obsolete << existing;
        if (!obsolete.isEmpty())
            changes.removePaths(obsolete);
        if (!watch.isEmpty())
            changes.addPaths(watch);
        if (pending) {
            pending = false;
            schedule();
        }
    }

public:
    DirectoryBadges(const QString& path, KOverlayIconPlugin* owner)
        : parentPath(path), plugin(owner)
    {
        timer.setSingleShot(true);
        timer.setInterval(130);
        connect(&timer, &QTimer::timeout, this, &DirectoryBadges::update);
        connect(&worker, &QFutureWatcher<Yoru::Badges>::finished, this, &DirectoryBadges::finished);
        connect(&changes, &QFileSystemWatcher::fileChanged, this, &DirectoryBadges::schedule);
        connect(&changes, &QFileSystemWatcher::directoryChanged, this, &DirectoryBadges::schedule);
    }

    QStringList lookup(const QString& name, bool folder)
    {
        auto& group = folder ? folders : files;
        if (!group.contains(name)) {
            group.insert(name);
            schedule();
        }
        return badges.value(name);
    }
};
#endif
}

class YoruOverlays final : public KOverlayIconPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.kde.overlayicon.yoru" FILE "overlays.json")
#if defined(YORU_GIT) || defined(YORU_PROJECTS)
    QCache<QString, DirectoryBadges> cache{8};
#endif

public:
    QStringList getOverlays(const QUrl& url) override
    {
        if (!url.isLocalFile() || QCoreApplication::applicationName() != "dolphin"
            || QIcon::themeName() != "Yoru-Dolphin")
            return {};
        const auto item = KCoreDirLister::cachedItemForUrl(url);
        if (item.isNull() || item.isLink())
            return {};
        const auto name = url.fileName();
        if (item.isDir()) {
            const auto icon = folderBadge(name);
            if (!icon.isEmpty())
                return {icon};
#ifndef YORU_PROJECTS
            return {};
#endif
        } else {
#ifndef YORU_GIT
            return {};
#endif
        }
#if defined(YORU_GIT) || defined(YORU_PROJECTS)
        const auto path = QFileInfo(url.toLocalFile()).absolutePath();
        if (!cache.contains(path))
            cache.insert(path, new DirectoryBadges(path, this));
        return cache.object(path)->lookup(name, item.isDir());
#else
        return {};
#endif
    }
};

#include "overlays.moc"
