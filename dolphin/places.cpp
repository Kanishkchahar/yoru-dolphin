// Yoru Places. Keep KDE's native views and their item delegates.
#include <KFilePlacesModel>
#include <KFilePlacesView>
#include <QDockWidget>
#include <QEvent>
#include <QFontMetrics>
#include <QLayout>
#include <QGridLayout>
#include <QLinearGradient>
#include <QPainter>
#include <QProxyStyle>
#include <QStyleFactory>
#include <QStyleOption>
#include <QStylePlugin>
#include <QTimer>

// KFilePlacesView needs its private delegate for device actions and selection.
// Draw headings in a mouse-transparent overlay, leaving that delegate intact.
class Headings final : public QWidget {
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
        if (font.pointSizeF() > 0)
            font.setPointSizeF(font.pointSizeF() * 0.94);
        p.setFont(font);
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
            p.fillRect(r, QColor(17, 17, 30));
            p.setPen(QColor("#f3bfbc"));
            const auto bounds = r.adjusted(8, 0, -8, 0);
            const auto metrics = p.fontMetrics();
            const auto label = metrics.elidedText(title, Qt::ElideRight, bounds.width());
            const auto align = QStyle::visualAlignment(view->layoutDirection(), Qt::AlignLeft);
            p.drawText(bounds, Qt::AlignVCenter | align, label);
            const int offset = metrics.horizontalAdvance(label) + 12;
            if (offset + 12 < bounds.width()) {
                const auto line
                    = QStyle::visualRect(view->layoutDirection(), bounds, bounds.adjusted(offset, 0, 0, 0));
                p.setPen(QColor("#343149"));
                p.drawLine(line.left(), line.center().y(), line.right(), line.center().y());
            }
        }
    }

public:
    explicit Headings(KFilePlacesView* v)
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
    bool places;
    bool eventFilter(QObject* obj, QEvent* ev) override
    {
        if (obj != dock || ev->type() != QEvent::Paint || dock->isFloating())
            return false;
        QPainter p(dock);
        p.setRenderHint(QPainter::Antialiasing);
        p.fillRect(dock->rect(), QColor(30, 27, 46));
        if (places) {
            p.setBrush(QColor(17, 17, 30));
        } else {
            QLinearGradient ink(0, 0, 0, dock->height());
            ink.setColorAt(0, QColor("#1e2d49"));
            ink.setColorAt(0.58, QColor("#19243c"));
            ink.setColorAt(1, QColor("#181d32"));
            p.setBrush(ink);
        }
        p.setPen(QPen(places ? QColor(59, 56, 87) : QColor(57, 80, 119), 1));
        p.drawRoundedRect(QRectF(dock->rect()).adjusted(10.5, 12.5, -10.5, -12.5), 13, 13);
        return true;
    }

public:
    explicit Panel(QDockWidget* d)
        : QObject(d)
        , dock(d)
        , places(d->objectName() == "placesDock")
    {
        dock->setProperty("yoruDock", true);
        dock->setContentsMargins(places ? QMargins(20, 0, 20, 0) : QMargins(26, 0, 26, 0));
        dock->installEventFilter(this);
        if (auto v = d->findChild<KFilePlacesView*>()) {
            v->setStyleSheet("KFilePlacesView {padding-top: 20px; padding-bottom: 20px; border: 0; "
                             "background: transparent;}");
            v->setSpacing(1);
            new Headings(v);
            v->setFrameShape(QFrame::NoFrame);
            v->setAutoFillBackground(false);
            v->viewport()->setAutoFillBackground(false);
        }
        if (!places && dock->widget()) {
            if (auto layout = dock->widget()->layout())
                layout->setContentsMargins(0, 22, 0, 24);
            // Keep metadata selectable and preserve the native date and size formatting.
            dock->widget()->setStyleSheet(R"(
                Baloo--FileMetaDataWidget QLabel {
                    color: #eef0fe;
                }
                Baloo--FileMetaDataWidget QLabel[objectName^="L_"] { color: #b1c4e8; }
                KCommentWidget QPlainTextEdit {
                    background: #141a2e;
                    border: 1px solid #394868;
                    border-radius: 6px;
                    padding: 3px;
                    color: #eef0fe;
                }
                KCommentWidget QPlainTextEdit:focus {border-color: #ab96e1;}
            )");
        }
    }
};

class YoruStyle final : public QProxyStyle {
public:
    YoruStyle()
        : QProxyStyle(QStyleFactory::create("Breeze"))
    {
    }
    int pixelMetric(PixelMetric metric, const QStyleOption* opt, const QWidget* w) const override
    {
        if (metric == PM_DockWidgetSeparatorExtent)
            return 5;
        return QProxyStyle::pixelMetric(metric, opt, w);
    }
    void drawPrimitive(PrimitiveElement pe, const QStyleOption* option, QPainter* p,
        const QWidget* widget = nullptr) const override
    {
        if (pe == PE_IndicatorDockWidgetResizeHandle && option) {
            p->fillRect(option->rect,
                option->state.testFlag(State_MouseOver) ? QColor("#9983ca") : QColor("#252237"));
            return;
        }
        QProxyStyle::drawPrimitive(pe, option, p, widget);
    }
    void polish(QWidget* w) override
    {
        QProxyStyle::polish(w);
        if (w->inherits("Baloo::FileMetaDataWidget")) {
            auto panel = w->window()->findChild<QDockWidget*>("infoDock");
            if (panel && panel->isAncestorOf(w)) {
                if (auto grid = qobject_cast<QGridLayout*>(w->layout()))
                    grid->setVerticalSpacing(6);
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
