import pytest
from PyQt6.QtCore import QEvent, QPoint, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from edge_resizer import CORNER_REACH


@pytest.fixture
def shown(qtbot, base):
    base.show()
    qtbot.waitExposed(base)
    yield base
    #* An override cursor left behind would leak into every later test
    while QGuiApplication.overrideCursor():
        QGuiApplication.restoreOverrideCursor()


#* From the body's corner: where the window has a shadow, the body starts further in
def in_body(base, x, y):
    return base.shadow.body().topLeft() + QPoint(x, y)


def body_size(base):
    return base.shadow.body().width(), base.shadow.body().height()


def hover(base, x, y):
    QTest.mouseMove(base.windowHandle(), in_body(base, x, y))


#* On a real Wayland session the compositor sends its own enter/leave for a newly shown window
#* (wherever the real pointer is), which can land right after the simulated hover. Repeating the
#* hover until the cursor matches rides that out
def hover_expecting(qtbot, base, x, y, shape):
    qtbot.waitUntil(lambda: hover(base, x, y) or cursor_shape() == shape, timeout=1000)


def cursor_shape():
    cursor = QGuiApplication.overrideCursor()
    return cursor.shape() if cursor else None


#* Positions as fractions of the window, so they hold at any size. Most of them sit over the title
#* bar or the page, which used to swallow the hover
@pytest.mark.parametrize("where, shape", [
    (lambda w, h: (w // 2, 2), Qt.CursorShape.SizeVerCursor),
    (lambda w, h: (w // 2, h - 2), Qt.CursorShape.SizeVerCursor),
    (lambda w, h: (2, h // 2), Qt.CursorShape.SizeHorCursor),
    (lambda w, h: (w - 2, h - 2), Qt.CursorShape.SizeFDiagCursor),
    #* Along the top edge but near the right corner: still the corner
    (lambda w, h: (w - CORNER_REACH + 2, 2), Qt.CursorShape.SizeBDiagCursor),
    (lambda w, h: (w // 2, h // 2), None),
])
def test_hover_shows_the_cursor_of_the_edge_under_it(qtbot, shown, where, shape):
    hover_expecting(qtbot, shown, *where(*body_size(shown)), shape)


def test_resize_cursor_goes_away_off_the_edge(qtbot, shown):
    width, height = body_size(shown)
    hover_expecting(qtbot, shown, 2, height // 2, Qt.CursorShape.SizeHorCursor)
    hover(shown, width // 2, height // 2)
    assert cursor_shape() is None

    hover_expecting(qtbot, shown, 2, height // 2, Qt.CursorShape.SizeHorCursor)
    QApplication.sendEvent(shown.windowHandle(), QEvent(QEvent.Type.Leave))
    assert cursor_shape() is None


def test_pressing_an_edge_resizes_instead_of_dragging_the_title_bar(shown, monkeypatch):
    resizes = []
    monkeypatch.setattr(shown.edge_resizer, "start_resize", resizes.append)
    presses = []
    shown.title_bar.mousePressEvent = lambda event: presses.append(event)

    top_edge, title_bar = (in_body(shown, body_size(shown)[0] // 2, y) for y in (2, 20))
    QTest.mousePress(shown.windowHandle(), Qt.MouseButton.LeftButton, pos=top_edge)
    QTest.mouseRelease(shown.windowHandle(), Qt.MouseButton.LeftButton, pos=top_edge)
    assert resizes == [Qt.Edge.TopEdge]
    assert presses == []

    #* Further down the title bar is the title bar again
    QTest.mousePress(shown.windowHandle(), Qt.MouseButton.LeftButton, pos=title_bar)
    assert len(resizes) == 1 and len(presses) == 1


def test_maximized_window_has_no_resize_edges(shown):
    shown.showMaximized()
    hover(shown, 2, body_size(shown)[1] // 2)
    assert cursor_shape() is None
