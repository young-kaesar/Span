import re
from PyQt6.QtCore import QTime, Qt
from PyQt6.QtGui import QColor, QPainter, QPixmap
from config import ICONS
from style import WINDOW_BG_COLOR, WINDOW_RADIUS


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


#* This helper function is to fix non proper fields when saving preset times
#* "3" -> "03:00:00" or "3:5:0" -> "03:05:00"
#* and it returns None for when it's not a valid time under 24 hrs or 00:00:00
def normalize_time(text: str) -> str | None:
    parts = text.strip().split(":")
    if len(parts) > 3 or not all(re.fullmatch(r"[0-9]{0,2}", part) for part in parts):
        return None

    h, m, s = (int(part or 0) for part in parts + ["0"] * (3 - len(parts)))
    time = QTime(h, m, s)
    if not time.isValid() or time == QTime(0, 0, 0):
        return None
    return time.toString("HH:mm:ss")