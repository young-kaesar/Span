from PyQt6.QtCore import QEvent, QObject, Qt
from PyQt6.QtGui import QValidator
from PyQt6.QtWidgets import QSpinBox

from underline import Underline


class MinutesBox(QSpinBox):
    """A number of minutes that is typed, scrolled, or stepped with its arrows. Left empty, it goes back
    to the minimum. valueChanged waits until the typing is over"""

    def __init__(self, min_value: int, max_value: int, width: int):
        super().__init__()
        self.setObjectName("minutes-box")
        self.setRange(min_value, max_value)
        self.setKeyboardTracking(False)
        self.setFixedWidth(width)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.underline = Underline(self)

        self.selects_on_click = False
        self.lineEdit().installEventFilter(self)


    #* The click that enters the box selects the number, so typing replaces it. Later ones place the cursor
    def focusInEvent(self, event) -> None:
        self.selects_on_click = event.reason() == Qt.FocusReason.MouseFocusReason
        super().focusInEvent(event)


    #* Once released: until then, the slightest move of the mouse would change the selection
    def eventFilter(self, widget: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.MouseButtonRelease and self.selects_on_click:
            self.selects_on_click = False
            #* Unless part of it was selected by dragging
            if not self.lineEdit().hasSelectedText():
                self.selectAll()
        return super().eventFilter(widget, event)


    #* Refuses anything else as it's typed, a 0 at the beginning included. Empty is only fine while typing
    def validate(self, text: str, pos: int) -> tuple[QValidator.State, str, int]:
        if not text:
            return QValidator.State.Intermediate, text, pos
        is_number = text.isascii() and text.isdigit() and text[0] != "0"
        fits = is_number and self.minimum() <= int(text) <= self.maximum()
        return (QValidator.State.Acceptable if fits else QValidator.State.Invalid), text, pos


    #* Called once the typing is over, with a text that's still not a number: an empty one.
    #* Qt would bring the previous number back
    def fixup(self, _text: str) -> str:
        return str(self.minimum())


    #* Qt's own also selects the number on every step
    def stepBy(self, steps: int) -> None:
        self.interpretText() #* Continues from what was being typed
        self.setValue(self.value() + steps)
