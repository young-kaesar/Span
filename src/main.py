import sys, os

import helpers
from preferences import Preferences
from translations import install_translation
from single_instance import SingleInstanceMessenger
from title_bars import TitleBar
from pages import TimerPage, AlarmPage
from preferences_dialog import PreferencesDialog
from edge_resizer import EdgeResizer
from window_shadow import WindowShadow, GRAB_ROOM
from config import APP_ID, TEMP_LOCK_DIR, INSTANCE_SOCKET_NAME, ICONS
from style import WINDOW_RADIUS

from PyQt6.QtGui import QIcon, QGuiApplication
from PyQt6.QtCore import QSettings, QStandardPaths, QCoreApplication, Qt, QLockFile, QSize, QByteArray, QEvent, QMargins, QTimer
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QStackedWidget, QSystemTrayIcon, QMenu, QDialog


#* First launch size, a bit roomier than the minimum. Later launches reopen at the last saved size
DEFAULT_SIZE = QSize(440, 440)
#* Kept outside DEFAULT_PREFERENCES: it isn't a preference, but "Reset to Default" still clears it
GEOMETRY_KEY = "window/geometry"
#* How much of the saved size is room for the shadow, on each side. It depends on the desktop, and
#* sizes saved by older versions have none
SHADOW_ROOM_KEY = "window/shadow_room"
#* Just long enough to see the timer start (and the presets fade out) before the window goes
MINIMIZE_DELAY_MS = 300

def make_settings() -> QSettings:
    prefs_dir = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
    os.makedirs(prefs_dir, exist_ok=True)
    return QSettings(os.path.join(prefs_dir, "config.ini"), QSettings.Format.IniFormat)


