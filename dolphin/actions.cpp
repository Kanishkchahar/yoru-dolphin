#include <KAbstractFileItemActionPlugin>
#include <KFileItemListProperties>
#include <KFileItem>
#include <KPluginFactory>
#include <QApplication>
#include <QClipboard>
#include <QCryptographicHash>
#include <QDir>
#include <QFutureWatcher>
#include <QImageReader>
#include <QImageWriter>
#include <QMenu>
#include <QMessageBox>
#include <QProcess>
#include <QStandardPaths>
#include <QtConcurrentRun>

namespace {
void report(QWidget* parent, const QString& message)
{
    auto box = new QMessageBox(QMessageBox::Information, "Yoru Tools", {}, QMessageBox::Ok, parent);
    box->setTextFormat(Qt::PlainText);
    box->setText(message);
    box->setTextInteractionFlags(Qt::TextSelectableByMouse | Qt::TextSelectableByKeyboard);
    box->setAttribute(Qt::WA_DeleteOnClose);
    box->open();
}

void launch(QWidget* parent, const QString& program, const QStringList& args)
{
    if (!QProcess::startDetached(program, args, QDir::homePath()))
        report(parent, "Could not launch " + program);
}

#ifdef YORU_MENU
// The watcher can disappear with its window. Workers own only copied paths.
template<typename Task>
void background(QWidget* parent, Task task)
{
    auto watcher = new QFutureWatcher<QString>(parent);
    QObject::connect(watcher, &QFutureWatcher<QString>::finished, watcher, [parent, watcher] {
        report(parent, watcher->result());
        watcher->deleteLater();
    });
    watcher->setFuture(QtConcurrent::run(std::move(task)));
}

QString checksum(const QString& path)
{
    QFile file(path);
    QCryptographicHash hash(QCryptographicHash::Sha256);
    if (!file.open(QIODevice::ReadOnly) || !hash.addData(&file))
        return "Cannot read " + path;
    return "SHA-256\n" + QString::fromLatin1(hash.result().toHex());
}

QString convert(const QString& path, const QByteArray& format)
{
    QImageReader reader(path);
    reader.setAutoTransform(true);
    const auto image = reader.read();
    if (image.isNull())
        return reader.errorString();
    const QFileInfo source(path);
    const QString target = source.absolutePath() + "/" + source.completeBaseName() + "." + QString::fromLatin1(format);
    // Never replace the input or another file, even if two conversions race.
    QFile output(target);
    if (!output.open(QIODevice::WriteOnly | QIODevice::NewOnly))
        return "Could not create " + target + "\n" + output.errorString();
    QImageWriter writer(&output, format);
    if (!writer.write(image) || !output.flush()) {
        output.remove();
        return "Conversion failed. " + writer.errorString();
    }
    return "Saved " + target;
}

QString repositoryRoot(QString path)
{
    QDir dir(path);
    do {
        if (dir.exists(".git"))
            return dir.absolutePath();
    } while (dir.cdUp());
    return {};
}
#endif
}

class YoruActions : public KAbstractFileItemActionPlugin {
    Q_OBJECT
public:
    YoruActions(QObject* parent, const QVariantList&) : KAbstractFileItemActionPlugin(parent) {}

    QList<QAction*> actions(const KFileItemListProperties& selection, QWidget* parent) override
    {
        if (!parent || !selection.isLocal() || QCoreApplication::applicationName() != "dolphin")
            return {};
        const auto items = selection.items();
        if (items.isEmpty())
            return {};
        const auto item = items.first();
        const bool single = items.size() == 1;
        const QString path = item.url().toLocalFile();
        if (path.isEmpty())
            return {};
        auto menu = new QMenu("Yoru Tools", parent);
        connect(this, &QObject::destroyed, menu, &QObject::deleteLater);
        menu->setIcon(QIcon::fromTheme("org.kde.dolphin"));
        auto window = parent->window();
        const auto add = [menu, window](const QString& name, const QString& icon, const QString& exe, const QStringList& args) {
            const auto program = QStandardPaths::findExecutable(exe);
            if (!program.isEmpty())
                menu->addAction(QIcon::fromTheme(icon, QIcon::fromTheme("text-x-generic")), name, [=] { launch(window, program, args); });
        };
#ifdef YORU_SIZES
        if (single && item.isDir())
            add("Explore Folder Sizes", "filelight", "filelight", {path});
#endif
#ifdef YORU_MENU
        QStringList paths;
        for (const auto& entry : items)
            paths << entry.url().toLocalFile();
        menu->addAction(QIcon::fromTheme("edit-copy"), single ? "Copy Full Path" : "Copy Full Paths",
                        [paths] { QApplication::clipboard()->setText(paths.join('\n')); });
        if (single) {
            const QString dir = item.isDir() ? path : QFileInfo(path).absolutePath();
            add("Open in Kitty", "utilities-terminal", "kitty", {"--directory", dir});
            add("Open in VS Code", "vscode", "code", {path});
            if (!QStandardPaths::findExecutable("nvim").isEmpty())
                add("Open in Neovim", "nvim", "kitty", {"--directory", dir, "nvim", "--", path});
            menu->addAction(QIcon::fromTheme("folder-open"), "Open Git Root", [=] {
                const QString root = repositoryRoot(dir);
                if (root.isEmpty())
                    report(window, "No Git repository found for this item.");
                else
                    launch(window, "dolphin", {root});
            });
            if (item.isRegularFile() && !item.isLink()) {
                menu->addAction(QIcon::fromTheme("document-encrypt"), "Calculate SHA-256", [=] {
                    background(window, [path] { return checksum(path); });
                });
                if (item.mimetype().startsWith("image/")) {
                    auto formats = QImageWriter::supportedImageFormats();
                    for (const QByteArray& format : {QByteArray("png"), QByteArray("jpg"), QByteArray("webp")}) {
                        if (!formats.contains(format) || QFileInfo(path).suffix().toLower() == QString::fromLatin1(format))
                            continue;
                        menu->addAction(QIcon::fromTheme("image-x-generic"), "Save Copy as " + QString::fromLatin1(format.toUpper()),
                                        [=] { background(window, [=] { return convert(path, format); }); });
                    }
                }
            }
        }
#endif
        if (menu->isEmpty()) {
            delete menu;
            return {};
        }
        return {menu->menuAction()};
    }
};

K_PLUGIN_CLASS_WITH_JSON(YoruActions, "actions.json")
#include "actions.moc"
