"""Google-timer style entry for the HH:MM:SS fields.

Digits slide in from the right of the selected slot and push the previous ones left, into the
slots before it: with seconds selected, typing 3,0,0 gives 00:00:03 -> 00:00:30 -> 00:03:00.
Backspace slides them back out. A digit that would make the total reach 24h is refused.
Minutes/seconds above 59 are allowed while typing (9,0,0 has to pass through 00:00:90 to reach
00:09:00) and are normalized into a real time when the timer starts.
"""
import helpers
from style import PLACEHOLDER_COLOR, ERROR_COLOR

from PyQt6.QtCore import QObject, QEvent, QRectF, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPalette
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLineEdit, QStyle, QStyleOptionFrame, QWidget

SLOT_COUNT = 3
MAX_SECONDS = 24 * 3600 - 1 #* 23:59:59

#* Keys left to the window: Tab moves focus to/from the clock, Escape closes a dialog
PASSTHROUGH_KEYS = {Qt.Key.Key_Tab, Qt.Key.Key_Backtab, Qt.Key.Key_Escape}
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


def to_time_text(seconds: int) -> str:
    """A real HH:MM:SS, normalizing what was typed: 90 seconds -> "00:01:30" """
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def to_texts(digits: str) -> list[str]:
    """Back to field texts. Leading zero slots stay empty, so they show a gray "00" (see DigitSlot)"""
    return [
        digits[i:i + 2] if int(digits[:i + 2]) else ""
        for i in range(0, 6, 2)
    ]

#> ――――――――――――――― ONE SLOT ―――――――――――――――

EMPTY_SLOT_TEXT = "00"