class Base(QWidget):
    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        QCoreApplication.setApplicationName("Span")

        self.settings = settings if settings is not None else make_settings()
        self.prefs = Preferences(self.settings)

        self.tray_icon = QSystemTrayIcon(self)
        self.config_tray()

        self.title_bar = TitleBar()
        self.preferences_dialog = PreferencesDialog(self, self.prefs)
        self.timer_page = TimerPage(self.prefs, self.tray_icon)
        self.alarm_page = AlarmPage()
        self.stack = QStackedWidget(self)
        self.shadow = WindowShadow(self, grab_room=GRAB_ROOM)
        self.edge_resizer = EdgeResizer(self, self.shadow)
        #* Open but not showing: minimized, or on Wayland also fully covered. See eventFilter
        self.out_of_sight = False
        self.minimize_delay = QTimer(self)
        self.minimize_delay.setSingleShot(True)
        self.minimize_delay.setInterval(MINIMIZE_DELAY_MS)

        self.initUI()


    def initUI(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(self.shadow.margins())
        main_layout.setSpacing(0)

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        #* There's no native title bar, but these two are still used for the taskbar icon.
        #* On Wayland the icon comes from the launcher instead, see APP_ID
        self.setWindowTitle("Span")
        self.setWindowIcon(QIcon(str(ICONS["logo"])))

        #* No hard-coded minimum size: the layout's own minimum is enforced, so the window can
        #* shrink to exactly what the visible content needs and widens when the preset buttons show

        self.stack.addWidget(self.timer_page)
        self.stack.addWidget(self.alarm_page)

        main_layout.addWidget(self.title_bar)
        main_layout.addWidget(self.stack)

        #* open() is window modal but doesn't block like exec(), so the countdown keeps ticking
        self.title_bar.preferences_btn_signal.connect(self.preferences_dialog.open)
        self.preferences_dialog.background_dialog_closed.connect(self.timer_page.refresh_background_noise)
        #* Or the preview would play on top of it. It comes back once the dialog closes
        self.preferences_dialog.background_sound_dialog.preview_started.connect(self.timer_page.background_noise.stop)
        self.preferences_dialog.alarm_dialog_toggled.connect(self.timer_page.on_alarm_dialog_toggled)

        #* When the time's up, the signal changes to the separate alarm page
        self.timer_page.alarm_signal.connect(self.show_alarm_page)
        self.timer_page.timer_started_signal.connect(self.minimize_delay.start)
        self.minimize_delay.timeout.connect(self.minimize_if_wanted)
        self.alarm_page.stop_btn_signal.connect(self.stop_timer_alarm)
        self.alarm_page.repeat_btn_signal.connect(self.repeat_timer)

        #* Emitted by prefs.set(); apply_preference routes each key to the feature it affects
        self.prefs.changed_signal.connect(self.apply_preference)
        self.prefs.reset_signal.connect(self.reset_window)

        if not self.is_tray_available():
            self.preferences_dialog.disable_tray_switch(self.tr("No system tray available on this desktop"))

        #* Every way of quitting (close button, tray menu, logout) passes through aboutToQuit
        #* Straight on the player: there's no time left for a fade
        QApplication.instance().aboutToQuit.connect(self.timer_page.background_noise.player.close_output)
        QApplication.instance().aboutToQuit.connect(self.save_window_geometry)
        QApplication.instance().aboutToQuit.connect(self.settings.sync)

        self.update_tray()
        self.title_bar.set_maximize_enabled(self.prefs.get("show_maximize_btn"))
        self.update_presets(enabled=self.prefs.get("show_presets"))
        #* After update_presets, so the minimum size already accounts for the preset buttons
        self.restore_window_geometry()

    #> ――――――――――――――― FRAMELESS WINDOW ―――――――――――――――

    def paintEvent(self, event) -> None:
        self.shadow.paint(event.rect())
        #* Square corners while maximized, or the desktop would show through them
        helpers.paint_rounded_background(self, self.shadow.body(), radius=0 if self.isMaximized() else WINDOW_RADIUS)


    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.shadow.follow(event)

    #> ――――――――――――――― WINDOW SIZE BETWEEN LAUNCHES ―――――――――――――――

    def restore_window_geometry(self) -> None:
        geometry = self.settings.value(GEOMETRY_KEY)
        if not (isinstance(geometry, QByteArray) and self.restoreGeometry(geometry)):
            self.resize_to_default()
        elif not self.isMaximized():
            missing = self.shadow.room - self.settings.value(SHADOW_ROOM_KEY, 0, type=int)
            self.resize(self.size().grownBy(QMargins(missing, missing, missing, missing)))


    #* Grows past the default if the content needs it (e.g. preset buttons showing)
    def resize_to_default(self) -> None:
        self.resize(DEFAULT_SIZE.grownBy(self.shadow.margins()).expandedTo(self.minimumSizeHint()))


    #* "Reset to Default" also resets the window itself: Preferences closes, and the window goes
    #* back to the default size, centered, right away and on the next launch too
    def reset_window(self) -> None:
        self.settings.remove(GEOMETRY_KEY)
        self.close_dialogs()
        if self.isMaximized() or self.isFullScreen():
            self.showNormal()
        #* The reset turned presets off. Without waiting for their fade, so the minimum below
        #* no longer counts their width
        self.timer_page.finish_presets_fade()
        self.layout().activate()
        self.resize_to_default()
        self.center_on_screen()


    def center_on_screen(self) -> None:
        if QGuiApplication.platformName().startswith("wayland"):
            #* Wayland doesn't let a window place itself. Showing it again lets the compositor place
            #* it as it does at launch, which KWin does centered
            self.hide()
            self.show()
            return
        frame = self.frameGeometry()
        frame.moveCenter(self.screen().availableGeometry().center())
        self.move(frame.topLeft())


    #* Size, position (where the platform allows it, Wayland doesn't) and maximized state
    def save_window_geometry(self) -> None:
        self.settings.setValue(GEOMETRY_KEY, self.saveGeometry())
        self.settings.setValue(SHADOW_ROOM_KEY, self.shadow.room)

    #> ――――――――――――――― USER SAVED PREFERENCES ―――――――――――――――

    def apply_preference(self, key: str, value) -> None:
        if key == "close_to_tray":
            self.update_tray()

        elif key == "show_maximize_btn":
            self.title_bar.set_maximize_enabled(value)
            #* Without the button there would be no obvious way back
            if not value and self.isMaximized():
                self.showNormal()

        elif key == "show_presets":
            self.update_presets(enabled=value)
        elif key.startswith("preset_"):
            #* Every time a preset label or time is saved, its button on the timer page updates instantly
            self.timer_page.refresh_preset_buttons()

        elif key in ("warning_bfr_end", "custom_warning_min"):
            self.preferences_dialog.refresh_custom_warning_controls()
            self.timer_page.update_warning_bfr_end()

        elif key == "alarm_sound":
            self.preferences_dialog.refresh_change_alarm_btn()
            self.timer_page.update_alarm_sound()

        elif key == "background_noise":
            self.preferences_dialog.refresh_background_noise_controls()
            self.timer_page.update_background_noise_sound()
        elif key == "play_only_when_timer_on":
            self.timer_page.refresh_background_noise()
        #* "alarm_volume" and "user_volume" (the background's) are handled by the players themselves


    def update_presets(self, enabled: bool) -> None:
        self.timer_page.set_presets_visible(enabled)
        self.preferences_dialog.set_presets_editable(enabled)


    #* Triggered by the title bar's window().close(). Decides whether to actually quit or hide to tray
    def closeEvent(self, event) -> None:
        if self.tray_icon.isVisible():
            event.ignore()
            self.hide_to_tray()
            return
        super().closeEvent(event)

    #> ――――――――――――――― SYSTEM TRAY ―――――――――――――――

    def config_tray(self) -> None:
        self.tray_icon.setIcon(QIcon(str(ICONS["logo_tray"])))
        self.tray_icon.setToolTip("Span")

        self.tray_menu = QMenu()
        #* "Show Span" or "Minimize to tray", whichever the window's state calls for
        self.tray_window_action = self.tray_menu.addAction(self.tr("Show Span"))
        self.tray_window_action.triggered.connect(self.toggle_from_tray)
        self.tray_menu.aboutToShow.connect(self.refresh_tray_window_action)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction(self.tr("Quit")).triggered.connect(self.quit_app)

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
        return self.isVisible() and not self.isMinimized() and not self.out_of_sight


    def toggle_from_tray(self) -> None:
        if self.is_on_screen():
            self.hide_to_tray()
        else:
            self.reveal()


    #* The whole app goes to the tray: a dialog left open would otherwise stay on screen without its window
    def hide_to_tray(self) -> None:
        self.close_dialogs()
        self.hide()


    #* Preferences, or one opened from it. Innermost first, so nested ones close cleanly
    def close_dialogs(self) -> None:
        for dialog in reversed(self.findChildren(QDialog)):
            if dialog.isVisible():
                dialog.close()


    def refresh_tray_window_action(self) -> None:
        self.tray_window_action.setText(self.tr("Minimize to tray") if self.is_on_screen() else self.tr("Show Span"))


    #* Kept current on every change, not only when the menu opens: some trays (DBus menus on Linux)
    #* build their copy of the menu ahead of time
    def showEvent(self, event) -> None:
        super().showEvent(event)
        #* Here because the native window only exists once shown
        self.edge_resizer.watch()
        self.shadow.follow(event)
        self.windowHandle().installEventFilter(self)
        self.out_of_sight = False
        self.refresh_tray_window_action()


    #* On Wayland isMinimized() stays False even while minimized. The native window losing its
    #* exposure is the only sign of it
    def eventFilter(self, obj, event) -> bool:
        if event.type() == QEvent.Type.Expose:
            self.out_of_sight = not obj.isExposed()
            self.refresh_tray_window_action()
        return False


    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self.refresh_tray_window_action()


    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        self.shadow.follow(event)
        if event.type() == QEvent.Type.WindowStateChange:
            self.refresh_tray_window_action()
            #* Dragged out of maximized, the window is painted at its new size before it hears about the
            #* change, so the corners have to be painted again (see paintEvent)
            self.update()


    def quit_app(self) -> None:
        self.tray_icon.hide()
        QApplication.quit()


    #* Same as the title bar's minimize button, so it doesn't depend on the tray. During the delay the
    #* timer may have been paused or cancelled, or the window closed to the tray: then it's left alone
    def minimize_if_wanted(self) -> None:
        wanted = self.prefs.get(key="minimize_on_start") and self.timer_page.timer.isActive()
        if wanted and self.is_on_screen():
            self.showMinimized()


    def reveal(self) -> None:
        if self.out_of_sight and QGuiApplication.platformName().startswith("wayland"):
            #* Wayland lets a window minimize itself but not undo it, so it's closed and opened again.
            #* Its dialogs would be left behind on their own
            self.close_dialogs()
            self.hide()
        #* Not showNormal(), which would also undo a maximized window
        self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()

    #> ――――――――――――――― PAGE SWITCHING ―――――――――――――――

    def back_to_timer_page(self) -> None:
        self.title_bar.set_buttons_visible(True)
        self.stack.setCurrentWidget(self.timer_page)


    def show_alarm_page(self) -> None:
        #* An open dialog would block the alarm page's buttons
        self.close_dialogs()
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
    #* Span only plays audio. Otherwise Qt starts up the graphics card's video decoders with the first sound,
    #* which takes longer than everything else at launch. A comma means none of them
    for kind in ("DECODING", "ENCODING"):
        os.environ.setdefault(f"QT_FFMPEG_{kind}_HW_DEVICE_TYPES", ",")

    #* Before the app exists: Qt registers this id with the desktop as soon as it starts
    QGuiApplication.setDesktopFileName(APP_ID)
    app = QApplication(sys.argv)
    helpers.apply_app_look(app)
    install_translation(app)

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
    messenger.server.close()
    lock.unlock()
    #* Not sys.exit: everything is saved by now (see aboutToQuit), and PyQt taking the windows apart one
    #* by one often crashed when quitting with Preferences open
    os._exit(exit_)


if __name__ == "__main__":
    main()
