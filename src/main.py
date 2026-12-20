import sys, os

import helpers
from preferences import Preferences
from single_instance import SingleInstanceMessenger
from style import STYLESHEET
from title_bars import TitleBar
from pages import TimerPage, AlarmPage
from preferences_dialog import PreferencesDialog
from config import TEMP_LOCK_DIR, INSTANCE_SOCKET_NAME, ICONS

from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QSettings, QStandardPaths, QCoreApplication, Qt, QLockFile, QSize, QByteArray, QEvent
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QStackedWidget, QSystemTrayIcon, QMenu, QDialog



#TODO MAKE THE LOGO AND REPLACE THE TEMP ICON
#TODO MAKE THE TOOLTIP ICON SLIGHTLY CLOSER TO THE LABEL ON PREF PAGE
#TODO ADD THE ACTUAL BACKGROUND SOUNDS BESIDE BROWN NOISE AND FIX BAD LOOPS ON ALARMS
#TODO PLACE COPYRIGHT MENTION AND MAKE AN ABOUT DIALOG FROM AN ICON BTN
#TODO FIND OUT WHY ON MY LAPTOP THE ALARM SOUND IS LOW, BUT NOT BACKGROUND NOISE


RESIZE_MARGIN = 10

#* First launch size, a bit roomier than the minimum. Later launches reopen at the last saved size
DEFAULT_SIZE = QSize(440, 440)
#* Kept outside DEFAULT_PREFERENCES on purpose, so "Reset to Default" doesn't touch it
GEOMETRY_KEY = "window/geometry"

#* Which cursor to show when hovering each edge/corner of the frameless window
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


def make_settings() -> QSettings:
    prefs_dir = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
    os.makedirs(prefs_dir, exist_ok=True)
    return QSettings(os.path.join(prefs_dir, "config.ini"), QSettings.Format.IniFormat)