class DigitSlot(QLineEdit):
    """One HH/MM/SS slot. Its digits, the gray "00" of an empty slot and the cursor are drawn here,
    centered in the slot. Qt draws a placeholder a few px off from where it draws real text, so the
    gaps around the colons changed with a slot being empty or not; and it's hidden in a focused,
    centered field. With both drawn in the same spot, the slot's width alone sets the gaps"""

    def __init__(self, parent: QWidget, side_gap: int):
        super().__init__(parent)
        self.side_gap = side_gap
        self.empty_color = QColor(PLACEHOLDER_COLOR)
        self.warning = False
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        #* Qt's own cursor blink only repaints where Qt would put the cursor, so this one blinks itself
        self.cursor_on = True
        self.blink = QTimer(self)
        self.blink.setInterval(max(QApplication.cursorFlashTime() // 2, 0))
        self.blink.timeout.connect(self.toggle_cursor)
        self.textChanged.connect(self.show_cursor)


    #* "00" plus side_gap on each side. Called once the stylesheet's font is applied
    def fit_width(self) -> None:
        self.ensurePolished()
        self.setFixedWidth(self.fontMetrics().horizontalAdvance(EMPTY_SLOT_TEXT) + 2 * self.side_gap)


    def set_empty_color(self, color: QColor) -> None:
        self.empty_color = QColor(color)
        self.update()


    #* Digits and the empty "00" alike go red. Only the digits: colons are separate labels.
    #* The cursor comes back solid once it's over, not halfway through a blink
    def set_warning(self, warning: bool) -> None:
        self.warning = warning
        self.show_cursor()


    def toggle_cursor(self) -> None:
        self.cursor_on = not self.cursor_on
        self.update()


    #* Solid while typing, like a normal text field; blinking resumes after
    def show_cursor(self) -> None:
        self.cursor_on = True
        if self.blink.interval() and self.hasFocus():
            self.blink.start()
        self.update()


    def focusInEvent(self, event) -> None:
        super().focusInEvent(event)
        self.show_cursor()


    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        self.blink.stop()
        self.update()


    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        option = QStyleOptionFrame()
        self.initStyleOption(option)
        #* Background and border still come from the stylesheet
        self.style().drawPrimitive(QStyle.PrimitiveElement.PE_PanelLineEdit, option, painter, self)

        #* A "00" wide box in the middle of the slot; digits sit at its right, so a lone digit lines up too
        contents = QRectF(self.style().subElementRect(QStyle.SubElement.SE_LineEditContents, option, self))
        metrics = self.fontMetrics()
        box_width = metrics.horizontalAdvance(EMPTY_SLOT_TEXT)
        box = QRectF(contents.center().x() - box_width / 2, contents.top(), box_width, contents.height())

        painter.setFont(self.font())
        if self.warning:
            painter.setPen(QColor(ERROR_COLOR))
        else:
            painter.setPen(self.palette().color(QPalette.ColorRole.Text) if self.text() else self.empty_color)
        painter.drawText(box, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, self.text() or EMPTY_SLOT_TEXT)

        if self.hasFocus() and not self.isReadOnly() and self.cursor_on:
            #* Right after the digits, where typing puts the next one
            width = self.style().pixelMetric(QStyle.PixelMetric.PM_TextCursorWidth, option, self)
            cursor = QRectF(box.right(), box.center().y() - metrics.height() / 2, width, metrics.height())
            painter.fillRect(cursor, self.palette().color(QPalette.ColorRole.Text))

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

#> ――――――――――――――― COMPACT HH:MM:SS FIELD (preferences) ―――――――――――――――

class TimeEdit(QWidget):
    """A small HH:MM:SS field typed into exactly like the timer page's clock: 3 slots driven by
    TimeEntry, with fixed colons between them that can't be erased.
    committed is emitted on Enter and when focus leaves the 3 slots (moving between them doesn't count)"""
    committed = pyqtSignal()

    def __init__(self, text: str, width: int, slot_side_gap: int):
        super().__init__()
        self.setObjectName("time-edit")
        #* A plain QWidget ignores the stylesheet's border (the underline) without this
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedWidth(width)

        self.slots = [DigitSlot(self, side_gap=slot_side_gap) for _ in range(SLOT_COUNT)]
        self.colons = [QLabel(":", self) for _ in range(SLOT_COUNT - 1)]

        layout = QHBoxLayout(self)
        #* 1px more at the bottom for the underline drawn there
        layout.setContentsMargins(0, 5, 0, 6)
        layout.setSpacing(0)
        layout.addStretch()
        for i, slot in enumerate(self.slots):
            if i:
                layout.addWidget(self.colons[i - 1])
            slot.setObjectName("time-edit-slot")
            slot.fit_width()
            slot.installEventFilter(self)
            layout.addWidget(slot)
        layout.addStretch()
        for colon in self.colons:
            colon.setObjectName("time-edit-colon")
            colon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        #* Tab lands on seconds, where typing starts; the arrows reach the other slots
        for slot in self.slots[:-1]:
            slot.setFocusPolicy(Qt.FocusPolicy.ClickFocus)

        self.entry = TimeEntry(self.slots)
        self.entry.submitted.connect(self.committed)
        self.setText(text)
        self.setReadOnly(False)


    def eventFilter(self, slot: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.FocusIn:
            self.set_state("focused", True)
        #* By the time a slot hears it lost focus, the app already knows who has it now
        elif event.type() == QEvent.Type.FocusOut and QApplication.focusWidget() not in self.slots:
            self.set_state("focused", False)
            self.committed.emit()
        return False


    def text(self) -> str:
        """The time as typed, e.g. "00:00:90" (not normalized, see seconds())"""
        digits = self.entry.digits()
        return ":".join(digits[i:i + 2] for i in range(0, 6, 2))


    def setText(self, text: str) -> None:
        for slot, slot_text in zip(self.slots, to_texts(text.replace(":", ""))):
            slot.setText(slot_text)


    def seconds(self) -> int:
        return total_seconds(self.entry.digits())


    def isReadOnly(self) -> bool:
        return self.slots[0].isReadOnly()


    def setReadOnly(self, read_only: bool) -> None:
        for slot in self.slots:
            slot.setReadOnly(read_only)
            #* The gray "00" means "not set" while editable. Read-only (presets off) the whole field is
            #* dimmed already; a gray "00" on top would come out darker than the digits next to it
            slot.set_empty_color(slot.palette().color(QPalette.ColorRole.Text) if read_only else QColor(PLACEHOLDER_COLOR))
        self.set_state("readOnly", read_only)


    #* Dynamic properties the stylesheet reads; a re-polish makes it notice the change
    def set_state(self, name: str, value: bool) -> None:
        for widget in (self, *self.slots, *self.colons):
            widget.setProperty(name, value)
            helpers.refresh_style(widget)
