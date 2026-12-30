// Yoru Places. Keep KDE's native views and their item delegates.
#include <KFilePlacesModel>
#include <KFilePlacesView>
#include <KLocalizedString>
#include <KUrlNavigator>
#include <QAbstractScrollArea>
#include <QApplication>
#include <QDockWidget>
#include <QEvent>
#include <QFontMetrics>
#include <QGridLayout>
#include <QLabel>
#include <QLinearGradient>
#include <QMenu>
#include <QPainter>
#include <QPainterPath>
#include <QProxyStyle>
#include <QScrollBar>
#include <QStyleFactory>
#include <QStyleOption>
#include <QStylePlugin>
#include <QTimer>
#include <QToolBar>

#ifdef YORU_PREVIEW
void installYoruPreview(QAbstractScrollArea* container);
#endif

static constexpr QColor panelBackground(0x12, 0x12, 0x1c);

// Follow Dolphin's own empty-state label without replacing its text or input handling.
class EmptyFolder final : public QWidget {
    QLabel* message;
    bool eventFilter(QObject* source, QEvent* event) override
    {
        if (source == message && (event->type() == QEvent::Show || event->type() == QEvent::Hide
            || event->type() == QEvent::Move || event->type() == QEvent::Paint)) {
            const auto area = message->geometry();
            const bool show = message->isVisible() && area.top() >= height() + 22
                && parentWidget()->width() >= width() + 20 && message->text() == i18nd("dolphin", "Folder is empty");
            if (show)
                move(area.center().x() - width() / 2, area.top() - height() - 10);
            setVisible(show);
        }
        return false;
    }
    void paintEvent(QPaintEvent*) override
    {
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        p.setPen(QPen(QColor("#9686c7"), 1.6, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
        p.setBrush(QColor("#302945"));
        QPainterPath back;
        back.moveTo(24, 63);
        back.lineTo(24, 29);
        back.quadTo(24, 22, 31, 22);
        back.lineTo(47, 22);
        back.cubicTo(54, 22, 54, 29, 61, 29);
        back.lineTo(84, 29);
        back.quadTo(91, 29, 91, 36);
        back.lineTo(91, 63);
        back.closeSubpath();
        p.drawPath(back);
        p.setBrush(QColor("#44395f"));
        p.drawRoundedRect(QRectF(20, 39, 75, 33), 7, 7);
        p.setPen(QPen(QColor("#cdb9fb"), 1.8, Qt::SolidLine, Qt::RoundCap));
        p.drawLine(50, 48, 65, 48);
        for (auto point : {QPoint(75, 13), QPoint(105, 34), QPoint(10, 49)}) {
            int r = point.x() == 75 ? 5 : 3;
            p.drawLine(point - QPoint(r, 0), point + QPoint(r, 0));
            p.drawLine(point - QPoint(0, r), point + QPoint(0, r));
        }
    }
public:
    explicit EmptyFolder(QLabel* label) : QWidget(label->parentWidget()), message(label)
    {
        setAttribute(Qt::WA_TransparentForMouseEvents);
        setFixedSize(116, 80);
        hide();
        connect(message, &QObject::destroyed, this, &QObject::deleteLater);
        message->installEventFilter(this);
    }
};

// KFilePlacesView needs its private delegate for device actions and selection.
// Paint only the section labels without intercepting input.
class PlacesOverlay final : public QWidget {
    KFilePlacesView* view;
    bool eventFilter(QObject* object, QEvent* event) override
    {
        if (event->type() == QEvent::Resize && object == parentWidget())
            setGeometry(parentWidget()->rect());
        return false;
    }
    void paintEvent(QPaintEvent*) override
    {
        auto model = view->model();
        if (!model || !view->viewport())
            return;
        QPainter p(this);
        QFont font = view->font();
        font.setWeight(QFont::DemiBold);
        font.setCapitalization(QFont::AllUppercase);
        font.setLetterSpacing(QFont::AbsoluteSpacing, 1.4);
        if (font.pointSizeF() > 0)
            font.setPointSizeF(font.pointSizeF() * 0.78);
        p.setFont(font);
        const auto direction = view->layoutDirection();
        const auto metrics = p.fontMetrics();
        const int row = qMax(view->iconSize().height(), view->fontMetrics().height()) + 8;
        for (int i = 0; i < model->rowCount(); ++i) {
            if (view->isRowHidden(i))
                continue;
            auto idx = model->index(i, 0);
            QRect r = view->visualRect(idx);
            if (!r.intersects(rect()) || r.height() < row + 16)
                continue;
            QString title = idx.data(KFilePlacesModel::GroupRole).toString();
            if (title.isEmpty())
                continue;
            r.adjust(0, 0, 0, -row);
            p.fillRect(r, panelBackground);
            p.setPen(QColor("#baa9e2"));
            const auto bounds = r.adjusted(8, 0, -8, 0);
            const auto label = metrics.elidedText(title, Qt::ElideRight, bounds.width());
            const auto align = QStyle::visualAlignment(direction, Qt::AlignLeft);
            p.drawText(bounds, Qt::AlignVCenter | align, label);
        }
    }

public:
    explicit PlacesOverlay(KFilePlacesView* v)
        : QWidget(v->viewport())
        , view(v)
    {
        setAttribute(Qt::WA_TransparentForMouseEvents);
        setAttribute(Qt::WA_NoSystemBackground);
        setGeometry(parentWidget()->rect());
        parentWidget()->installEventFilter(this);
        show();
    }
};

class Panel : public QObject {
    QDockWidget* dock;
    bool eventFilter(QObject* obj, QEvent* ev) override
    {
        if (obj != dock || ev->type() != QEvent::Paint || dock->isFloating())
            return false;
        QPainter p(dock);
        p.fillRect(dock->rect(), panelBackground);
        return true;
    }

public:
    explicit Panel(QDockWidget* d)
        : QObject(d)
        , dock(d)
    {
        const bool places = d->objectName() == "placesDock";
        dock->setProperty("yoruDock", true);
        dock->setContentsMargins(places ? QMargins(16, 0, 16, 0) : QMargins(20, 0, 20, 0));
        dock->installEventFilter(this);
        if (auto v = d->findChild<KFilePlacesView*>()) {
            v->viewport()->setProperty("yoruPlaces", true);
            v->setStyleSheet("KFilePlacesView {padding-top: 12px; padding-bottom: 12px; border: 0; "
                             "background: transparent; color: #deddeb; }");
            v->setSpacing(3);
            new PlacesOverlay(v);
            v->setFrameShape(QFrame::NoFrame);
            v->setAutoFillBackground(false);
            v->viewport()->setAutoFillBackground(false);
        }
        if (!places && dock->widget()) {
            if (auto layout = dock->widget()->layout())
                layout->setContentsMargins(0, 16, 0, 18);
            // Follow the user's UI font instead of Baloo's small caption font.
            const auto size = [font = dock->font()](qreal scale) {
                return font.pointSizeF() > 0
                    ? QString::number(font.pointSizeF() * scale) + "pt"
                    : QString::number(qRound(font.pixelSize() * scale)) + "px";
            };
            dock->widget()->setStyleSheet(QStringLiteral(R"(
                InformationPanelContent > QTextEdit { color: #eae4ff; font-size: %2; }
                InformationPanelContent > KSeparator {
                    border: none;
                    background: #2d2a40;
                }
                Baloo--FileMetaDataWidget QLabel {
                    color: #f3efff;
                    font-size: %1;
                }
                Baloo--FileMetaDataWidget QLabel[objectName^="L_"] { color: #b4b1c7; }
                KCommentWidget QPlainTextEdit {
                    background: #1c1b2a;
                    border: 1px solid #2c293d;
                    border-radius: 8px;
                    padding: 5px;
                    color: #f3efff;
                }
                KCommentWidget QPlainTextEdit:hover {border-color: #786597;}
                KCommentWidget QPlainTextEdit:focus {border-color: #b39be6;}
            )").arg(size(0.92), size(1.18)));
        }
    }
};

class YoruStyle final : public QProxyStyle {
    static bool isFileView(const QWidget* widget)
    {
        return widget && widget->parentWidget() && widget->parentWidget()->inherits("KItemListContainerViewport");
    }

    static void drawFileHighlight(PrimitiveElement pe, const QStyleOption& option, QPainter& p)
    {
        const bool focus = pe == PE_FrameFocusRect;
        const bool selected = option.state.testFlag(State_Selected);
        const bool hovered = option.state.testFlag(State_MouseOver);
        if (!focus && !selected && !hovered)
            return;

        // Dolphin paints focus separately, sometimes over a selected item.
        const bool tile = option.rect.height() >= 80 && option.rect.width() < option.rect.height() * 2;
        const qreal inset = tile ? 0.5 : 1.5;
        const QRectF rect = QRectF(option.rect).adjusted(1.5, inset, -1.5, -inset);
        const qreal radius = qMin(15.0, rect.height() / 6);
        p.save();
        p.setRenderHint(QPainter::Antialiasing);
        p.setPen(Qt::NoPen);
        if (focus && tile) {
            // Keep the focus mark clear of full-width captions.
            const qreal width = qMin(40.0, rect.width() / 4);
            p.setBrush(QColor(selected ? "#e2d5ff" : "#c5a7ff"));
            p.drawRoundedRect(QRectF(rect.center().x() - width / 2, rect.top(), width, 3), 1.5, 1.5);
            p.setBrush(selected ? QBrush(Qt::NoBrush) : QBrush(QColor(196, 167, 231, 14)));
        } else if (focus) {
            p.setBrush(Qt::NoBrush);
            p.setPen(selected ? QColor("#c6aff9") : QColor("#9381c3"));
        } else {
            if (selected && !tile)
                p.setPen(QColor("#7562a1"));
            p.setBrush(selected ? (hovered ? QColor("#4a3e6a") : QColor("#40355f")) : QColor("#242234"));
        }
        p.drawRoundedRect(rect, radius, radius);
        p.restore();
    }

    bool eventFilter(QObject* object, QEvent* event) override
    {
        auto widget = qobject_cast<QWidget*>(object);
        if (!widget)
            return QProxyStyle::eventFilter(object, event);
        // Dolphin creates the preview lazily. Let it grow with the panel, leaving room for details.
        if (event->type() == QEvent::Resize && widget->inherits("InformationPanelContent")) {
            for (auto child : widget->findChildren<QWidget*>(Qt::FindDirectChildrenOnly)) {
                if (child->inherits("PixmapViewer")) {
                    child->setMaximumHeight(qMax(child->minimumHeight(), widget->height() * 3 / 10));
                    break;
                }
            }
        }
        // Baloo replaces individual rows as the user browses, retaining the grid.
        if (event->type() == QEvent::LayoutRequest && widget->inherits("Baloo::FileMetaDataWidget")) {
            auto grid = qobject_cast<QGridLayout*>(widget->layout());
            if (grid) {
                if (grid->verticalSpacing() != 12) {
                    grid->setVerticalSpacing(12);
                    grid->setContentsMargins(0, 12, 0, 0);
                }
                for (int i = 0; i < grid->count(); ++i) {
                    auto item = grid->itemAt(i);
                    if (!item->widget())
                        continue;
                    int row, col, rowSpan, colSpan;
                    grid->getItemPosition(i, &row, &col, &rowSpan, &colSpan);
                    if (colSpan != 1 || (col != 0 && col != 2))
                        continue;
                    const auto alignment = col == 0 ? Qt::AlignLeading : Qt::AlignTrailing;
                    if (item->alignment() != alignment)
                        grid->setAlignment(item->widget(), alignment);
                }
            }
        }
        return QProxyStyle::eventFilter(object, event);
    }

public:
    YoruStyle()
        : QProxyStyle(QStyleFactory::create("Breeze"))
    {
        if (QCoreApplication::applicationName() == "dolphin" && QIcon::themeName() == "Yoru-Line")
            QIcon::setThemeName("Yoru-Dolphin");
    }
    int styleHint(StyleHint hint, const QStyleOption* opt, const QWidget* widget, QStyleHintReturn* data) const override
    {
        if (hint == SH_UnderlineShortcut && widget && widget->parentWidget()
            && widget->parentWidget()->property("yoruInfo").toBool())
            return QApplication::keyboardModifiers().testFlag(Qt::AltModifier);
        return QProxyStyle::styleHint(hint, opt, widget, data);
    }
    int pixelMetric(PixelMetric metric, const QStyleOption* opt, const QWidget* w) const override
    {
        if (metric == PM_DockWidgetSeparatorExtent)
            return 5;
        if ((metric == PM_MenuVMargin || metric == PM_MenuHMargin) && qobject_cast<const QMenu*>(w))
            return 6;
        return QProxyStyle::pixelMetric(metric, opt, w);
    }
    void drawControl(ControlElement ce, const QStyleOption* option, QPainter* p,
        const QWidget* widget = nullptr) const override
    {
        if (ce == CE_MenuItem && qobject_cast<const QMenu*>(widget)) {
            auto item = qstyleoption_cast<const QStyleOptionMenuItem*>(option);
            if (item && item->state.testFlag(State_Selected) && item->state.testFlag(State_Enabled)) {
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                p->setPen(Qt::NoPen);
                p->setBrush(QColor("#40355f"));
                p->drawRoundedRect(item->rect, 7, 7);
                p->restore();
                // Let Breeze handle the shortcut column, check marks and submenu arrows.
                auto content = *item;
                content.state &= ~State_Selected;
                QProxyStyle::drawControl(ce, &content, p, widget);
                return;
            }
        }
        // Leave header text, sort arrows and column resizing to Dolphin and Breeze.
        if (ce == CE_HeaderSection && option && isFileView(widget)) {
            const auto rect = option->rect;
            const bool hovered = option->state.testFlag(State_MouseOver);
            p->fillRect(rect, hovered ? QColor("#312b47") : QColor("#211e32"));
            p->fillRect(rect.left(), rect.bottom(), rect.width(), 1, QColor("#39334c"));
            p->fillRect(rect.right(), rect.top() + 8, 1, rect.height() - 16, QColor("#4b4363"));
            return;
        }
        QProxyStyle::drawControl(ce, option, p, widget);
    }
    void drawPrimitive(PrimitiveElement pe, const QStyleOption* option, QPainter* p,
        const QWidget* widget = nullptr) const override
    {
        if (widget && (pe == PE_PanelTipLabel ||
            ((pe == PE_PanelMenu || pe == PE_FrameMenu) && qobject_cast<const QMenu*>(widget)))) {
            if (pe != PE_FrameMenu) {
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                p->setBrush(QColor("#1e1c2c"));
                p->setPen(QColor("#49405f"));
                const int radius = pe == PE_PanelTipLabel ? 7 : 12;
                p->drawRoundedRect(QRectF(widget->rect()).adjusted(.5, .5, -.5, -.5), radius, radius);
                p->restore();
            }
            return;
        }
        if ((pe == PE_PanelItemViewItem || pe == PE_FrameFocusRect) && option && isFileView(widget)) {
            drawFileHighlight(pe, *option, *p);
            return;
        }
        if (pe == PE_Frame && widget && widget->inherits("DolphinStatusBar")) {
            // Keep text legible where the compact status bar overlays the last row.
            p->fillRect(widget->rect(), widget->palette().base());
            return;
        }
        // Keep the native field and focus ring while typing a path.
        if (pe == PE_FrameLineEdit || pe == PE_PanelLineEdit) {
            auto nav = qobject_cast<const KUrlNavigator*>(widget);
            if (nav && nav->inherits("DolphinUrlNavigator") && !nav->isUrlEditable())
                return;
        }
        // KFilePlacesView paints the native row through the viewport without a widget argument.
        if (pe == PE_PanelItemViewItem && option && (option->state & (State_Selected | State_MouseOver))) {
            auto viewport = dynamic_cast<QWidget*>(p->device());
            if (viewport && viewport->property("yoruPlaces").toBool()) {
                const bool selected = option->state.testFlag(State_Selected);
                const auto area = option->rect;
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                p->setPen(Qt::NoPen);
                QLinearGradient fill(area.topLeft(), area.topRight());
                fill.setColorAt(0, selected ? QColor("#493b69") : QColor("#252236"));
                fill.setColorAt(1, selected ? QColor("#302945") : QColor("#1f1d2e"));
                p->setBrush(fill);
                p->drawRoundedRect(area, 9, 9);
                p->restore();
                return;
            }
        }
        if (pe == PE_IndicatorDockWidgetResizeHandle && option) {
            p->fillRect(option->rect, panelBackground);
            if (option->state.testFlag(State_MouseOver)) {
                auto line = option->rect;
                if (line.width() < line.height())
                    line.adjust(2, 0, -2, 0);
                else
                    line.adjust(0, 2, 0, -2);
                p->fillRect(line, QColor("#9983ca"));
            }
            return;
        }
        QProxyStyle::drawPrimitive(pe, option, p, widget);
    }
    void polish(QWidget* w) override
    {
        QProxyStyle::polish(w);
        if (qobject_cast<QMenu*>(w) || w->inherits("QTipLabel"))
            w->setAttribute(Qt::WA_TranslucentBackground);
        if (auto label = qobject_cast<QLabel*>(w); label && label->parentWidget()
            && label->parentWidget()->inherits("KItemListContainer") && !label->property("yoruEmpty").toBool()) {
            label->setProperty("yoruEmpty", true);
            new EmptyFolder(label);
        }
        if (w->inherits("KItemListRoleEditor") && !w->property("yoruRename").toBool()) {
            w->setProperty("yoruRename", true);
            w->setStyleSheet("KItemListRoleEditor { background: #1e1c2c; color: #f3efff;"
                             " border: 1px solid #ad97df; border-radius: 5px;"
                             " selection-background-color: #54427b; selection-color: white; }");
        }
        if (w->inherits("DolphinStatusBar")) {
            auto palette = w->palette();
            palette.setColor(QPalette::WindowText, QColor("#b5b2c9"));
            w->setPalette(palette);
            auto font = QApplication::font(w);
            if (font.pointSizeF() > 0)
                font.setPointSizeF(font.pointSizeF() * .92);
            w->setFont(font);
        }
        if (w->inherits("KCapacityBar") && w->parentWidget() && w->parentWidget()->inherits("StatusBarSpaceInfo")) {
            w->setProperty("continuous", true);
            w->setProperty("barHeight", 5);
            auto palette = w->palette();
            palette.setColor(QPalette::Highlight, QColor("#aa95df"));
            w->setPalette(palette);
        }
        if (auto view = qobject_cast<QAbstractScrollArea*>(w); view &&
            (view->inherits("KItemListContainer") || view->inherits("KFilePlacesView") || view->inherits("InformationPanel"))) {
#ifdef YORU_PREVIEW
            if (view->inherits("KItemListContainer"))
                installYoruPreview(view);
#endif
            QTimer::singleShot(0, view, [view] {
                // Match the viewport's reserved width and keep the full drag target.
                const int extent = view->style()->pixelMetric(PM_ScrollBarExtent, nullptr, view);
                const int inset = qMax(0, (extent - 4) / 2);
                const auto style = QStringLiteral(R"(
                    QScrollBar { border: none; background: transparent; }
                    QScrollBar:vertical { width: %1px; margin: 4px 0; }
                    QScrollBar:horizontal { height: %1px; margin: 0 4px; }
                    QScrollBar::handle { background: #594e77; border-radius: 2px; }
                    QScrollBar::handle:vertical { min-height: 30px; margin: 0 %2px; }
                    QScrollBar::handle:horizontal { min-width: 30px; margin: %2px 0; }
                    QScrollBar::handle:hover { background: #a18ad5; }
                    QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
                    QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
                )").arg(extent).arg(inset);
                for (auto bar : {view->verticalScrollBar(), view->horizontalScrollBar()}) {
                    if (bar->styleSheet().isEmpty())
                        bar->setStyleSheet(style);
                }
            });
        }
        if (auto bar = qobject_cast<QToolBar*>(w); bar && bar->objectName() == "mainToolBar") {
            QTimer::singleShot(0, bar, [bar] {
                if (bar->property("yoruToolbar").toBool())
                    return;
                bar->setProperty("yoruToolbar", true);
                bar->setStyleSheet(R"(
                    QToolBar#mainToolBar {
                        background: #12121c;
                        border: none;
                        padding: 7px;
                        spacing: 4px;
                    }
                    QToolBar#mainToolBar > QToolButton {
                        border: 1px solid transparent;
                        background: transparent;
                        padding: 4px;
                        border-radius: 9px;
                    }
                    QToolBar#mainToolBar > QToolButton:hover { background: #252236; }
                    QToolBar#mainToolBar > QToolButton:checked,
                    QToolBar#mainToolBar > QToolButton:pressed { background: #40355f; }
                    QToolBar#mainToolBar > QToolButton:focus { border: 1px solid #ab96dd; }
                    QToolBar#mainToolBar > QToolButton::menu-indicator { image: none; }
                    DolphinUrlNavigator, DolphinUrlNavigator > QAbstractButton {
                        color: #cfb5ff;
                    }
                )");
            });
        }
        if (w->inherits("Baloo::FileMetaDataWidget") || w->inherits("InformationPanelContent")) {
            auto panel = w->window()->findChild<QDockWidget*>("infoDock");
            if (panel && panel->isAncestorOf(w)) {
                w->setProperty("yoruInfo", true);
                w->installEventFilter(this);
            }
        }
        auto d = qobject_cast<QDockWidget*>(w);
        if (!d)
            return;
        QTimer::singleShot(0, d, [d] {
            if ((d->objectName() == "placesDock" || d->objectName() == "infoDock")
                && !d->property("yoruDock").toBool())
                new Panel(d);
        });
    }
};
class YoruPlugin final : public QStylePlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.qt-project.Qt.QStyleFactoryInterface" FILE "yoru.json")
public:
    QStyle* create(const QString& key) override
    {
        if (key.compare("YoruPlaces", Qt::CaseInsensitive) != 0)
            return nullptr;

        return new YoruStyle;
    }
};
#include "places.moc"
