// Keep the Space shortcut local to the active Dolphin file view.
#include "roundedpreview.h"
#include <KCoreDirLister>
#include <KIO/PreviewJob>
#include <QAbstractScrollArea>
#include <QAccessible>
#include <QApplication>
#include <QDialog>
#include <QDir>
#include <QFile>
#include <QFileInfo>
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

// Each page owns its thumbnail request and media player. Late thumbnail
// results can only update the page that requested them.
QWidget* previewPage(const KFileItem& item, QSize size)
{
    auto page = new QWidget;
    auto layout = new QVBoxLayout(page);
    layout->setContentsMargins(18, 16, 18, 14);
    layout->setSpacing(12);
    const auto mime = QMimeDatabase().mimeTypeForName(item.mimetype());
    int reservedHeight = 90;
#ifdef YORU_MEDIA
    const bool media = mime.name().startsWith("video/") || mime.name().startsWith("audio/");
    if (media)
        reservedHeight += 48;
#endif
    const auto bounds = (size - QSize(40, reservedHeight)).expandedTo(QSize(1, 1));
    const auto path = item.url().toLocalFile();
    auto body = label("Loading preview…");
    body->setSizePolicy(QSizePolicy::Ignored, QSizePolicy::Ignored);
    layout->addWidget(body, 1);
    auto footer = new QHBoxLayout;
    auto info = label(mime.comment() + "   ·   " + QLocale().formattedDataSize(item.size()));
    info->setObjectName("metadata");
    info->setAlignment(Qt::AlignLeft | Qt::AlignVCenter);
    info->setSizePolicy(QSizePolicy::Ignored, QSizePolicy::Preferred);
    footer->addWidget(info, 1);
    footer->addWidget(label("←  →  Browse     Space / Esc  Close"));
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
        const bool round = mime.name().startsWith("image/") || mime.name().startsWith("video/");
        QObject::connect(job, &KIO::PreviewJob::gotPreview, body, [body, bounds, round](const KFileItem&, const QPixmap& pixmap) {
            if (round)
                body->setGraphicsEffect(new RoundedPreview);
            body->setPixmap(pixmap.scaled(bounds, Qt::KeepAspectRatio, Qt::SmoothTransformation));
        });
        QObject::connect(job, &KIO::PreviewJob::failed, body, [body] { body->setText("No preview available for this file."); });
        QObject::connect(page, &QObject::destroyed, job, [job] { job->kill(); });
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
            auto player = new QMediaPlayer(page);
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
            QObject::connect(player, &QMediaPlayer::durationChanged, page, updatePosition);
            QObject::connect(player, &QMediaPlayer::positionChanged, page, updatePosition);
            QObject::connect(player, &QMediaPlayer::seekableChanged, page, updatePosition);
            QObject::connect(seek, &QSlider::sliderMoved, page, [=](int value) {
                clock->setText(elapsed(player->duration() * value / seek->maximum()) + " / " + elapsed(player->duration()));
            });
            QObject::connect(seek, &QSlider::valueChanged, page, [player, seek](int value) {
                if (player->isSeekable())
                    player->setPosition(player->duration() * value / seek->maximum());
            });
            QObject::connect(play, &QPushButton::clicked, page, [=] {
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
    return page;
}

// Query the active view instead of sorting the directory again. Dolphin exposes
// filtered rows (including offscreen ones) through Qt's accessibility model.
QAccessibleInterface* fileList(QWidget* container)
{
    auto root = QAccessible::queryAccessibleInterface(container);
    if (!root || !root->isValid())
        return nullptr;
    for (int n = 0; n < root->childCount(); ++n) {
        auto child = root->child(n);
        if (child && child->isValid() && child->object() && child->object()->inherits("DolphinItemListView"))
            return child;
    }
    return nullptr;
}

class PreviewDialog final : public QDialog {
    QWidget* page = nullptr;
    KFileItem current;
    int row = -1;

    void showItem(const KFileItem& item)
    {
        if (page) {
#ifdef YORU_MEDIA
            if (auto player = page->findChild<QMediaPlayer*>())
                player->stop();
#endif
            layout()->removeWidget(page);
            page->hide();
            page->deleteLater();
        }
        current = item;
        setWindowTitle(item.name());
        page = previewPage(item, size());
        layout()->addWidget(page);
        page->show();
        if (auto text = page->findChild<QPlainTextEdit*>())
            text->setFocus();
    }

    void step(int direction)
    {
        auto list = fileList(parentWidget());
        if (!list)
            return;
        const int count = list->childCount();
        const auto nameAt = [list, count](int index) {
            auto child = index >= 0 && index < count ? list->child(index) : nullptr;
            return child && child->isValid() ? child->text(QAccessible::Name) : QString();
        };
        // An insertion or a change in sort order may have moved the current row.
        if (nameAt(row) != current.name()) {
            row = 0;
            while (row < count && nameAt(row) != current.name())
                ++row;
            if (row == count)
                return;
        }
        const QDir folder = QFileInfo(current.url().toLocalFile()).absoluteDir();
        for (int i = row + direction; i >= 0 && i < count; i += direction) {
            const auto name = nameAt(i);
            if (name.isEmpty() || name.contains('/') || name == "." || name == "..")
                continue;
            const auto url = QUrl::fromLocalFile(folder.filePath(name));
            const auto item = KCoreDirLister::cachedItemForUrl(url);
            if (!item.isNull() && item.isRegularFile() && item.url() == url && QFileInfo(url.toLocalFile()).isFile()) {
                row = i;
                showItem(item);
                return;
            }
        }
    }

public:
    PreviewDialog(QWidget* container, const KFileItem& item) : QDialog(container)
    {
        setAttribute(Qt::WA_DeleteOnClose);
        setObjectName("yoruPreview");
        setWindowModality(Qt::WindowModal);
        setStyleSheet(R"(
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
        auto outer = new QVBoxLayout(this);
        outer->setContentsMargins(0, 0, 0, 0);
        resize(QSize(860, 590).boundedTo(container->screen()->availableSize() * .85));
        if (auto list = fileList(container)) {
            if (auto selection = list->selectionInterface(); selection && selection->selectedItemCount() == 1)
                row = list->indexOfChild(selection->selectedItem(0));
        }
        auto closeKey = new QShortcut(QKeySequence(Qt::Key_Space), this);
        closeKey->setAutoRepeat(false);
        connect(closeKey, &QShortcut::activated, this, &QDialog::close);
        for (const auto key : {Qt::Key_Left, Qt::Key_Right}) {
            auto shortcut = new QShortcut(QKeySequence(key), this);
            connect(shortcut, &QShortcut::activated, this, [this, key] { step(key == Qt::Key_Left ? -1 : 1); });
        }
        showItem(item);
    }
};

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
        if (event->type() == QEvent::KeyPress && !key->isAutoRepeat()) {
            auto dialog = new PreviewDialog(container, selected);
            dialog->show();
        }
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
