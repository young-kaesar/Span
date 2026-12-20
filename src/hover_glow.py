from PyQt6.QtCore import QObject, QEvent, QPropertyAnimation, QEasingCurve, QSize, pyqtProperty
from PyQt6.QtGui import QIcon, QPainter, QColor, QPixmap
from PyQt6.QtWidgets import QPushButton


#* Very subtle on purpose: a touch bigger and a touch brighter
GLOW_SCALE = 0.02
GLOW_BRIGHTNESS = 0.2
GLOW_MS = 160


class HoverGlow(QObject):
    """Grows an icon button's icon slightly and brightens it while hovered, smoothly both ways.
    Only the icon's own pixels get lighter, never its transparent surroundings.
    Disabled, the button is left exactly as Qt draws it."""

    def __init__(self, button: QPushButton):
        super().__init__(button)
        self.button = button
        self.icon = button.icon()
        self.base_size = button.iconSize()
        self._level = 0.0
        #* Fixed at its resting size, so the growing icon never nudges the layout around it
        #* (a width already fixed, like the start button's, is kept)
        hint = button.sizeHint()
        width = button.minimumWidth() if button.minimumWidth() == button.maximumWidth() else hint.width()
        button.setFixedSize(width, hint.height())

        self.animation = QPropertyAnimation(self, b"level", self)
        self.animation.setDuration(GLOW_MS)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        button.installEventFilter(self)


    #* Use this instead of button.setIcon, so the glow keeps applying to the new icon
    def set_icon(self, icon: QIcon) -> None:
        self.icon = icon
        self.render()


    def get_level(self) -> float:
        return self._level


    def set_level(self, level: float) -> None:
        self._level = level
        self.render()


    level = pyqtProperty(float, fget=get_level, fset=set_level)


    def eventFilter(self, obj, event) -> bool:
        kind = event.type()
        if kind == QEvent.Type.Enter and self.button.isEnabled():
            self.glide_to(1.0)
        elif kind == QEvent.Type.Leave:
            self.glide_to(0.0)
        elif kind == QEvent.Type.EnabledChange:
            #* Disabled (e.g. cancel clicked while hovered): straight back to rest, no glow
            if not self.button.isEnabled():
                self.animation.stop()
                self.set_level(0.0)
            elif self.button.underMouse():
                self.glide_to(1.0)
        return False


    def glide_to(self, level: float) -> None:
        self.animation.stop()
        self.animation.setStartValue(self._level)
        self.animation.setEndValue(level)
        self.animation.start()


    def render(self) -> None:
        if self._level == 0.0 or not self.button.isEnabled():
            self.button.setIconSize(self.base_size)
            self.button.setIcon(self.icon)
            return

        size = self.base_size * (1 + GLOW_SCALE * self._level)
        pixmap = self.icon.pixmap(size, self.button.devicePixelRatioF())
        painter = QPainter(pixmap)
        #* SourceAtop paints only where the icon already is
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        painter.fillRect(pixmap.rect(), QColor(255, 255, 255, round(255 * GLOW_BRIGHTNESS * self._level)))
        painter.end()
        self.button.setIconSize(size)
        self.button.setIcon(QIcon(pixmap))
