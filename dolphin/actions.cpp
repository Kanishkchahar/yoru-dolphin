#include <KAbstractFileItemActionPlugin>
#include <KFileItemListProperties>
#include <KFileItem>
#include <KPluginFactory>
#include <QApplication>
#include <QClipboard>
#include <QCryptographicHash>
#include <QDir>
#include <QFutureWatcher>
#include <QComboBox>
#include <QDesktopServices>
#include <QDialogButtonBox>
#include <QFormLayout>
#include <QLabel>
#include <QSpinBox>
#include "filetools.h"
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

void exportDialog(QWidget* parent, const QStringList& paths, const QList<QByteArray>& formats)
{
    auto dialog = new QDialog(parent);
    dialog->setAttribute(Qt::WA_DeleteOnClose);
    dialog->setWindowTitle("Export Images");
    auto form = new QFormLayout(dialog);
    form->setContentsMargins(20, 18, 20, 18);
    form->setSpacing(12);
    auto format = new QComboBox;
    for (const QByteArray& type : {QByteArray("webp"), QByteArray("jpg"), QByteArray("png")})
        if (formats.contains(type))
            format->addItem(QString::fromLatin1(type.toUpper()), type);
    form->addRow("Format", format);
    auto size = new QSpinBox;
    size->setRange(0, 32768);
    size->setSpecialValueText("Original size");
    size->setSuffix(" px");
    size->setSingleStep(100);
    form->addRow("Longest side", size);
    auto quality = new QSpinBox;
    quality->setRange(1, 100);
    quality->setValue(82);
    quality->setSuffix("%");
    form->addRow("Quality", quality);
    auto help = new QLabel;
    help->setWordWrap(true);
    help->setMinimumWidth(320);
    auto update = [=] {
        const auto type = format->currentData().toByteArray();
        quality->setEnabled(type != "png");
        QString message = "Saves a copy beside each original. Images keep their proportions and never scale up. ";
        if (type == "png")
            message += "PNG uses lossless compression.";
        else if (type == "jpg")
            message += "JPG replaces transparency with white.";
        else
            message += "Lower quality can reduce file size.";
        help->setText(message + " Animated images use the first frame.");
    };
    QObject::connect(format, &QComboBox::currentIndexChanged, dialog, update);
    update();
    form->addRow(help);
    auto buttons = new QDialogButtonBox(QDialogButtonBox::Cancel);
    buttons->addButton(paths.size() == 1 ? "Export Copy" : QString("Export %1 Copies").arg(paths.size()),
                       QDialogButtonBox::AcceptRole);
    form->addRow(buttons);
    QObject::connect(buttons, &QDialogButtonBox::rejected, dialog, &QDialog::reject);
    QObject::connect(buttons, &QDialogButtonBox::accepted, dialog, [=] {
        const Yoru::ExportOptions options{format->currentData().toByteArray(), size->value(), quality->value(), true};
        dialog->accept();
        background(parent, [paths, options] { return Yoru::exportImages(paths, options); });
    });
    dialog->open();
}

void openGitHub(QWidget* parent, const QString& dir)
{
    auto watcher = new QFutureWatcher<QUrl>(parent);
    QObject::connect(watcher, &QFutureWatcher<QUrl>::finished, watcher, [parent, watcher] {
        const auto url = watcher->result();
        watcher->deleteLater();
        if (!url.isValid())
            report(parent, "No GitHub origin or upstream found for this item.");
        else if (!QDesktopServices::openUrl(url))
            report(parent, "Could not open " + url.toString());
    });
    watcher->setFuture(QtConcurrent::run(Yoru::githubRepository, dir));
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
        bool images = true;
        for (const auto& entry : items) {
            paths << entry.url().toLocalFile();
            images = images && entry.isRegularFile() && !entry.isLink() && entry.mimetype().startsWith("image/");
        }
        menu->addAction(QIcon::fromTheme("edit-copy"), single ? "Copy Full Path" : "Copy Full Paths",
                        [paths] { QApplication::clipboard()->setText(paths.join('\n')); });
        menu->addAction(QIcon::fromTheme("insert-link"), single ? "Copy as Markdown Link" : "Copy as Markdown Links",
                        [paths] {
                            QStringList links;
                            for (const auto& path : paths)
                                links << Yoru::markdownLink(path);
                            QApplication::clipboard()->setText(links.join('\n'));
                        });
        const auto compare = Yoru::compareArguments(paths);
        if (!compare.isEmpty())
            add("Compare in VS Code", "vscode", "code", compare);
        if (single) {
            menu->addSeparator();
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
            if (!QStandardPaths::findExecutable("git").isEmpty())
                menu->addAction(QIcon::fromTheme("internet-web-browser"), "Open on GitHub", [=] { openGitHub(window, dir); });
            if (item.isRegularFile() && !item.isLink()) {
                menu->addAction(QIcon::fromTheme("document-encrypt"), "Calculate SHA-256", [=] {
                    background(window, [path] { return checksum(path); });
                });
            }
        }
        if (single && !item.isLink()) {
            const auto helper = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation)
                + "/yoru-dolphin/tools.py";
            if (QFileInfo(helper).isFile()) {
                auto tool = [&](const QString& title, const QString& icon, const QString& operation) {
                    add(title, icon, "python3", {"-B", helper, operation, path});
                };
                if (item.isDir()) {
                    tool("Find Duplicate Files…", "edit-find", "duplicates");
                    tool("Folder Color…", "folder", "color");
                } else if (images) {
                    tool("Crop, Rotate or Remove Metadata…", "transform-crop", "edit");
                } else if (item.isRegularFile() && item.mimetype().startsWith("video/")
                           && !QStandardPaths::findExecutable("ffmpeg").isEmpty()) {
                    tool("Convert Video…", "video-x-generic", "video");
                }
            }
        }
        if (images) {
            const auto formats = QImageWriter::supportedImageFormats();
            menu->addSeparator();
            menu->addAction(QIcon::fromTheme("transform-scale"), "Resize, Compress or Convert…",
                            [=] { exportDialog(window, paths, formats); });
            if (single) {
                for (const QByteArray& format : {QByteArray("png"), QByteArray("jpg"), QByteArray("webp")}) {
                    if (!formats.contains(format) || QFileInfo(path).suffix().toLower() == QString::fromLatin1(format))
                        continue;
                    menu->addAction(QIcon::fromTheme("image-x-generic"), "Save Copy as " + QString::fromLatin1(format.toUpper()),
                                    [=] { background(window, [=] { return Yoru::exportImages(paths, {format}); }); });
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
