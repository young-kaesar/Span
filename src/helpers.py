from PyQt6.QtCore import QCoreApplication, QDir, QRect, Qt
from PyQt6.QtWidgets import QApplication, QGraphicsOpacityEffect
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPixmap
from config import DEFAULT_PREFERENCES, FONT_PATH, ICONS, ICONS_PATH, SOUND_NAMES, preset_label_key
from style import STYLESHEET, WINDOW_BG_COLOR, WINDOW_RADIUS, DIM_OPACITY
from tooltip import ToolTips


def sound_label(key: str, default_key: str | None = None) -> str:
    label = QCoreApplication.translate("Sounds", SOUND_NAMES[key])
    if key != default_key:
        return label
    #: {} is the name of a sound
    return QCoreApplication.translate("Sounds", "{} (Default)").format(label)


def default_preset_label(n: int) -> str:
    return QCoreApplication.translate("Presets", DEFAULT_PREFERENCES[preset_label_key(n)])


#* The user's own label as it is, or the default one in the app's language
def preset_label(prefs, n: int) -> str:
    key = preset_label_key(n)
    label = prefs.get(key=key)
    return default_preset_label(n) if label == DEFAULT_PREFERENCES[key] else label


#* The font is loaded before the stylesheet asks for it, so no widget is sized with a fallback first
def apply_app_look(app: QApplication) -> None:
    QFontDatabase.addApplicationFont(str(FONT_PATH))
    #* For the stylesheet's url(icons:...)
    QDir.addSearchPath("icons", str(ICONS_PATH))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    #* Parented to the app, which keeps it alive
    app.installEventFilter(ToolTips(app))


#* The stylesheet's font-weight has no effect on Inter, a variable font. Sizes still come from there
def set_font_weight(widget, weight: int) -> None:
    font = widget.font()
    font.setVariableAxis(QFont.Tag("wght"), weight)
    widget.setFont(font)


def refresh_style(widget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)


#* Frameless windows are translucent, so their rounded background is painted by hand
def paint_rounded_background(widget, rect: QRect, radius: int = WINDOW_RADIUS) -> None:
    painter = QPainter(widget)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(WINDOW_BG_COLOR))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(rect, radius, radius)


def icon_pixmap(icon_key: str, width: int) -> QPixmap:
    return QIcon(str(ICONS[icon_key])).pixmap(width, width) #* Sharp on high resolution screens too


#* Dims a group of controls that only matter once something else is on. Toggle it with setEnabled:
#* it's off at rest, where it would needlessly render the widget through an offscreen pixmap
def make_dim_effect(widget) -> QGraphicsOpacityEffect:
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(DIM_OPACITY)
    effect.setEnabled(False)
    widget.setGraphicsEffect(effect)
    return effect
