from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QGraphicsOpacityEffect
from PyQt6.QtGui import QColor, QPainter, QPixmap
from config import ICONS
from style import WINDOW_BG_COLOR, WINDOW_RADIUS, DIM_OPACITY


def sound_label(key: str, sounds: dict, no_sound: str, default_key: str | None = None) -> str:
    label = sounds[key].stem.title().replace("-", " ") if key != no_sound else no_sound
    return f"{label} (Default)" if key == default_key else label


def refresh_style(widget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)


#* Frameless windows are translucent, so their rounded background is painted by hand
def paint_rounded_background(widget) -> None:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(WINDOW_BG_COLOR))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(widget.rect(), WINDOW_RADIUS, WINDOW_RADIUS)


def icon_pixmap(icon_key: str, width: int) -> QPixmap:
    return QPixmap(str(ICONS[icon_key])).scaledToWidth(width, Qt.TransformationMode.SmoothTransformation)


#* Dims a group of controls that only matter once something else is on. Toggle it with setEnabled:
#* it's off at rest, where it would needlessly render the widget through an offscreen pixmap
def make_dim_effect(widget) -> QGraphicsOpacityEffect:
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(DIM_OPACITY)
    effect.setEnabled(False)
    widget.setGraphicsEffect(effect)
    return effect
