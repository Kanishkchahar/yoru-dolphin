// Yoru Places. Keep KDE's native views and their item delegates.
#include <KFilePlacesModel>
#include <KFilePlacesView>
#include <KUrlNavigator>
#include <QAbstractScrollArea>
#include <QApplication>
#include <QDockWidget>
#include <QEvent>
#include <QFontMetrics>
#include <QGridLayout>
#include <QLinearGradient>
#include <QMenu>
#include <QPainter>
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

static constexpr QColor panelBackground(0x16, 0x15, 0x23);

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
            p.setPen(QColor("#a8a2c4"));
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
                             "background: transparent; color: #e1def1; }");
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
                InformationPanelContent > QTextEdit { color: #e7dfff; font-size: %2; }
                InformationPanelContent > KSeparator {
                    border: none;
                    background: #2d2a40;
                }
                Baloo--FileMetaDataWidget QLabel {
                    color: #f3efff;
                    font-size: %1;
                }
                Baloo--FileMetaDataWidget QLabel[objectName^="L_"] { color: #a8a4bf; }
                KCommentWidget QPlainTextEdit {
                    background: #201e30;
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
            p.setBrush(QColor(selected ? "#deceff" : "#bda4ef"));
            p.drawRoundedRect(QRectF(rect.center().x() - width / 2, rect.top(), width, 3), 1.5, 1.5);
            p.setBrush(selected ? QBrush(Qt::NoBrush) : QBrush(QColor(196, 167, 231, 14)));
        } else if (focus) {
            p.setBrush(Qt::NoBrush);
            p.setPen(selected ? QColor("#c6aff9") : QColor("#9381c3"));
        } else {
            if (selected && !tile)
                p.setPen(QColor("#7562a1"));
            p.setBrush(selected ? (hovered ? QColor("#473c64") : QColor("#3a3254")) : QColor("#29263c"));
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
                p->setBrush(QColor("#41365d"));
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
        if ((pe == PE_PanelMenu || pe == PE_FrameMenu) && qobject_cast<const QMenu*>(widget)) {
            if (pe == PE_PanelMenu) {
                p->save();
                p->setRenderHint(QPainter::Antialiasing);
                p->setBrush(QColor("#201e31"));
                p->setPen(QColor("#403954"));
                p->drawRoundedRect(QRectF(widget->rect()).adjusted(.5, .5, -.5, -.5), 12, 12);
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
                fill.setColorAt(0, selected ? QColor("#453760") : QColor("#28243c"));
                fill.setColorAt(1, selected ? QColor("#342d4e") : QColor("#242136"));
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
        if (qobject_cast<QMenu*>(w))
            w->setAttribute(Qt::WA_TranslucentBackground);
        if (w->inherits("DolphinStatusBar")) {
            auto palette = w->palette();
            palette.setColor(QPalette::WindowText, QColor("#afa9c6"));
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
        if (auto view = qobject_cast<QAbstractScrollArea*>(w); view && view->inherits("KItemListContainer")) {
#ifdef YORU_PREVIEW
            installYoruPreview(view);
#endif
            QTimer::singleShot(0, view, [view] {
                // Match the viewport's reserved width and keep the full drag target.
                const int extent = view->style()->pixelMetric(PM_ScrollBarExtent, nullptr, view);
                const int inset = qMax(0, (extent - 6) / 2);
                const auto style = QStringLiteral(R"(
                    QScrollBar { border: none; background: transparent; }
                    QScrollBar:vertical { width: %1px; margin: 4px 0; }
                    QScrollBar:horizontal { height: %1px; margin: 0 4px; }
                    QScrollBar::handle { background: #665b89; border-radius: 3px; }
                    QScrollBar::handle:vertical { min-height: 30px; margin: 0 %2px; }
                    QScrollBar::handle:horizontal { min-width: 30px; margin: %2px 0; }
                    QScrollBar::handle:hover { background: #ab96dd; }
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
                        background: #181726;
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
                    QToolBar#mainToolBar > QToolButton:hover { background: #29253e; }
                    QToolBar#mainToolBar > QToolButton:checked,
                    QToolBar#mainToolBar > QToolButton:pressed { background: #41365e; }
                    QToolBar#mainToolBar > QToolButton:focus { border: 1px solid #ab96dd; }
                    QToolBar#mainToolBar > QToolButton::menu-indicator { image: none; }
                    DolphinUrlNavigator, DolphinUrlNavigator > QAbstractButton {
                        color: #d4c0fa;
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
