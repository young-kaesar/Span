from PyQt6.QtCore import QEasingCurve, QVariantAnimation
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QWidget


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