class Base(QWidget):
    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        QCoreApplication.setApplicationName("Span") #! this name might not be final

        self.settings = settings if settings is not None else make_settings()
        self.prefs = Preferences(self.settings)

        self.tray_icon = QSystemTrayIcon(self)
        self.config_tray()

        self.title_bar = TitleBar()
        self.preferences_dialog = PreferencesDialog(self, self.prefs)
        self.timer_page = TimerPage(self.prefs, self.tray_icon)
        self.alarm_page = AlarmPage()
        self.stack = QStackedWidget(self)

        self.initUI()


    def initUI(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("base")

        #* There's no native title bar, but these two are still used for the taskbar icon
        self.setWindowTitle("Span")
        self.setWindowIcon(QIcon(str(ICONS["logo"]))) #! Placeholder for logo

        #* No hard-coded minimum size: the layout's own minimum is enforced, so the window can
        #* shrink to exactly what the visible content needs and widens when the preset buttons show

        self.stack.addWidget(self.timer_page)
        self.stack.addWidget(self.alarm_page)

        main_layout.addWidget(self.title_bar)
        main_layout.addWidget(self.stack)

        #* open() is window modal but doesn't block like exec(), so the countdown keeps ticking
        self.title_bar.preferences_btn_signal.connect(self.preferences_dialog.open)
        self.preferences_dialog.background_dialog_closed.connect(self.timer_page.play_background_noise_if_wanted)

        #* When the time's up, the signal changes to the separate alarm page
        self.timer_page.alarm_signal.connect(self.show_alarm_page)
        self.alarm_page.stop_btn_signal.connect(self.stop_timer_alarm)
        self.alarm_page.repeat_btn_signal.connect(self.repeat_timer)

        #* Emitted by prefs.set(); apply_preference routes each key to the feature it affects
        self.prefs.changed_signal.connect(self.apply_preference)

        if not self.is_tray_available():
            self.preferences_dialog.disable_tray_switch("No system tray available on this desktop")

        #* Every way of quitting (close button, tray menu, logout) passes through aboutToQuit
        QApplication.instance().aboutToQuit.connect(self.save_window_geometry)
        QApplication.instance().aboutToQuit.connect(self.settings.sync)

        self.update_tray()
        self.update_presets(enabled=self.prefs.get("show_presets"))
        #* After update_presets, so the minimum size already accounts for the preset buttons
        self.restore_window_geometry()

    #> ――――――――――――――― FRAMELESS WINDOW: PAINT AND RESIZE ―――――――――――――――

    def paintEvent(self, event) -> None:
        helpers.paint_rounded_background(self)


    def can_resize(self) -> bool:
        return not self.isMaximized() and not self.isFullScreen()


    def edges_at(self, pos) -> Qt.Edge:
        rect = self.rect()
        edges = Qt.Edge(0)
        if pos.x() < RESIZE_MARGIN:
            edges |= Qt.Edge.LeftEdge
        if pos.x() > rect.width() - RESIZE_MARGIN:
            edges |= Qt.Edge.RightEdge
        if pos.y() < RESIZE_MARGIN:
            edges |= Qt.Edge.TopEdge
        if pos.y() > rect.height() - RESIZE_MARGIN:
            edges |= Qt.Edge.BottomEdge
        return edges


    def mouseMoveEvent(self, event) -> None:
        if self.can_resize():
            self.setCursor(EDGE_CURSORS.get(self.edges_at(event.pos()), Qt.CursorShape.ArrowCursor))
        super().mouseMoveEvent(event)


    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.can_resize():
            edges = self.edges_at(event.pos())
            if edges != Qt.Edge(0):
                self.windowHandle().startSystemResize(edges)
        super().mousePressEvent(event)

    #> ――――――――――――――― WINDOW SIZE BETWEEN LAUNCHES ―――――――――――――――

    def restore_window_geometry(self) -> None:
        geometry = self.settings.value(GEOMETRY_KEY)
        if not (isinstance(geometry, QByteArray) and self.restoreGeometry(geometry)):
            #* Grows past the default if the content needs it (e.g. preset buttons showing)
            self.resize(DEFAULT_SIZE.expandedTo(self.minimumSizeHint()))


    #* Size, position (where the platform allows it, Wayland doesn't) and maximized state
    def save_window_geometry(self) -> None:
        self.settings.setValue(GEOMETRY_KEY, self.saveGeometry())

    #> ――――――――――――――― USER SAVED PREFERENCES ―――――――――――――――

    def apply_preference(self, key: str, value) -> None:
        if key == "close_to_tray":
            self.update_tray()

        elif key == "show_presets":
            self.update_presets(enabled=value)
        elif key.startswith("preset_"):
            #* Every time a preset label or time is saved, its button on the timer page updates instantly
            self.timer_page.refresh_preset_buttons()

        elif key == "warning_bfr_end":
            self.timer_page.update_warning_bfr_end()

        elif key == "alarm_sound":
            self.preferences_dialog.refresh_change_alarm_btn()
            self.timer_page.update_alarm_sound()

        elif key == "background_noise":
            self.preferences_dialog.refresh_background_noise_controls()
            self.timer_page.updated_background_noise_sound()
        elif key == "play_only_when_timer_on":
            self.timer_page.background_noise_constantly_decision(only_with_timer=value)
        #* "user_volume" is handled by each BackgroundPlayer itself


    def update_presets(self, enabled: bool) -> None:
        self.timer_page.set_presets_visible(enabled)
        self.preferences_dialog.set_presets_editable(enabled)


    #* Triggered by the title bar's window().close(). Decides whether to actually quit or hide to tray
    def closeEvent(self, event) -> None:
        if self.tray_icon.isVisible():
            event.ignore()
            self.hide_to_tray()
            return
        self.timer_page.background_noise.player.stop()
        super().closeEvent(event)

    #> ――――――――――――――― SYSTEM TRAY ―――――――――――――――

    def config_tray(self) -> None:
        self.tray_icon.setIcon(QIcon(str(ICONS["temp_icon"]))) #! Placeholder for logo
        self.tray_icon.setToolTip("Span")

        self.tray_menu = QMenu()
        #* "Show" or "Minimize to tray", whichever the window's state calls for
        self.tray_window_action = self.tray_menu.addAction("Show")
        self.tray_window_action.triggered.connect(self.toggle_from_tray)
        self.tray_menu.aboutToShow.connect(self.refresh_tray_window_action)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Quit").triggered.connect(self.quit_app)

        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)


    @staticmethod
    def is_tray_available() -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()


    #* This is the method that turns the close_to_tray preference into behavior
    def update_tray(self) -> None:
        enabled: bool = self.prefs.get(key="close_to_tray") and self.is_tray_available()
        self.tray_icon.setVisible(enabled)
        QApplication.setQuitOnLastWindowClosed(not enabled)


    #* When left clicking the tray icon
    def on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_from_tray()


    def is_on_screen(self) -> bool:
        return self.isVisible() and not self.isMinimized()


    def toggle_from_tray(self) -> None:
        if self.is_on_screen():
            self.hide_to_tray()
        else:
            self.reveal()


    #* The whole app goes to the tray: a dialog left open (Preferences, or one opened from it)
    #* would otherwise stay on screen without its window. Innermost first, so nested ones close cleanly
    def hide_to_tray(self) -> None:
        for dialog in reversed(self.findChildren(QDialog)):
            if dialog.isVisible():
                dialog.close()
        self.hide()


    def refresh_tray_window_action(self) -> None:
        self.tray_window_action.setText("Minimize to tray" if self.is_on_screen() else "Show")


    #* Kept current on every change, not only when the menu opens: some trays (DBus menus on Linux)
    #* build their copy of the menu ahead of time
    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_tray_window_action()


    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self.refresh_tray_window_action()


    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self.refresh_tray_window_action()


    def quit_app(self) -> None:
        self.tray_icon.hide()
        QApplication.quit()


    def reveal(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    #> ――――――――――――――― PAGE SWITCHING ―――――――――――――――

    def back_to_timer_page(self) -> None:
        self.title_bar.set_buttons_visible(True)
        self.stack.setCurrentWidget(self.timer_page)


    def show_alarm_page(self) -> None:
        self.reveal()
        self.timer_page.ring_alarm()
        #* The alarm page has no title bar buttons. Its own two buttons decide what happens next
        self.title_bar.set_buttons_visible(False)
        self.alarm_page.start_current_time_clock()
        self.stack.setCurrentWidget(self.alarm_page)


    def stop_timer_alarm(self) -> None:
        self.timer_page.silence_alarm()
        self.alarm_page.stop_current_time_clock()
        self.back_to_timer_page()


    def repeat_timer(self) -> None:
        self.stop_timer_alarm()
        self.timer_page.repeat()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)

    lock = QLockFile(TEMP_LOCK_DIR)
    if not lock.tryLock(100):
        answered = SingleInstanceMessenger.ask_running_instance_to_show(INSTANCE_SOCKET_NAME)
        sys.exit(0 if answered else 1)

    messenger = SingleInstanceMessenger(INSTANCE_SOCKET_NAME)
    if not messenger.listen():
        print("Could not listen for a second launch, the running window won't be brought forward")

    timer_app = Base()
    messenger.show_requested.connect(timer_app.reveal)

    timer_app.show()
    timer_app.reveal()

    exit_ = app.exec()
    lock.unlock()
    sys.exit(exit_)


if __name__ == "__main__":
    main()
