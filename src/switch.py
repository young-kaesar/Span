from glide import Glide, mix

from PyQt6.QtCore import Qt, QEvent, QEasingCurve, QRectF
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QCheckBox

SWITCH_SIZE = (48, 24)
KNOB_MARGIN = 3
#* How far toward white the pill and knob go while hovered: just a touch
HOVER_LIGHTEN = 0.12
SLIDE_MS = 300
HOVER_MS = 160


class Switch(QCheckBox):
    """On/off toggle: a pill whose knob slides across when checked. Any way of checking it
    (click, Space, setChecked) animates the knob"""

    def __init__(self, checked: bool, bg_color: str, circle_color: str, active_color: str):
        super().__init__()
        self.setFixedSize(*SWITCH_SIZE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.bg_color = QColor(bg_color)
        self.circle_color = QColor(circle_color)
        self.active_color = QColor(active_color)

        self.setChecked(checked)
        self.knob = Glide(self, SLIDE_MS, QEasingCurve.Type.InOutCubic) #* 0.0 = left (off), 1.0 = right (on)
        self.knob.jump(float(checked))
        self.toggled.connect(lambda checked: self.knob.to(float(checked)))
        self.hover = Glide(self, HOVER_MS)


    def enterEvent(self, event) -> None:
        if self.isEnabled():
            self.hover.to(1.0)
        super().enterEvent(event)


    def leaveEvent(self, event) -> None:
        self.hover.to(0.0)
        super().leaveEvent(event)


    #* No pointing hand, and no hover glow, on a switch that can't be flipped
    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.EnabledChange:
            self.setCursor(Qt.CursorShape.PointingHandCursor if self.isEnabled() else Qt.CursorShape.ArrowCursor)
            if not self.isEnabled():
                self.hover.jump(0.0)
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
        white, glow = QColor("white"), HOVER_LIGHTEN * self.hover.value
        painter.setBrush(mix(self.active_color if self.isChecked() else self.bg_color, white, glow))
        painter.drawRoundedRect(rect, radius, radius)

        diameter = rect.height() - 2 * KNOB_MARGIN
        travel = rect.width() - diameter - 2 * KNOB_MARGIN
        painter.setBrush(mix(self.circle_color, white, glow))
        painter.drawEllipse(QRectF(KNOB_MARGIN + self.knob.value * travel, KNOB_MARGIN, diameter, diameter))
