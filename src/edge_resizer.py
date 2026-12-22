from style import WINDOW_RADIUS
from window_shadow import WindowShadow

from PyQt6.QtGui import QCursor, QGuiApplication
from PyQt6.QtCore import QObject, QEvent, QPoint, Qt
from PyQt6.QtWidgets import QWidget


#* How far in from each edge of the window's body the pointer resizes instead of reaching the content
EDGE_MARGIN = 8
#* Along an edge, this close to a corner counts as the corner. The rounded corners leave
#* little window to aim at, so a diagonal grab shouldn't need pixel precision
CORNER_REACH = WINDOW_RADIUS

EDGE_CURSORS = {
    Qt.Edge.LeftEdge | Qt.Edge.TopEdge: Qt.CursorShape.SizeFDiagCursor,
    Qt.Edge.RightEdge | Qt.Edge.BottomEdge: Qt.CursorShape.SizeFDiagCursor,
    Qt.Edge.RightEdge | Qt.Edge.TopEdge: Qt.CursorShape.SizeBDiagCursor,
    Qt.Edge.LeftEdge | Qt.Edge.BottomEdge: Qt.CursorShape.SizeBDiagCursor,
    Qt.Edge.LeftEdge: Qt.CursorShape.SizeHorCursor,
    Qt.Edge.RightEdge: Qt.CursorShape.SizeHorCursor,
    Qt.Edge.TopEdge: Qt.CursorShape.SizeVerCursor,
    Qt.Edge.BottomEdge: Qt.CursorShape.SizeVerCursor,
}

POINTER_EVENTS = (QEvent.Type.MouseMove, QEvent.Type.Enter)
PRESS_EVENTS = (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick)
#* Anything after which the pointer is no longer on this window's edge
GONE_EVENTS = (QEvent.Type.Leave, QEvent.Type.Hide, QEvent.Type.WindowBlocked)


class EdgeResizer(QObject):
    """Resizing from the edges of a frameless window: the matching cursor on hover, and the
    drag handed to the system (which also draws the cursor while it lasts)."""

    def __init__(self, window: QWidget, shadow: WindowShadow):
        super().__init__(window)
        self.window = window
        self.shadow = shadow
        self.cursor_shown = False


    #* Watches the native window, which gets every pointer event before any widget does. The
    #* title bar and the page cover the edges, so the window widget itself would only hear about
    #* the pointer there while a button is held. Safe to repeat: a filter is only installed once
    def watch(self) -> None:
        self.window.windowHandle().installEventFilter(self)


    def edges_at(self, pos: QPoint) -> Qt.Edge:
        edges = Qt.Edge(0)
        if self.window.isMaximized() or self.window.isFullScreen():
            return edges
        #* The bit of shadow around the body that still gets the pointer counts as the edge too
        body = self.shadow.body()
        x, y = pos.x() - body.x(), pos.y() - body.y()
        width, height = body.width(), body.height()
        if not (x < EDGE_MARGIN or y < EDGE_MARGIN or x >= width - EDGE_MARGIN or y >= height - EDGE_MARGIN):
            return edges

        if x < CORNER_REACH:
            edges |= Qt.Edge.LeftEdge
        elif x >= width - CORNER_REACH:
            edges |= Qt.Edge.RightEdge
        if y < CORNER_REACH:
            edges |= Qt.Edge.TopEdge
        elif y >= height - CORNER_REACH:
            edges |= Qt.Edge.BottomEdge
        return edges


    def eventFilter(self, obj, event) -> bool:
        kind = event.type()
        if kind in POINTER_EVENTS:
            #* Even with a button held: after a resize the system may never report the release
            self.show_cursor(self.edges_at(event.position().toPoint()))

        elif kind in PRESS_EVENTS and event.button() == Qt.MouseButton.LeftButton:
            edges = self.edges_at(event.position().toPoint())
            if edges:
                if kind == QEvent.Type.MouseButtonPress:
                    self.start_resize(edges)
                #* Kept from the widgets underneath: the title bar would start a move as well,
                #* and a field would take focus
                return True

        elif kind in GONE_EVENTS:
            self.show_cursor(Qt.Edge(0))

        return False


    def start_resize(self, edges: Qt.Edge) -> None:
        self.window.windowHandle().startSystemResize(edges)


    #* An application wide override, so a widget with its own cursor (a field, a pointer
    #* button) can't cover it near the edge. Always lifted once the pointer moves off the edge
    def show_cursor(self, edges: Qt.Edge) -> None:
        shape = EDGE_CURSORS.get(edges)
        if shape is None:
            if self.cursor_shown:
                QGuiApplication.restoreOverrideCursor()
                self.cursor_shown = False
        elif self.cursor_shown:
            QGuiApplication.changeOverrideCursor(QCursor(shape))
        else:
            QGuiApplication.setOverrideCursor(QCursor(shape))
            self.cursor_shown = True
