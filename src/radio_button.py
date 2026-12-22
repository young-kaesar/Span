from PyQt6.QtCore import Qt, QEasingCurve, QPointF, QRectF, QSize, QVariantAnimation
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QRadioButton, QWidget

ROW_HEIGHT = 38
ROW_RADIUS = 10
#* On both ends of the row, so its highlight reaches past the circle and the text
ROW_PADDING = 12
CIRCLE_SIZE = 20
CIRCLE_TEXT_GAP = 12
RING_WIDTH = 1.5
KNOB_SIZE = 8
FOCUS_WIDTH = 2
#* How much the circle shrinks while pressed
PRESS_SHRINK = 0.12
#* How far toward white the ring goes while hovered
HOVER_LIGHTEN = 0.25

SELECT_MS = 220
HOVER_MS = 160
PRESS_MS = 120


def mix(start: QColor, end: QColor, amount: float) -> QColor:
    return QColor.fromRgbF(*(a + (b - a) * amount for a, b in zip(start.getRgbF(), end.getRgbF())))


class Glide(QVariantAnimation):
    """A number that moves smoothly to where it's told, repainting the widget on the way"""

    def __init__(self, widget: QWidget, duration_ms: int, easing: QEasingCurve.Type = QEasingCurve.Type.OutCubic):
        super().__init__(widget)
        self.widget = widget
        self.value = 0.0
        self.setDuration(duration_ms)
        self.setEasingCurve(easing)
        self.valueChanged.connect(self.on_value_changed)


    def on_value_changed(self, value: float) -> None:
        self.value = value
        self.widget.update()


    def to(self, value: float) -> None:
        self.stop()
        self.setStartValue(self.value)
        self.setEndValue(value)
        self.start()


    def jump(self, value: float) -> None:
        self.stop()
        self.on_value_changed(value)


class RadioButton(QRadioButton):
    """A row with a circle and its text. Once chosen, the circle fills up and a knob like the
    Switch's pops in. The whole row is clickable, and lights up while hovered"""

    def __init__(self, text: str, ring_color: str, active_color: str, knob_color: str,
                 text_color: str, active_text_color: str, hover_bg_color: str):
        super().__init__(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ring_color = QColor(ring_color)
        self.active_color = QColor(active_color)
        self.knob_color = QColor(knob_color)
        self.text_color = QColor(text_color)
        self.active_text_color = QColor(active_text_color)
        self.hover_bg_color = QColor(hover_bg_color)

        #* OutBack goes slightly past the end and returns, which is what makes the knob pop
        self.chosen = Glide(self, SELECT_MS, QEasingCurve.Type.OutBack)
        self.hover = Glide(self, HOVER_MS)
        self.press = Glide(self, PRESS_MS)
        self.toggled.connect(lambda checked: self.chosen.to(float(checked)))
        self.pressed.connect(lambda: self.press.to(1.0))
        self.released.connect(lambda: self.press.to(0.0))
        self.focused_by_mouse = False


    #* Skips the animation, for when the dialog opens with a choice already made
    def settle(self) -> None:
        self.chosen.jump(float(self.isChecked()))


    def sizeHint(self) -> QSize:
        self.ensurePolished()
        text_width = self.fontMetrics().horizontalAdvance(self.text())
        return QSize(2 * ROW_PADDING + CIRCLE_SIZE + CIRCLE_TEXT_GAP + text_width, ROW_HEIGHT)


    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()


    #* A plain QRadioButton only reacts to clicks on its circle and text
    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)


    def enterEvent(self, event) -> None:
        self.hover.to(1.0)
        super().enterEvent(event)


    def leaveEvent(self, event) -> None:
        self.hover.to(0.0)
        super().leaveEvent(event)


    def focusInEvent(self, event) -> None:
        self.focused_by_mouse = event.reason() == Qt.FocusReason.MouseFocusReason
        super().focusInEvent(event)


    #* Only for whoever is using the keyboard: a dialog focuses its first button just by opening
    def shows_focus(self) -> bool:
        return (self.hasFocus() and not self.focused_by_mouse
                and self.window().testAttribute(Qt.WidgetAttribute.WA_KeyboardFocusChange))


    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_row(painter)
        self.paint_circle(painter)

        text_rect = self.rect().adjusted(ROW_PADDING + CIRCLE_SIZE + CIRCLE_TEXT_GAP, 0, 0, 0)
        lit = max(self.hover.value, float(self.isChecked()))
        painter.setPen(mix(self.text_color, self.active_text_color, lit))
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())


    def paint_row(self, painter: QPainter) -> None:
        background = QColor(self.hover_bg_color)
        background.setAlphaF(self.hover.value)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(background)
        painter.drawRoundedRect(QRectF(self.rect()), ROW_RADIUS, ROW_RADIUS)

        if self.shows_focus():
            inset = FOCUS_WIDTH / 2
            painter.setPen(QPen(self.active_color, FOCUS_WIDTH))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(inset, inset, -inset, -inset),
                                    ROW_RADIUS - inset, ROW_RADIUS - inset)


    def paint_circle(self, painter: QPainter) -> None:
        #* The knob may go past its size for a moment, but there's no color past the last one
        filled = min(max(self.chosen.value, 0.0), 1.0)
        scale = 1 - PRESS_SHRINK * self.press.value
        center = QPointF(ROW_PADDING + CIRCLE_SIZE / 2, self.height() / 2)

        ring = mix(self.ring_color, QColor("white"), HOVER_LIGHTEN * self.hover.value)
        fill = QColor(self.active_color)
        fill.setAlphaF(filled)
        painter.setPen(QPen(mix(ring, self.active_color, filled), RING_WIDTH))
        painter.setBrush(fill)
        radius = (CIRCLE_SIZE - RING_WIDTH) / 2 * scale
        painter.drawEllipse(center, radius, radius)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.knob_color)
        radius = KNOB_SIZE / 2 * max(self.chosen.value, 0.0) * scale
        painter.drawEllipse(center, radius, radius)
