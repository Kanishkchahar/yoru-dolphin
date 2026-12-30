// Keep the Space shortcut local to the active Dolphin file view.
#include <KIO/PreviewJob>
#include <QAbstractScrollArea>
#include <QApplication>
#include <QDialog>
#include <QFile>
#include <QFontDatabase>
#include <QKeyEvent>
#include <QLabel>
#include <QLocale>
#include <QMimeDatabase>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QScreen>
#include <QShortcut>
#include <QVBoxLayout>
#ifdef YORU_MEDIA
#include <QMediaPlayer>
#include <QVideoWidget>
#include <QAudioOutput>
#endif

namespace {
QLabel* label(const QString& text)
{
    auto result = new QLabel;
    result->setTextFormat(Qt::PlainText);
    result->setText(text);
    result->setAlignment(Qt::AlignCenter);
    return result;
}

void preview(QWidget* view, const KFileItem& item)
{
    auto dialog = new QDialog(view->window());
    dialog->setAttribute(Qt::WA_DeleteOnClose);
    dialog->setObjectName("yoruPreview");
    dialog->setWindowTitle(item.name());
    dialog->setWindowModality(Qt::WindowModal);
    dialog->setStyleSheet(R"(
        QDialog#yoruPreview { background: #1b1a2b; }
        #yoruPreview QLabel { color: #dfdcef; }
        #yoruPreview QLabel#metadata { color: #bfb3de; }
        #yoruPreview QPlainTextEdit { background: #151421; color: #ece6ff; border: 0; padding: 14px; }
        #yoruPreview QPushButton { background: #41365d; color: #f0eaff; border-radius: 8px; padding: 7px 18px; }
        #yoruPreview QPushButton:hover { background: #584977; }
    )");
    auto layout = new QVBoxLayout(dialog);
    layout->setContentsMargins(18, 16, 18, 14);
    layout->setSpacing(12);
    auto area = view->screen()->availableSize();
    const auto size = QSize(860, 590).boundedTo(area * .85);
    const auto bounds = size - QSize(40, 90);
    dialog->resize(size);
    auto close = new QShortcut(QKeySequence(Qt::Key_Space), dialog);
    close->setAutoRepeat(false);
    QObject::connect(close, &QShortcut::activated, dialog, &QDialog::close);
    const auto mime = QMimeDatabase().mimeTypeForName(item.mimetype());
    const auto path = item.url().toLocalFile();
    auto body = label("Loading preview…");
    body->setSizePolicy(QSizePolicy::Ignored, QSizePolicy::Ignored);
    layout->addWidget(body, 1);
    auto footer = new QHBoxLayout;
    auto info = label(mime.comment() + "   ·   " + QLocale().formattedDataSize(item.size()));
    info->setObjectName("metadata");
    footer->addWidget(info);
    footer->addStretch();
    footer->addWidget(label("Space or Esc to close"));
    layout->addLayout(footer);
    if (mime.inherits("text/plain") && !mime.name().startsWith("image/")) {
        QFile file(path);
        if (file.open(QIODevice::ReadOnly)) {
            auto text = new QPlainTextEdit;
            text->setReadOnly(true);
            text->setFont(QFontDatabase::systemFont(QFontDatabase::FixedFont));
            text->setPlainText(QString::fromUtf8(file.read(65536)));
            if (!file.atEnd())
                info->setText(info->text() + "   ·   First 64 KiB");
            body->hide();
            layout->insertWidget(0, text, 1);
        } else {
            body->setText(file.errorString());
        }
    } else {
        KFileItemList items;
        items.append(item);
        auto job = KIO::filePreview(items, bounds);
        job->setScaleType(KIO::PreviewJob::Scaled);
        QObject::connect(job, &KIO::PreviewJob::gotPreview, body, [body, bounds](const KFileItem&, const QPixmap& pixmap) {
            body->setPixmap(pixmap.scaled(bounds, Qt::KeepAspectRatio, Qt::SmoothTransformation));
        });
        QObject::connect(job, &KIO::PreviewJob::failed, body, [body] { body->setText("No preview available for this file."); });
        QObject::connect(dialog, &QObject::destroyed, job, [job] { job->kill(); });
#ifdef YORU_MEDIA
        if (mime.name().startsWith("video/") || mime.name().startsWith("audio/")) {
            auto play = new QPushButton("Play");
            play->setFocusPolicy(Qt::NoFocus);
            play->setAutoDefault(false);
            footer->insertWidget(1, play);
            auto player = new QMediaPlayer(dialog);
            player->setAudioOutput(new QAudioOutput(player));
            QObject::connect(play, &QPushButton::clicked, dialog, [=] {
                if (player->source().isEmpty()) {
                    if (mime.name().startsWith("video/")) {
                        auto video = new QVideoWidget;
                        body->hide();
                        layout->insertWidget(0, video, 1);
                        player->setVideoOutput(video);
                    }
                    player->setSource(QUrl::fromLocalFile(path));
                }
                if (player->isPlaying())
                    player->pause();
                else
                    player->play();
            });
            QObject::connect(player, &QMediaPlayer::playingChanged, play, [play](bool playing) {
                play->setText(playing ? "Pause" : "Play");
            });
            QObject::connect(player, &QMediaPlayer::errorOccurred, info, [info, player] {
                info->setText(player->errorString());
            });
        }
#endif
    }
    dialog->show();
}

class PreviewKeys final : public QObject {
    Q_OBJECT
    QWidget* container;
    KFileItem selected;

private Q_SLOTS:
    void selection(const KFileItemList& items)
    {
        selected = items.size() == 1 ? items.first() : KFileItem();
    }
    void clear() { selected = {}; }

public:
    PreviewKeys(QWidget* view, QAbstractScrollArea* files) : QObject(files), container(files)
    {
        connect(view, SIGNAL(selectionChanged(KFileItemList)), this, SLOT(selection(KFileItemList)));
        connect(view, SIGNAL(urlChanged(QUrl)), this, SLOT(clear()));
        container->installEventFilter(this);
        files->viewport()->installEventFilter(this);
    }
private:
    bool eventFilter(QObject* target, QEvent* event) override
    {
        if (event->type() != QEvent::ShortcutOverride && event->type() != QEvent::KeyPress)
            return false;
        auto key = static_cast<QKeyEvent*>(event);
        if (key->key() != Qt::Key_Space || key->modifiers() != Qt::NoModifier || target != QApplication::focusWidget()
            || selected.isNull() || !selected.url().isLocalFile() || !selected.isRegularFile())
            return false;
        event->accept();
        if (event->type() == QEvent::KeyPress && !key->isAutoRepeat())
            preview(container, selected);
        return true;
    }
};
}

void installYoruPreview(QAbstractScrollArea* container)
{
    auto view = container->parentWidget();
    if (view && view->inherits("DolphinView") && !container->property("yoruKeys").toBool()) {
        container->setProperty("yoruKeys", true);
        new PreviewKeys(view, container);
    }
}

#include "preview.moc"
