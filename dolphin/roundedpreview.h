#pragma once

#include <QBitmap>
#include <QGraphicsEffect>
#include <QPainter>

// The viewer centers the preview inside transparent margins. Round the
// actual photo, leaving non-rectangular artwork and folder icons untouched.
class RoundedPreview final : public QGraphicsEffect {
    void draw(QPainter* painter) override
    {
        QPoint origin;
        const auto image = sourcePixmap(Qt::LogicalCoordinates, &origin, NoPad);
        if (image.isNull())
            return;
        auto bounds = image.rect();
        if (image.hasAlphaChannel()) {
            const QRegion opaque(image.mask());
            if (opaque.rectCount() != 1) {
                painter->drawPixmap(origin, image);
                return;
            }
            bounds = opaque.boundingRect();
        }
        const auto scale = image.devicePixelRatio();
        const QRectF area(QPointF(origin) + QPointF(bounds.topLeft()) / scale, QSizeF(bounds.size()) / scale);
        const auto radius = qMin(12.0, qMin(area.width(), area.height()) / 8);
        painter->save();
        painter->setRenderHint(QPainter::Antialiasing);
        painter->setPen(Qt::NoPen);
        painter->setBrushOrigin(origin);
        painter->setBrush(image);
        painter->drawRoundedRect(area, radius, radius);
        painter->restore();
    }
};
