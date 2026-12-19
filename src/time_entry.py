"""Google-timer style entry for the HH:MM:SS fields.

Digits slide in from the right of the selected slot and push the previous ones left, into the
slots before it: with seconds selected, typing 3,0,0 gives 00:00:03 -> 00:00:30 -> 00:03:00.
Backspace slides them back out. A digit that would make the total reach 24h is refused.
Minutes/seconds above 59 are allowed while typing (9,0,0 has to pass through 00:00:90 to reach
00:09:00) and are normalized into a real time when the timer starts.
"""
from PyQt6.QtCore import QObject, QEvent, Qt, pyqtSignal
from PyQt6.QtWidgets import QLineEdit

SLOT_COUNT = 3
MAX_SECONDS = 24 * 3600 - 1 #* 23:59:59

#* Keys the fields handle on their own: moving focus to/from the clock with Tab
PASSTHROUGH_KEYS = {Qt.Key.Key_Tab, Qt.Key.Key_Backtab}
ENTER_KEYS = {Qt.Key.Key_Return, Qt.Key.Key_Enter} #* Enter is the one on the numpad


#> ――――――――――――――― DIGIT MATH (no widgets involved) ―――――――――――――――

def to_digits(texts: list[str]) -> str:
    """The 3 fields' texts as one 6 digit string, e.g. ["", "5", "30"] -> "000530" """
    return "".join(text.rjust(2, "0") for text in texts)


def total_seconds(digits: str) -> int:
    h, m, s = (int(digits[i:i + 2]) for i in range(0, 6, 2))
    return h * 3600 + m * 60 + s


def shift_in(digits: str, slot: int, digit: str) -> str | None:
    """Slides digit in at the right of slot, pushing that slot and the ones before it left.
    Returns None when it's refused: a non-zero digit would fall off, or 24h would be reached."""
    end = 2 * (slot + 1)
    head = digits[:end]
    if head[0] != "0":
        return None
    shifted = head[1:] + digit + digits[end:]
    return shifted if total_seconds(shifted) <= MAX_SECONDS else None


def shift_out(digits: str, slot: int) -> str:
    """Backspace: slides the slot and the ones before it one digit to the right"""
    end = 2 * (slot + 1)
    return "0" + digits[:end - 1] + digits[end:]


def to_texts(digits: str) -> list[str]:
    """Back to field texts. Leading zero slots stay empty, so they show the gray "00" placeholder"""
    return [
        digits[i:i + 2] if int(digits[:i + 2]) else ""
        for i in range(0, 6, 2)
    ]

#> ――――――――――――――― KEYBOARD HANDLING ―――――――――――――――

class TimeEntry(QObject):
    """Takes over the keyboard of the 3 digits fields: digits/Backspace shift the time,
    Left/Right move between slots, Enter emits submitted. Every other key is swallowed,
    so nothing else can edit them"""
    submitted = pyqtSignal()

    def __init__(self, fields: list[QLineEdit]):
        super().__init__(fields[0])
        self.fields = fields
        for field in fields:
            field.installEventFilter(self)
            #* Paste, cut and undo would bypass the shifting rules
            field.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            field.setAcceptDrops(False)


    def eventFilter(self, field: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.FocusIn:
            field.setCursorPosition(len(field.text()))
            return False
        #* A text field claims Space for typing. Not claiming it lets the window's Space shortcut
        #* (pause/resume) fire while a field has focus, which is nearly always
        if event.type() == QEvent.Type.ShortcutOverride and event.key() == Qt.Key.Key_Space:
            return True
        if event.type() != QEvent.Type.KeyPress or event.key() in PASSTHROUGH_KEYS:
            return False

        slot = self.fields.index(field)
        key = event.key()
        if key in ENTER_KEYS:
            self.submitted.emit()
        elif key == Qt.Key.Key_Left and slot > 0:
            self.fields[slot - 1].setFocus()
        elif key == Qt.Key.Key_Right and slot < SLOT_COUNT - 1:
            self.fields[slot + 1].setFocus()
        elif not field.isReadOnly():
            if event.text().isdigit() and len(event.text()) == 1:
                self.apply(shift_in(self.digits(), slot, event.text()), field)
            elif key == Qt.Key.Key_Backspace:
                self.apply(shift_out(self.digits(), slot), field)
        return True


    def digits(self) -> str:
        return to_digits([field.text() for field in self.fields])


    def apply(self, digits: str | None, focused: QLineEdit) -> None:
        if digits is None:
            return
        for field, text in zip(self.fields, to_texts(digits)):
            field.setText(text)
        focused.setCursorPosition(len(focused.text()))
