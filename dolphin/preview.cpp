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
#include <QSlider>
#include <QSignalBlocker>
#include <QVideoWidget>
#include <QAudioOutput>
#endif

namespace {
#ifdef YORU_MEDIA
QString elapsed(qint64 ms)
{
    const auto seconds = ms / 1000;
    return QString("%1:%2").arg(seconds / 60).arg(seconds % 60, 2, 10, QChar('0'));
}
#endif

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
        QDialog#yoruPreview { background: #191925; }
        #yoruPreview QLabel { color: #e8e6f5; }
        #yoruPreview QLabel#metadata { color: #bfb3de; }
        #yoruPreview QPlainTextEdit { background: #12121c; color: #e8e6f5; border: 0; padding: 14px; }
        #yoruPreview QPushButton { background: #40355f; color: #f0eaff; border-radius: 8px; padding: 7px 18px; }
        #yoruPreview QPushButton:hover { background: #504372; }
        #yoruPreview QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: #443b60; }
        #yoruPreview QSlider::sub-page:horizontal { background: #b99cf3; border-radius: 2px; }
        #yoruPreview QSlider::handle:horizontal { background: #e2d5ff; margin: -4px 0; width: 12px; border-radius: 6px; }
    )");
    auto layout = new QVBoxLayout(dialog);
    layout->setContentsMargins(18, 16, 18, 14);
    layout->setSpacing(12);
    auto area = view->screen()->availableSize();
    const auto size = QSize(860, 590).boundedTo(area * .85);
    const auto mime = QMimeDatabase().mimeTypeForName(item.mimetype());
    int reservedHeight = 90;
#ifdef YORU_MEDIA
    const bool media = mime.name().startsWith("video/") || mime.name().startsWith("audio/");
    if (media)
        reservedHeight += 48;
#endif
    const auto bounds = (size - QSize(40, reservedHeight)).expandedTo(QSize(1, 1));
    dialog->resize(size);
    auto close = new QShortcut(QKeySequence(Qt::Key_Space), dialog);
    close->setAutoRepeat(false);
    QObject::connect(close, &QShortcut::activated, dialog, &QDialog::close);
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
        if (media) {
            auto controls = new QHBoxLayout;
            layout->insertLayout(1, controls);
            auto play = new QPushButton("Play");
            play->setFocusPolicy(Qt::NoFocus);
            play->setAutoDefault(false);
            controls->addWidget(play);
            auto seek = new QSlider(Qt::Horizontal);
            seek->setAccessibleName("Playback position");
            seek->setEnabled(false);
            seek->setRange(0, 10000);
            seek->setPageStep(500);
            seek->setSingleStep(50);
            seek->setTracking(false);
            controls->addWidget(seek, 1);
            auto clock = label("0:00 / 0:00");
            controls->addWidget(clock);
            auto volume = new QSlider(Qt::Horizontal);
            volume->setAccessibleName("Volume");
            volume->setRange(0, 100);
            volume->setFixedWidth(90);
            volume->setValue(70);
            controls->addWidget(label("Volume"));
            controls->addWidget(volume);
            auto player = new QMediaPlayer(dialog);
            auto audio = new QAudioOutput(player);
            player->setAudioOutput(audio);
            audio->setVolume(volume->value() / 100.f);
            QObject::connect(volume, &QSlider::valueChanged, audio, [audio](int value) {
                audio->setVolume(value / 100.f);
            });
            auto updatePosition = [player, seek, clock] {
                auto duration = player->duration();
                seek->setEnabled(player->isSeekable() && duration > 0);
                if (seek->isSliderDown())
                    return;
                const QSignalBlocker block(seek);
                seek->setValue(duration > 0 ? int(player->position() * seek->maximum() / duration) : 0);
                clock->setText(elapsed(player->position()) + " / " + elapsed(duration));
            };
            QObject::connect(player, &QMediaPlayer::durationChanged, dialog, updatePosition);
            QObject::connect(player, &QMediaPlayer::positionChanged, dialog, updatePosition);
            QObject::connect(player, &QMediaPlayer::seekableChanged, dialog, updatePosition);
            QObject::connect(seek, &QSlider::sliderMoved, dialog, [=](int value) {
                clock->setText(elapsed(player->duration() * value / seek->maximum()) + " / " + elapsed(player->duration()));
            });
            QObject::connect(seek, &QSlider::valueChanged, dialog, [player, seek](int value) {
                if (player->isSeekable())
                    player->setPosition(player->duration() * value / seek->maximum());
            });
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
