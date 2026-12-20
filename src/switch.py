from PyQt6.QtCore import Qt, QEvent, QRectF, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QCheckBox

SWITCH_SIZE = (48, 24)
KNOB_MARGIN = 3


class Switch(QCheckBox):
    """On/off toggle: a pill whose knob slides across when checked. Any way of checking it
    (click, Space, setChecked) animates the knob"""

    def __init__(self, checked: bool, bg_color: str, circle_color: str, active_color: str, duration_ms: int = 300):
        super().__init__()
        self.setFixedSize(*SWITCH_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.bg_color = QColor(bg_color)
        self.circle_color = QColor(circle_color)
        self.active_color = QColor(active_color)

        self.setChecked(checked)
        self._knob = float(checked) #* 0.0 = left (off), 1.0 = right (on)
        self.animation = QPropertyAnimation(self, b"knob", self)
        self.animation.setDuration(duration_ms)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.toggled.connect(self.slide)


    def get_knob(self) -> float:
        return self._knob


    def set_knob(self, value: float) -> None:
        self._knob = value
        self.update()

    knob = pyqtProperty(float, get_knob, set_knob)


    def slide(self, checked: bool) -> None:
        self.animation.stop()
        self.animation.setStartValue(self._knob)
        self.animation.setEndValue(float(checked))
        self.animation.start()


    #* No pointing hand over a switch that can't be flipped
    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.EnabledChange:
            self.setCursor(Qt.CursorShape.PointingHandCursor if self.isEnabled() else Qt.CursorShape.ArrowCursor)
        super().changeEvent(event)


    #* A plain QCheckBox only reacts to clicks on its small indicator; the whole pill should count
    def hitButton(self, pos) -> bool:
        return self.rect().contains(pos)


    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        rect = QRectF(self.rect())
        radius = rect.height() / 2
        painter.setBrush(self.active_color if self.isChecked() else self.bg_color)
        painter.drawRoundedRect(rect, radius, radius)

        diameter = rect.height() - 2 * KNOB_MARGIN
        travel = rect.width() - diameter - 2 * KNOB_MARGIN
        painter.setBrush(self.circle_color)
        painter.drawEllipse(QRectF(KNOB_MARGIN + self._knob * travel, KNOB_MARGIN, diameter, diameter))
