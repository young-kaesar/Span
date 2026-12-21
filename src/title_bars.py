from config import ICONS

from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton


TITLE_BAR_HEIGHT = 40


def make_title_btn(icon_key: str, object_name: str, icon_size: int | None = None, pointer: bool = True) -> QPushButton:
    btn = QPushButton()
    btn.setIcon(QIcon(str(ICONS[icon_key])))
    if icon_size:
        btn.setIconSize(QSize(icon_size, icon_size))
    btn.setObjectName(object_name)
    #* Window controls shouldn't keep keyboard focus after a click (Space would press them again)
    btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    if pointer:
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
    return btn


def title_bar_layout(parent: QWidget) -> QHBoxLayout:
    layout = QHBoxLayout(parent)
    layout.setContentsMargins(6, 2, 6, 2)
    return layout


class DraggableBar(QWidget):
    """A fixed height strip that moves the whole window when dragged.
    Used bare on the alarm page, where no buttons are shown."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(TITLE_BAR_HEIGHT)


    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()
        super().mousePressEvent(event)


class TitleBar(DraggableBar):
    preferences_btn_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.preferences_btn = make_title_btn("dots_btn", "btn-title", icon_size=18)
        self.minimize_btn = make_title_btn("minimize_btn", "btn-title", pointer=False)
        self.maximize_btn = make_title_btn("maximize_btn", "btn-title", pointer=False)
        self.close_btn = make_title_btn("close_btn", "btn-close", pointer=False)
        #* Optional, see set_maximize_enabled
        self.maximize_btn.hide()
        self.maximize_enabled = False
        self.buttons_visible = True

        layout = title_bar_layout(self)
        layout.setSpacing(4)
        layout.addWidget(self.preferences_btn)
        layout.addStretch()
        layout.addWidget(self.minimize_btn)
        layout.addWidget(self.maximize_btn)
        layout.addWidget(self.close_btn)

        self.preferences_btn.clicked.connect(self.preferences_btn_signal)
        self.minimize_btn.clicked.connect(lambda: self.window().showMinimized())
        self.maximize_btn.clicked.connect(self.toggle_maximized)
        #* Base's closeEvent decides whether this closes the app or minimizes it to tray
        self.close_btn.clicked.connect(lambda: self.window().close())


    #* Without its buttons the bar is still there, as an empty strip to drag the window by
    def set_buttons_visible(self, visible: bool) -> None:
        self.buttons_visible = visible
        for btn in (self.preferences_btn, self.minimize_btn, self.close_btn):
            btn.setVisible(visible)
        self.maximize_btn.setVisible(visible and self.maximize_enabled)


    def set_maximize_enabled(self, enabled: bool) -> None:
        self.maximize_enabled = enabled
        self.maximize_btn.setVisible(enabled and self.buttons_visible)


    def toggle_maximized(self) -> None:
        if self.window().isMaximized():
            self.window().showNormal()
        else:
            self.window().showMaximized()


class DialogTitleBar(QWidget):
    close_dialog_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFixedHeight(TITLE_BAR_HEIGHT)
        self.close_btn = make_title_btn("close_btn", "btn-close")

        layout = title_bar_layout(self)
        layout.addStretch()
        layout.addWidget(self.close_btn)

        self.close_btn.clicked.connect(self.close_dialog_signal)
