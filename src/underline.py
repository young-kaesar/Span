from glide import Glide, mix
from style import UNDERLINE_COLOR, UNDERLINE_ACTIVE_COLOR

from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QApplication, QWidget

FADE_MS = 180


class Underline(QWidget):
    """The line at the bottom of a field, which turns blue while the field has the focus. Not a stylesheet
    border: those change at once, and this fades. A read-only field never lights up.
    "parts" are for a field made of several ones, where moving between them keeps it lit"""

    def __init__(self, field: QWidget, parts: list[QWidget] | None = None):
        super().__init__(field)
        self.field = field
        self.parts = parts or [field]
        self.lit = Glide(self, FADE_MS)
        self.color = QColor(UNDERLINE_COLOR)
        self.active_color = QColor(UNDERLINE_ACTIVE_COLOR)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        for widget in {field, *self.parts}:
            widget.installEventFilter(self)


    def eventFilter(self, widget: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.Resize and widget is self.field:
            self.setGeometry(0, self.field.height() - 1, self.field.width(), 1)
        #* By the time a widget hears it lost the focus, the app already knows who has it now
        elif kind in (QEvent.Type.FocusIn, QEvent.Type.FocusOut) and widget in self.parts:
            self.lit.to(float(QApplication.focusWidget() in self.parts and not self.field.isReadOnly()))
        return False


    def paintEvent(self, event) -> None:
        QPainter(self).fillRect(self.rect(), mix(self.color, self.active_color, self.lit.value))
