"""Rounded, borderless tooltips with a soft shadow, in the app's font and colors.
Qt's own tooltip is an opaque window, so it can't round its corners or cast a shadow"""
from PyQt6 import sip
from PyQt6.QtCore import QObject, QEvent, QPoint, QTimer, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout, QGraphicsDropShadowEffect

SHADOW_BLUR = 18
SHADOW_OFFSET = 4
SHADOW_COLOR = QColor(0, 0, 0, 150)
#* Transparent room around the body for the shadow to fade out in
SHADOW_MARGIN = 14
#* Where the body's top-left corner sits from the pointer, like Qt's own tooltip
POINTER_OFFSET = QPoint(2, 20)
SHOW_MS = 10_000

HIDE_ON_ANY = {
    QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick, QEvent.Type.KeyPress,
    QEvent.Type.Wheel, QEvent.Type.WindowDeactivate,
}
HIDE_ON_OWNER = {QEvent.Type.Leave, QEvent.Type.Hide}


class ToolTip(QWidget):
    def __init__(self, owner: QWidget, text: str):
        #* Parented to the hovered widget like Qt's own, so Wayland knows which window it pops up from
        super().__init__(owner, Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.body = QLabel(text, self)
        self.body.setObjectName("tooltip-body")
        shadow = QGraphicsDropShadowEffect(self.body)
        shadow.setBlurRadius(SHADOW_BLUR)
        shadow.setOffset(0, SHADOW_OFFSET)
        shadow.setColor(SHADOW_COLOR)
        self.body.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN, SHADOW_MARGIN)
        layout.addWidget(self.body)
        self.adjustSize()


    def show_at(self, pointer: QPoint) -> None:
        pos = pointer + POINTER_OFFSET - QPoint(SHADOW_MARGIN, SHADOW_MARGIN)
        #* Kept on screen where the platform lets a window place itself (Wayland's compositor does it there)
        screen = self.parentWidget().screen().availableGeometry()
        pos.setX(max(screen.left(), min(pos.x(), screen.right() - self.width())))
        pos.setY(max(screen.top(), min(pos.y(), screen.bottom() - self.height())))
        self.move(pos)
        self.show()


class ToolTips(QObject):
    """Installed on the app: shows a ToolTip for every widget's toolTip() instead of Qt's own"""

    def __init__(self, parent: QObject):
        super().__init__(parent)
        self.tip: ToolTip | None = None
        self.owner: QWidget | None = None
        self.expiry = QTimer(self)
        self.expiry.setSingleShot(True)
        self.expiry.setInterval(SHOW_MS)
        self.expiry.timeout.connect(self.hide_tip)


    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        kind = event.type()
        if kind == QEvent.Type.ToolTip:
            #* A widget without a tooltip passes the event on to its parent, which may have one
            if isinstance(obj, QWidget) and obj.toolTip():
                self.show_tip(obj, event.globalPos())
                return True
        elif self.tip and (kind in HIDE_ON_ANY or (kind in HIDE_ON_OWNER and obj is self.owner)):
            self.hide_tip()
        return False


    def show_tip(self, owner: QWidget, pointer: QPoint) -> None:
        #* Qt keeps sending ToolTip events while the pointer rests; the shown tip just stays put
        if not (self.tip and owner is self.owner and self.tip.body.text() == owner.toolTip()):
            self.hide_tip()
            self.owner = owner
            self.tip = ToolTip(owner, owner.toolTip())
            self.tip.show_at(pointer)
        self.expiry.start()


    def hide_tip(self) -> None:
        self.expiry.stop()
        #* Deleted along with its owner if that went first
        if self.tip and not sip.isdeleted(self.tip):
            self.tip.hide()
            self.tip.deleteLater()
        self.tip = None
        self.owner = None
