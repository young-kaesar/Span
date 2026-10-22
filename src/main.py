import sys, os

from datetime import datetime

from . import helpers
from .preferences import Preferences
from .notifier import send_notification
from .alarm_audio import AlarmPlayer
from .background_audio import BackgroundPlayer
from .single_instance import SingleInstanceMessenger
from .style import STYLESHEET
from .config import (
    PRESET_TIME_TYPING_REGEX, TEMP_LOCK_DIR, WARNING_OPTIONS, INSTANCE_SOCKET_NAME,
    ALARM_SOUNDS, NO_SOUND, BACKGROUND_SOUNDS, DEFAULT_PREFERENCES, ICONS
    )

from PyQt6_SwitchControl import SwitchControl
from PyQt6.QtMultimedia import QMediaPlayer
from PyQt6.QtGui import QIcon, QRegularExpressionValidator, QPixmap, QPalette, QColor, QCursor, QPainter
from PyQt6.QtCore import (
    QRegularExpression, QTime, QTimer, pyqtSignal, QSettings, QStandardPaths,
    QCoreApplication, Qt, QLockFile, QEasingCurve, QSize
    )
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLineEdit, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QComboBox, QStackedWidget, QSystemTrayIcon,
    QMenu, QRadioButton, QButtonGroup, QDialog, QSlider, QGraphicsOpacityEffect, QGridLayout
    )


#TODO FIX 1 FAILED TEST
#TODO TIMER PAGE PRESET SHOULD BE INVISIBLE DURING AN CONSTRUCTED TIME (NOT NECESSARILY ACTIVE)
#TODO FIX GAP AT THE TOP OF THE ALARM AND BACKGROUND DIALOG
#TODO WHEN MINIMIZING TO TRAY, IT RESETS THE MINIMUM SIZE INSTEAD OF GETTING THE RESIZED ONE
#TODO MAKE THE LOGO AND REPLACE THE TEMP ICON
#TODO MAKE THE TOOLTIP ICON SLIGHTLY CLOSER TO THE LABEL ON PREF PAGE
#TODO ORGANIZE THE CODE A BIT AND ADD SOME TESTS
#TODO DECIDE ON THE NAME
#TODO ADD THE ACTUAL BACKGROUND SOUNDS BESIDE BROWN NOISE AND FIX BAD LOOPS ON ALARMS
#TODO PLACE COPYRIGHT MENTION AND MAKE AN ABOUT DIALOG FROM AN ICON BTN
#TODO FIND OUT WHY ON MY LAPTOP THE ALARM SOUND IS LOW, BUT NOT BACKGROUND NOISE
#* HONESTLY IT DOESN'T NEED TO BE RESIZED


class Base(QWidget):
    def __init__(self, settings: QSettings | None = None):
        super().__init__()
        QCoreApplication.setApplicationName("Span") #! this name might not be final

        self.settings = settings if settings is not None else self.mk_settings_dir() 
        self.prefs = Preferences(self.settings)

        self.tray_icon = QSystemTrayIcon(self)
        self.config_tray()

        self.title_bar = TitleBar()
        
        self.preferences_page = PreferencesPage(self.prefs)

        self.alarm_sound_dialog = ChooseAlarmSoundDialog(self.preferences_page, self.prefs)
        self.preferences_page.change_alarm_btn.clicked.connect(self.alarm_sound_dialog.exec)

        self.background_sound_dialog = ChooseBackgroundSoundDialog(self.preferences_page, self.prefs)
        self.preferences_page.background_noise_btn.clicked.connect(self.background_sound_dialog.exec)

        self.reset_preferences_dialog = ResetToDefaultConfirmationDialog(self.preferences_page, self.prefs)
        self.preferences_page.reset_prefs_btn.clicked.connect(self.reset_preferences_dialog.exec)

        self.preferences_page.reset_vol_slider_signal.connect(self.reset_slider_visual)
        
        self.timer_page = TimerPage(self.prefs, self.tray_icon)
        self.alarm_page = AlarmPage()
        self.stack = QStackedWidget(self)

        self.background_sound_dialog.finished.connect(lambda _result: self.timer_page.play_background_noise_if_wanted())
        
        self.initUI()        


    def initUI(self):
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        
        self.setObjectName("base")

        #* Despite not having a default a normal title bar
        #* these two are used for the taskbar icon
        self.setWindowTitle("Span")
        self.setWindowIcon(QIcon(str(ICONS["temp_icon"]))) #! Placeholder for logo

        self.setMinimumSize(525, 505)

        main_layout.addWidget(self.title_bar)

        self.preferences_page.add_preset_buttons_to_timer_page(
            container=self.timer_page.preset_buttons_container
        )

        self.preferences_page.pref_btn_signal.connect(self.set_time_from_btn_to_main_timer)

        self.stack.addWidget(self.timer_page)

        self.stack.addWidget(self.preferences_page)
        self.stack.addWidget(self.alarm_page)

        main_layout.addWidget(self.stack)

        self.title_bar.preferences_btn_signal.connect(self.show_preferences_page)
        self.preferences_page.go_back_signal.connect(self.back_to_timer_page)

        #* When the time's up, the signal changes to the separate alarm page
        self.timer_page.alarm_signal.connect(self.show_alarm_page)

        self.alarm_page.stop_btn_signal.connect(self.stop_timer_alarm)
        self.alarm_page.repeat_btn_signal.connect(self.repeat_timer)

        #* This signal is emitted when using prefs' .set() method, and apply_preference
        #* always calls another function to actually apply a preference in a feature
        self.prefs.changed_signal.connect(self.apply_preference)

        #* For when a desktop doesn't have a tray
        if not self.is_tray_available():
            self.preferences_page.close_to_tray_switch.setEnabled(False)
            self.preferences_page.close_to_tray_switch.setToolTip("No system tray available on this desktop")

        QApplication.instance().aboutToQuit.connect(self.settings.sync)

        self.update_tray()
        self.update_presets_times(switch_toggle=self.prefs.get("show_presets"))


    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#13131c"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 20, 20)


    def mouseMoveEvent(self, event):
        if not self.isMaximized() and not self.isFullScreen():
            pos = event.pos()
            margin = 10
            rect = self.rect()
            
            left = pos.x() < margin
            right = pos.x() > rect.width() - margin
            top = pos.y() < margin
            bottom = pos.y() > rect.height() - margin
            
            if top and left:
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            elif bottom and right:
                self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            elif top and right:
                self.setCursor(Qt.CursorShape.SizeBDiagCursor)
            elif bottom and left:
                self.setCursor(Qt.CursorShape.SizeBDiagCursor)
            elif left or right:
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            elif top or bottom:
                self.setCursor(Qt.CursorShape.SizeVerCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)


    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self.isMaximized() and not self.isFullScreen():
            pos = event.pos()
            margin = 10
            rect = self.rect()
            
            left = pos.x() < margin
            right = pos.x() > rect.width() - margin
            top = pos.y() < margin
            bottom = pos.y() > rect.height() - margin
            
            edges = Qt.Edge(0)
            if left: edges |= Qt.Edge.LeftEdge
            if right: edges |= Qt.Edge.RightEdge
            if top: edges |= Qt.Edge.TopEdge
            if bottom: edges |= Qt.Edge.BottomEdge
            
            if edges != 0:
                self.windowHandle().startSystemResize(edges)
        super().mousePressEvent(event)


    #> ――――――――――――――― USER SAVED PREFERENCES ―――――――――――――――
        
    def mk_settings_dir(self) -> QSettings:
        prefs_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation
        )
        os.makedirs(prefs_dir, exist_ok=True)
        config_path = os.path.join(prefs_dir, "config.ini")
        return QSettings(config_path, QSettings.Format.IniFormat)


    def apply_preference(self, key: str, value) -> None:
        if key == "close_to_tray":
            self.update_tray()

        elif key == "show_presets":
            self.update_presets_times(switch_toggle=value)
        elif key.startswith("preset_"):
            #* Every time a label or time is saved, the respective button that is displayed
            #* on the timer page is updated instantaneously with the new value
            self.preferences_page.refresh_preset_buttons()

        elif key == "warning_bfr_end":
            self.timer_page.update_warning_bfr_end()

        elif key == "alarm_sound":
            self.preferences_page.refresh_change_alarm_btn()
            self.timer_page.update_alarm_sound()

        elif key == "background_noise":
            self.preferences_page.refresh_background_noise_btn()
            self.timer_page.updated_background_noise_sound()
        elif key == "play_only_when_timer_on":
            self.timer_page.background_noise_constantly_decision(only_with_timer=value)
        elif key == "user_volume":
            self.change_background_noise_vol()



    #* This event comes from by the custom title bar's window().close() event
    #* in here, it gets decided if it will actually close the app or minimize to tray
    def closeEvent(self, event) -> None:
        if self.tray_icon.isVisible():
            event.ignore()
            self.hide()
            return
        self.timer_page.background_noise.player.stop()
        super().closeEvent(event)


    def change_background_noise_vol(self):
        self.background_sound_dialog.background_player.apply_user_volume()
        self.timer_page.background_noise.apply_user_volume()


    def reset_slider_visual(self):
        self.background_sound_dialog.volume_slider.setValue(self.prefs.get(key="user_volume"))


    #> ――――――――――――――― SYSTEM TRAY ―――――――――――――――
    
    def config_tray(self):
        self.tray_icon.setIcon(QIcon(str(ICONS["temp_icon"]))) #! Placeholder for logo
        self.tray_icon.setToolTip("Span")

        self.tray_menu = QMenu()
        self.tray_menu.addAction("Show").triggered.connect(self.reveal)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Quit").triggered.connect(self.quit_app)

        self.tray_icon.setContextMenu(self.tray_menu)

        self.tray_icon.activated.connect(self.on_tray_activated)
        

    @staticmethod
    def is_tray_available() -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()


    #* This is the method that turns preference into behavior
    def update_tray(self) -> None:
        #* If it is True and True, then it will be enabled
        enabled: bool = self.prefs.get(key="close_to_tray") and self.is_tray_available()
        self.tray_icon.setVisible(enabled)
        QApplication.setQuitOnLastWindowClosed(not enabled)


    #* When left clicking the tray icon
    def on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible() and not self.isMinimized():
                self.hide()
            else:
                self.reveal()


    def quit_app(self) -> None:
        self.tray_icon.hide()
        QApplication.quit()


    def reveal(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    #> ――――――――――――――― PREFERENCE PAGE BACK AND FORWARD ―――――――――――――――

    def show_preferences_page(self) -> None:
        self.title_bar.hide()
        self.stack.setCurrentWidget(self.preferences_page)


    #* This is signaled from the preferences back button
    def back_to_timer_page(self) -> None:
        self.title_bar.show()
        self.stack.setCurrentWidget(self.timer_page)


    #> ――――――――――――――― PRESET TIMES STUFF ―――――――――――――――
  
    def update_presets_times(self, switch_toggle) -> None:
        for button in self.preferences_page.preset_buttons.values():
            button.setVisible(switch_toggle)

        for n in (1, 2, 3):
            for field in (self.preferences_page.preset_time_fields[n], self.preferences_page.preset_time_labels[n]):
                field.setReadOnly(not switch_toggle)
                #* [readOnly="true"/"false"] QSS rules only re-evaluate after a re-polish;
                #* this loop is what makes the gray <-> white swap dynamic
                helpers.refresh_style(field)


    def set_time_from_btn_to_main_timer(self, time: str) -> None:
        #* Prevents a button from setting the time in an existing countdown
        if self.timer_page.time.isValid():
            return

        parsed = QTime.fromString(time, "HH:mm:ss")
        if not parsed.isValid():
            return

        values = (parsed.hour(), parsed.minute(), parsed.second())
        for field, value in zip(self.timer_page.digits_fields, values):
            field.setText(f"{value:02d}")

        self.timer_page.start_timer()

    #> ――――――――――――――― ALARM PAGE SIGNAL CONNECTIONS ―――――――――――――――

    def show_alarm_page(self) -> None:
        self.reveal()

        self.timer_page.alarm_sound.play_infinite_loop()

        #* Alarm page shouldn't have a title bar. Its two buttons is what decides things
        self.title_bar.hide()

        #* This clock that is initialized is the one to display the current time
        self.alarm_page.start_current_time_clock()
        self.stack.setCurrentWidget(self.alarm_page)
        


    def stop_timer_alarm(self) -> None:
        self.timer_page.alarm_sound.stop_playing()
        self.timer_page.background_noise_constantly_decision(only_with_timer=self.prefs.get("play_only_when_timer_on"))
        self.alarm_page.stop_current_time_clock()
        self.title_bar.show()
        self.stack.setCurrentWidget(self.timer_page)

        
    def repeat_timer(self) -> None:
        self.timer_page.alarm_sound.stop_playing()
        self.timer_page.background_noise_constantly_decision(only_with_timer=self.prefs.get("play_only_when_timer_on"))
        self.alarm_page.stop_current_time_clock()
        self.title_bar.show()
        self.stack.setCurrentWidget(self.timer_page)
        self.timer_page.repeat()

#> ―――――――――――――――――――――――――――――― TITLE BAR ――――――――――――――――――――――――――――――

class TitleBar(QWidget):
    preferences_btn_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFixedHeight(40) # ~~~STYLE~~~

        self.preferences_btn = QPushButton(self)
        self.minimize_btn = QPushButton(self)
        self.close_btn = QPushButton(self)

        self.preferences_btn.setIcon(QIcon(str(ICONS["dots_btn"])))
        self.preferences_btn.setIconSize(QSize(18, 18))
        self.preferences_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.minimize_btn.setIcon(QIcon(str(ICONS["minimize_btn"])))
        self.close_btn.setIcon(QIcon(str(ICONS["close_btn"])))

        self.preferences_btn.setObjectName("btn-title") # ~~~STYLE~~~
        self.minimize_btn.setObjectName("btn-title") # ~~~STYLE~~~
        self.close_btn.setObjectName("btn-close") # ~~~STYLE~~~

        title_bar_layout = QHBoxLayout(self)
        title_bar_layout.setContentsMargins(6, 2, 6, 2) # ~~~STYLE~~~
        title_bar_layout.setSpacing(4) # ~~~STYLE~~~
        title_bar_layout.addWidget(self.preferences_btn)
        title_bar_layout.addStretch()
        title_bar_layout.addWidget(self.minimize_btn)
        title_bar_layout.addWidget(self.close_btn)

        self.preferences_btn.clicked.connect(self.preferences_btn_signal)
        self.minimize_btn.clicked.connect(lambda: self.window().showMinimized())
        #* Base's closeEvent overriding func decides how this acts in relation to tray
        self.close_btn.clicked.connect(lambda: self.window().close()) 


    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()
        super().mousePressEvent(event)        

#> ―――――――――――――――――――――――――――――― PREFERENCES PAGE ――――――――――――――――――――――――――――――

class PresetTimeValidator(QRegularExpressionValidator):
    def __init__(self, fallback):
        super().__init__(QRegularExpression(PRESET_TIME_TYPING_REGEX))
        self.fallback = fallback


    def fixup(self, text: str) -> str:
        return helpers.normalize_time(text) or self.fallback()


class PreferencesPage(QWidget):
    go_back_signal = pyqtSignal()
    pref_btn_signal = pyqtSignal(str)
    reset_vol_slider_signal = pyqtSignal()

    def __init__(self, prefs: Preferences):
        super().__init__()
        self.prefs = prefs
        self.preferences_title_bar = PreferencesPageTitleBar()

        self.switches: dict[str, SwitchControl] = {}
        self.combos: dict[str, QComboBox] = {}

        self.tooltip_icon = QLabel(self)
        self.tooltip_icon2 = QLabel(self)

        self.close_to_tray_switch = self.make_switch(key="close_to_tray")
        
        self.show_presets_switch = self.make_switch(key="show_presets")
        self.preset_time_fields: dict = {n: self.make_preset_time_field(n) for n in (1, 2, 3)}
        self.preset_time_labels: dict = {n: self.make_preset_label_field(n) for n in (1, 2, 3)}
        self.preset_buttons: dict = {n: self.make_preset_button(n) for n in (1, 2, 3)}
        self.refresh_preset_buttons()

        self.warning_bfr_end = self.make_combo_box(key="warning_bfr_end", options=WARNING_OPTIONS)

        self.change_alarm_btn = QPushButton(self)
        self.change_alarm_btn.setObjectName("btn-action")
        self.change_alarm_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.refresh_change_alarm_btn()

        self.background_noise_btn = QPushButton(self)
        self.background_noise_btn.setObjectName("btn-action")
        self.background_noise_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.refresh_background_noise_btn()

        self.play_only_when_timer_on = self.make_switch(key="play_only_when_timer_on")

        self.reset_prefs_btn = QPushButton(self)
        self.reset_prefs_btn.setObjectName("btn-action")
        self.reset_prefs_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.preferences_title_bar.back_signal.connect(self.go_back_signal)
        self.prefs.reset_signal.connect(self.refresh_controls)

        self.initUI()


    def initUI(self):
        preferences_page_layout = QVBoxLayout()
        self.setLayout(preferences_page_layout)
        preferences_page_layout.setContentsMargins(0, 0, 0, 0)
        preferences_page_layout.setSpacing(0)
        preferences_page_layout.addWidget(self.preferences_title_bar)

        icon_pixmap = QPixmap(str(ICONS["info"]))
        scaled_tooltip= icon_pixmap.scaledToWidth(20, Qt.TransformationMode.SmoothTransformation)
        self.tooltip_icon.setPixmap(scaled_tooltip)
        self.tooltip_icon.setToolTip("test 123")
        self.tooltip_icon.setObjectName("tooltip-icon")

        icon_pixmap2 = QPixmap(str(ICONS["info"]))
        scaled_tooltip2= icon_pixmap2.scaledToWidth(20, Qt.TransformationMode.SmoothTransformation)
        self.tooltip_icon2.setPixmap(scaled_tooltip2)
        self.tooltip_icon2.setToolTip("test 456")
        self.tooltip_icon2.setObjectName("tooltip-icon")
        
        body_layout = QVBoxLayout()
        body_layout.setContentsMargins(24, 16, 24, 24) #~~~STYLE~~~
        body_layout.setSpacing(16) #~~~STYLE~~~
        body_layout.addLayout(self.row("When clicking the close button, minimize to tray", None, self.close_to_tray_switch))
        body_layout.addLayout(self.row("Add preset times to timer page", None, self.show_presets_switch))

        body_layout.addLayout(self.preset_row()) #~~~STYLE~~~

        body_layout.addLayout(self.row("Warning before end", self.tooltip_icon, self.warning_bfr_end))
        body_layout.addLayout(self.row("Alarm sound", None, self.change_alarm_btn))
        body_layout.addLayout(self.row("Background Noise", None, self.background_noise_btn))
        body_layout.addLayout(self.row("Only play background noise as the timer is active", self.tooltip_icon2, self.play_only_when_timer_on))

        body_layout.addStretch()

        self.reset_prefs_btn.setText("Reset to Default")
        reset_row = QHBoxLayout() #~~~STYLE~~~
        reset_row.addStretch() #~~~STYLE~~~
        reset_row.addWidget(self.reset_prefs_btn) #~~~STYLE~~~
        reset_row.addStretch() #~~~STYLE~~~
        body_layout.addLayout(reset_row) #~~~STYLE~~~

        preferences_page_layout.addLayout(body_layout)



    @staticmethod
    def row(text: str | None, icon: QLabel | None, *widgets: QWidget) -> QHBoxLayout:
        layout = QHBoxLayout()
        if text:
            label = QLabel(text)
            label.setObjectName("pref-label")
            layout.addWidget(label)
            if icon:
                layout.addWidget(icon)
        layout.addStretch()
        for widget in widgets:
            layout.addWidget(widget)
        return layout

    #~~~STYLE~~~
    def preset_row(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(10)
        for n in (1, 2, 3):
            column = QVBoxLayout()
            column.setSpacing(6)
            column.addWidget(self.preset_time_fields[n])
            column.addWidget(self.preset_time_labels[n])
            layout.addLayout(column)
        layout.addStretch()
        return layout


    def make_switch(self, key: str) -> SwitchControl:
        #* .get() goes to the DEFAULT_PREFERENCES dict to fetch the boolean
        switch = SwitchControl(
            checked=self.prefs.get(key=key),
            bg_color="#2A2A40", #~~~STYLE~~~
            circle_color="#f0f6ff", #~~~STYLE~~~
            active_color="#4a89d9", #~~~STYLE~~~
            animation_curve=QEasingCurve.Type.InOutCubic,
            animation_duration=300, #~~~STYLE~~~
        )
        switch.toggled.connect(lambda checked, k=key: self.prefs.set(key=k, value=checked))
        self.switches[key] = switch
        return switch


    def make_combo_box(self, key: str, options: dict) -> QComboBox:
        combo = QComboBox()
        combo.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        combo.setFixedWidth(65)

        #* e.g. label=5 min and value=5 
        for label, value in options.items():
            combo.addItem(label, value)

        #* The index of a combo item will never be under 0
        combo.setCurrentIndex(max(combo.findData(self.prefs.get(key=key)), 0))
        combo.activated.connect(lambda index, k=key, c=combo: self.prefs.set(key=key, value=c.itemData(index)))
        self.combos[key] = combo
        return combo

    #> ――――――――――――――― PRESET TIMES ―――――――――――――――

    def make_preset_time_field(self, n: int) -> QLineEdit:
        key = f"preset_time_0{n}"
        field = QLineEdit(self.prefs.get(key=key))
        field.setObjectName("pref-field") #~~~STYLE~~~
        field.setFixedWidth(150) #~~~STYLE~~~
        field.setAlignment(Qt.AlignmentFlag.AlignCenter) #~~~STYLE~~~
        field.setPlaceholderText("00:00:00")
        field.setValidator(PresetTimeValidator(fallback=lambda: self.prefs.get(key=key)))
        field.editingFinished.connect(lambda n=n: self.save_preset_time(n))
        return field


    #* Whenever one of the preset time fields is edited, this is called to save the settings
    def save_preset_time(self, n: int) -> None:
        key = f"preset_time_0{n}"
        field = self.preset_time_fields[n]
        #* This helps lazy editing like "3: 30" to become "03:30:00"
        time = helpers.normalize_time(text=field.text()) or self.prefs.get(key=key)
        field.setText(time)
        self.prefs.set(key=f"preset_time_0{n}", value=time)


    def make_preset_label_field(self, n: int) -> QLineEdit:
        #* The constructor argument sets the default text to the field
        field = QLineEdit(self.prefs.get(key=f"preset_label_0{n}"))
        field.setObjectName("pref-field") #~~~STYLE~~~
        field.setFixedWidth(150) #~~~STYLE~~~
        field.setAlignment(Qt.AlignmentFlag.AlignCenter) #~~~STYLE~~~
        field.editingFinished.connect(lambda n=n: self.save_preset_label(n))
        return field


    def save_preset_label(self, n: int) -> None:
        field = self.preset_time_labels[n]
        label = field.text().strip()
        #* Despite this function being the one connected to after finishing editing a field
        #* it resets the text to the field again, so it strips any whitespace
        field.setText(label)
        field.setCursorPosition(0)
        self.prefs.set(key=f"preset_label_0{n}", value=label)


    def make_preset_button(self, n: int) -> QPushButton:
        button = QPushButton()
        button.setObjectName("btn-preset") #~~~STYLE~~~
        button.setFixedSize(150, 58) #~~~STYLE~~~
        key = f"preset_time_0{n}"
        button.clicked.connect(
            lambda _checked: self.pref_btn_signal.emit(self.prefs.get(key=key))
        )
        return button


    def refresh_preset_buttons(self) -> None:
        for n, button in self.preset_buttons.items():
            time = self.prefs.get(key=f"preset_time_0{n}")
            label = self.prefs.get(key=f"preset_label_0{n}")
            if len(label) > 20:
                label = f"{label[0:20]}..."
            button.setText(f"{time}\n{label}")


    def add_preset_buttons_to_timer_page(self, container: QWidget) -> None:
        #* This layout needs to be in a QWidget acting as a container
        #* so it can be set to visible/not visible
        preset_buttons_layout = QHBoxLayout(container)
        preset_buttons_layout.setContentsMargins(0, 8, 0, 16) #~~~STYLE~~~
        preset_buttons_layout.setSpacing(12) #~~~STYLE~~~
        preset_buttons_layout.addStretch() #~~~STYLE~~~
        helpers.add_widget_to_layout(
            layout=preset_buttons_layout,
            widgets=[self.preset_buttons[1], self.preset_buttons[2], self.preset_buttons[3]]
        )
        preset_buttons_layout.addStretch() #~~~STYLE~~~


    def refresh_controls(self) -> None:
        for key, switch in self.switches.items():
            wanted: bool = self.prefs.get(key=key)
            if switch.isChecked() != wanted:
                switch.start_animation(wanted)

        for key, combo in self.combos.items():
            combo.setCurrentIndex(max(combo.findData(self.prefs.get(key=key)), 0))

        for n in (1, 2, 3):
            self.preset_time_fields[n].setText(self.prefs.get(key=f"preset_time_0{n}"))
            self.preset_time_labels[n].setText(self.prefs.get(key=f"preset_label_0{n}"))
            self.preset_time_labels[n].setCursorPosition(0)
        self.refresh_preset_buttons()
        self.refresh_change_alarm_btn()
        self.refresh_background_noise_btn()
        self.reset_vol_slider_signal.emit()
        


    def refresh_change_alarm_btn(self):
        sound_key = self.prefs.get(key="alarm_sound")
        self.change_alarm_btn.setText(helpers.sound_label(sound_key, ALARM_SOUNDS, NO_SOUND))


    def refresh_background_noise_btn(self):
        sound_key = self.prefs.get(key="background_noise")
        self.background_noise_btn.setText(helpers.sound_label(sound_key, BACKGROUND_SOUNDS, NO_SOUND))



class ChooseAlarmSoundDialog(QDialog):
    def __init__(self, parent: PreferencesPage, prefs: Preferences):
        super().__init__(parent)
        self.prefs = prefs
        self.custom_title_bar = DialogTitleBar()

        self.alarm_player = AlarmPlayer(sound_key="")

        self.btn_group = QButtonGroup(self)
        self.radio_buttons: dict[str, QRadioButton] = {}

        self.initUI()

    def initUI(self):
        alarm_dialog_layout = QVBoxLayout()
        self.setLayout(alarm_dialog_layout)
        alarm_dialog_layout.setContentsMargins(0, 0, 0, 0)
        alarm_dialog_layout.setSpacing(0)
        alarm_dialog_layout.addWidget(self.custom_title_bar)

        self.setContentsMargins(0, 0, 0, 0)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.setObjectName("dialog")

        self.setFixedSize(385, 425) #! temp values

        btn_group_layout = QVBoxLayout()
        btn_group_layout.setContentsMargins(24, 16, 24, 16) #~~~STYLE~~~
        btn_group_layout.setSpacing(8) #~~~STYLE~~~

        button1 = self.make_radio_btn(key="alarm1")
        self.btn_group.addButton(button1)
        btn_group_layout.addWidget(button1)

        button2 = self.make_radio_btn(key="alarm2")
        self.btn_group.addButton(button2)
        btn_group_layout.addWidget(button2)

        button3 = self.make_radio_btn(key="alarm3")
        self.btn_group.addButton(button3)
        btn_group_layout.addWidget(button3)

        button4 = self.make_radio_btn(key="alarm4")
        self.btn_group.addButton(button4)
        btn_group_layout.addWidget(button4)

        button5 = self.make_radio_btn(key="alarm5")
        self.btn_group.addButton(button5)
        btn_group_layout.addWidget(button5)

        button6 = self.make_radio_btn(key=NO_SOUND)
        self.btn_group.addButton(button6)
        btn_group_layout.addWidget(button6)

        alarm_dialog_layout.addLayout(btn_group_layout)

        self.custom_title_bar.close_dialog_signal.connect(self.close_dialog)
        self.finished.connect(lambda _result: self.alarm_player.stop_playing())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#13131c"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 20, 20)

    def make_radio_btn(self, key: str):
        alarm_sound_name = helpers.sound_label(key, ALARM_SOUNDS, NO_SOUND, default_key=DEFAULT_PREFERENCES["alarm_sound"])
        btn = QRadioButton(alarm_sound_name)
        btn.clicked.connect(lambda: self.save_choice_and_play_preview(sound_key=key))
        self.radio_buttons[key] = btn
        return btn


    def showEvent(self, event) -> None:
        saved_button: QRadioButton = self.radio_buttons.get(self.prefs.get(key="alarm_sound"))
        if saved_button:
            saved_button.setChecked(True)
        super().showEvent(event)


    def save_choice_and_play_preview(self, sound_key: str):
        self.alarm_player.set_sound(key=sound_key)
        self.alarm_player.play_preview()
        self.prefs.set(key="alarm_sound", value=sound_key)       
        

    def close_dialog(self):
        self.alarm_player.stop_playing()
        #* .close is built-in. it calls closeEvent
        self.close()




class ChooseBackgroundSoundDialog(QDialog):
    def __init__(self, parent: PreferencesPage, prefs: Preferences):
        super().__init__(parent)
        self.prefs = prefs
        self.custom_title_bar = DialogTitleBar()

        self.background_player = BackgroundPlayer(sound_key="", prefs=prefs)

        self.btn_group = QButtonGroup(self)
        self.radio_buttons: dict[str, QRadioButton] = {}

        self.volume_icon = QLabel(self)
        self.volume_slider = QSlider(Qt.Orientation.Horizontal, self)
        self.volume_slider.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.volume_slider.setMinimum(0)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(self.prefs.get(key="user_volume"))

        self.initUI()

    def initUI(self):
        background_dialog_layout = QVBoxLayout()
        self.setLayout(background_dialog_layout)
        background_dialog_layout.setContentsMargins(0, 0, 0, 0)
        background_dialog_layout.setSpacing(0)
        background_dialog_layout.addWidget(self.custom_title_bar)

        self.setContentsMargins(0, 0, 0, 0)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.setObjectName("dialog")

        self.setFixedSize(385, 425)

        btn_group_layout = QVBoxLayout()
        btn_group_layout.setContentsMargins(24, 16, 24, 16) #~~~STYLE~~~
        btn_group_layout.setSpacing(8) #~~~STYLE~~~

        button1 = self.make_radio_btn(key=NO_SOUND)
        self.btn_group.addButton(button1)
        btn_group_layout.addWidget(button1)

        button2 = self.make_radio_btn(key="background1")
        self.btn_group.addButton(button2)
        btn_group_layout.addWidget(button2)

        button3 = self.make_radio_btn(key="background2")
        self.btn_group.addButton(button3)
        btn_group_layout.addWidget(button3)

        button4 = self.make_radio_btn(key="background3")
        self.btn_group.addButton(button4)
        btn_group_layout.addWidget(button4)

        background_dialog_layout.addLayout(btn_group_layout)

        slider_layout = QHBoxLayout()
        slider_layout.setContentsMargins(24, 0, 24, 20) #~~~STYLE~~~
        slider_layout.setSpacing(12) #~~~STYLE~~~

        
        slider_layout.addWidget(self.volume_icon)
        slider_layout.addWidget(self.volume_slider)
        background_dialog_layout.addLayout(slider_layout)

        self.custom_title_bar.close_dialog_signal.connect(self.close_dialog)
        self.volume_slider.valueChanged.connect(lambda value: self.prefs.set(key="user_volume", value=value))
        self.volume_slider.valueChanged.connect(self.update_volume_icon)
        self.update_volume_icon(self.volume_slider.value())

        self.finished.connect(lambda _result: self.background_player.stop_preview())


    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#13131c"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 20, 20)


    def make_radio_btn(self, key: str):
        background_sound_name = helpers.sound_label(key, BACKGROUND_SOUNDS, NO_SOUND)
        btn = QRadioButton(background_sound_name)
        btn.clicked.connect(lambda: self.save_choice_and_play_preview(sound_key=key))
        self.radio_buttons[key] = btn
        return btn


    def showEvent(self, event) -> None:
        saved_button: QRadioButton = self.radio_buttons.get(self.prefs.get(key="background_noise"))
        if saved_button:
            saved_button.setChecked(True)
        super().showEvent(event)


    def save_choice_and_play_preview(self, sound_key: str) -> None:
        self.background_player.set_sound(key=sound_key)
        self.background_player.play_preview()
        self.prefs.set(key="background_noise", value=sound_key)


    def close_dialog(self):
        #* Even if "play only when timer is on" is False, the sound that comes from the preview should stop
        #* so that the constant one starts
        self.background_player.stop_preview()
        self.close()


    def update_volume_icon(self, value: int) -> None:
        icon_key = "volume_off" if value == 0 else "volume_on"
        volume_icon_pixmap = QPixmap(str(ICONS[icon_key]))
        scaled_icon = volume_icon_pixmap.scaledToWidth(20, Qt.TransformationMode.SmoothTransformation)
        self.volume_icon.setPixmap(scaled_icon)
    

class DialogTitleBar(QWidget):
    close_dialog_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFixedHeight(40) # ~~~STYLE~~~

        self.close_btn = QPushButton(self)
        self.close_btn.setIcon(QIcon(str(ICONS["close_btn"])))
        self.close_btn.setObjectName("btn-close") # ~~~STYLE~~~
        self.close_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        dialog_title_bar_layout = QHBoxLayout(self)
        dialog_title_bar_layout.setContentsMargins(6, 2, 6, 2)
        dialog_title_bar_layout.addStretch()
        dialog_title_bar_layout.addWidget(self.close_btn)

        self.close_btn.clicked.connect(self.close_dialog_signal)    

#> ―――――――――――――――――――――――――――――― PREFERENCES PAGE'S TITLE BAR ――――――――――――――――――――――――――――――
        
class PreferencesPageTitleBar(QWidget):
    back_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setFixedHeight(40) # ~~~STYLE~~~

        self.back_btn = QPushButton(self)
        self.back_btn.setIcon(QIcon(str(ICONS["back_btn"])))
        self.back_btn.setIconSize(QSize(24, 24))
        self.back_btn.setObjectName("btn-title") # ~~~STYLE~~~
        self.back_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        preferences_title_bar_layout = QHBoxLayout(self)
        preferences_title_bar_layout.setContentsMargins(6, 2, 6, 2)
        preferences_title_bar_layout.addWidget(self.back_btn)
        preferences_title_bar_layout.addStretch()

        self.back_btn.clicked.connect(self.back_signal)        


    #* To move the window around
    def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                self.window().windowHandle().startSystemMove()
            super().mousePressEvent(event)



class ResetToDefaultConfirmationDialog(QDialog):
    def __init__(self, parent: PreferencesPage, prefs: Preferences):
        super().__init__(parent)
        self.prefs = prefs
        self.custom_title_bar = DialogTitleBar()

        self.lbl = QLabel("Are you sure you want to reset all current saved preferences?", self)
        self.yes_btn = QPushButton("Yes", self)
        self.no_btn = QPushButton("Cancel", self)

        self.initUI()


    def initUI(self):
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(self.custom_title_bar)

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.setObjectName("dialog")

        self.setFixedSize(320, 260)

        main_layout.addWidget(self.lbl)

        self.lbl.setAlignment(Qt.AlignmentFlag.AlignCenter) #~~~STYLE~~~
        self.lbl.setWordWrap(True) #~~~STYLE~~~
        self.no_btn.setObjectName("btn-action") #~~~STYLE~~~
        self.yes_btn.setObjectName("btn-action") #~~~STYLE~~~

        content_layout = QVBoxLayout() #~~~STYLE~~~
        content_layout.setContentsMargins(24, 20, 24, 20) #~~~STYLE~~~
        content_layout.setSpacing(24) #~~~STYLE~~~
        content_layout.addWidget(self.lbl) #~~~STYLE~~~

        btns_layout = QHBoxLayout()
        btns_layout.addStretch() #~~~STYLE~~~
        btns_layout.addWidget(self.no_btn)
        btns_layout.addWidget(self.yes_btn)
        btns_layout.addStretch() #~~~STYLE~~~
        content_layout.addLayout(btns_layout) #~~~STYLE~~~

        main_layout.addLayout(content_layout) #~~~STYLE~~~

        self.custom_title_bar.close_dialog_signal.connect(self.close)
        self.no_btn.clicked.connect(self.close)
        self.yes_btn.clicked.connect(self.reset_all)


    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#13131c"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 20, 20)


    def reset_all(self):
        self.prefs.reset_all_preferences()
        self.close()

#> ―――――――――――――――――――――――――――――― TIMER PAGE ――――――――――――――――――――――――――――――

class TimerPage(QWidget):
    alarm_signal = pyqtSignal()

    def __init__(self, prefs: Preferences, tray_icon: QSystemTrayIcon):
        super().__init__()
        self.prefs = prefs
        self.warning_bfr_end = self.prefs.get(key="warning_bfr_end")
        self.notif_sound = AlarmPlayer(sound_key="warning_bfr_end_notif")
        self.alarm_sound = AlarmPlayer(sound_key=self.prefs.get("alarm_sound"))
        self.background_noise = BackgroundPlayer(sound_key=self.prefs.get("background_noise"), prefs=prefs)
        self.background_noise_constantly_decision(only_with_timer=self.prefs.get(key="play_only_when_timer_on"))

        self.tray_icon = tray_icon

        self.hours_field = QLineEdit(self)
        self.minutes_field = QLineEdit(self)
        self.seconds_field = QLineEdit(self)
        self.digits_fields = [self.hours_field, self.minutes_field, self.seconds_field]

        self.colon = QLabel(self)
        self.colon2 = QLabel(self)

        self.time = QTime()
        self.timer = QTimer(self)
        self.resume_ms = 1000

        self.start_and_pause_btn = QPushButton(self)
        self.cancel_btn = QPushButton(self)

        self.set_default_config()
        self.initUI()


    def set_default_config(self):
        self.timer.setInterval(1000)

        #* Sets a regular expression for all three fields (hours, minutes, seconds)
        regex_hour = QRegularExpression(r"^([01]?[0-9]|2[0-3])?$")
        regex_min_sec = QRegularExpression(r"^([0-5]?[0-9]?)$")
        self.hours_field.setValidator(QRegularExpressionValidator(regex_hour))
        self.minutes_field.setValidator(QRegularExpressionValidator(regex_min_sec))
        self.seconds_field.setValidator(QRegularExpressionValidator(regex_min_sec))   

        self.cancel_btn.setDisabled(True)
        helpers.set_to_detect_input_in_fields(
                    fields=self.digits_fields,
                    slot=self.update_clear_btn_state
                )

        self.start_and_pause_btn.clicked.connect(self.start_timer)
        self.cancel_btn.clicked.connect(self.clear_timer)

        self.timer.timeout.connect(self.update_display_time)  


    def initUI(self) -> None:
        timer_page_layout = QVBoxLayout()
        self.setLayout(timer_page_layout)
        timer_page_layout.setContentsMargins(24, 8, 24, 28) # ~~~STYLE~~~
        timer_page_layout.setSpacing(0) # ~~~STYLE~~~

        self.preset_buttons_container = QWidget()
        self.preset_buttons_container.setFixedHeight(88)

        timer_page_layout.addWidget(self.preset_buttons_container)

        self.start_and_pause_btn.setIcon(QIcon(str(ICONS["start_btn"])))
        self.start_and_pause_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.start_and_pause_btn.setFixedWidth(52)
        self.start_and_pause_btn.setMinimumHeight(52)
        self.start_and_pause_btn.setIconSize(QSize(105, 105))

        self.cancel_btn.setIcon(QIcon(str(ICONS["cancel_btn"])))
        self.cancel_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.cancel_btn.setIconSize(QSize(34, 34))

        self.hours_field.setPlaceholderText("00")
        self.minutes_field.setPlaceholderText("00")
        self.seconds_field.setPlaceholderText("00")
        
        colon_pixmap = QPixmap(str(ICONS["colon"]))
        scaled_colon= colon_pixmap.scaledToWidth(52, Qt.TransformationMode.SmoothTransformation)
        self.colon.setPixmap(scaled_colon)
        self.colon2.setPixmap(scaled_colon)

        # ~~~STYLE~~~
        for field in self.digits_fields:
            field.setObjectName("digits-field")
            field.setFixedSize(96, 104)
            field.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # ~~~STYLE~~~
        for colon in (self.colon, self.colon2):
            colon.setObjectName("digits-colon")
            colon.setFixedSize(28, 104)
            colon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.colon_opacities = []
        for colon in (self.colon, self.colon2):
            opacity = QGraphicsOpacityEffect(colon)
            colon.setGraphicsEffect(opacity)
            self.colon_opacities.append(opacity)


        # ~~~STYLE~~~
        palette = self.hours_field.palette()
        palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#55556E"))
        for field in self.digits_fields:
            field.setPalette(palette)

        digits_layout = QHBoxLayout()
        digits_layout.setSpacing(0) # ~~~STYLE~~~
        digits_layout.setContentsMargins(0, 0, 0, 0)
        digits_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        helpers.add_widget_to_layout(
            layout=digits_layout,
            widgets=[
                self.hours_field,
                self.colon,
                self.minutes_field,
                self.colon2,
                self.seconds_field,
            ]
        )

        self.cancel_btn.setObjectName("btn-cancel") # ~~~STYLE~~~
        self.start_and_pause_btn.setObjectName("btn-start") # ~~~STYLE~~~

        buttons_layout = QGridLayout()
        buttons_layout.setColumnStretch(0, 1)
        buttons_layout.setColumnStretch(1, 0)
        buttons_layout.setColumnStretch(2, 1)
        buttons_layout.addWidget(self.start_and_pause_btn, 0, 1, alignment=Qt.AlignmentFlag.AlignCenter)
        buttons_layout.addWidget(self.cancel_btn, 0, 0, alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

        timer_page_layout.addStretch(2) # ~~~STYLE~~~
        timer_page_layout.addLayout(digits_layout)
        timer_page_layout.addSpacing(28) # ~~~STYLE~~~
        timer_page_layout.addLayout(buttons_layout)
        timer_page_layout.addStretch(3) # ~~~STYLE~~~


    def background_noise_constantly_decision(self, only_with_timer: bool) -> None:
        if not only_with_timer:
            if self.background_noise.player.playbackState() in (QMediaPlayer.PlaybackState.StoppedState, QMediaPlayer.PlaybackState.PausedState):
                self.background_noise.player.play()
        else:
            if self.background_noise.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState \
            and not self.timer.isActive():
                self.background_noise.player.stop()

                
    def updated_background_noise_sound(self):
        self.background_noise.set_sound(key=self.prefs.get(key="background_noise"))


    def play_background_noise_if_wanted(self) -> None:
        wanted = self.timer.isActive() or not self.prefs.get(key="play_only_when_timer_on")
        if wanted and not self.background_noise.output.isMuted():
            self.background_noise.player.play()


    def update_alarm_sound(self):
        self.alarm_sound.set_sound(key=self.prefs.get(key="alarm_sound"))


    #* For QSystemTrayIcon.showMessage()
    def message_sys_notif(self):
        return (
            "Warning Before End of Timer",
            f"{self.warning_bfr_end} minutes remaining for the end",
            QIcon(str(ICONS["temp_icon"])), #! Placeholder for logo
            4500 #* 4 secs and 500 ms
        )


    def update_warning_bfr_end(self):
        self.warning_bfr_end = self.prefs.get(key="warning_bfr_end")


    #* When timer is not on, by default, cancel button is disabled. If user inputs anything,
    #* then it sets the button enabled. And if the user manually clears the fields,
    #* the button is disabled again
    def update_clear_btn_state(self):
        if any(field.text() for field in self.digits_fields):
            self.cancel_btn.setEnabled(True)
            return
        self.cancel_btn.setEnabled(False)


    # ~~~STYLE~~~
    def set_digits_dim(self, dim: bool) -> None:
        for widget in (*self.digits_fields, self.colon, self.colon2):
            widget.setProperty("dim", dim)
            helpers.refresh_style(widget)
        for opacity in self.colon_opacities:
            opacity.setOpacity(0.35 if dim else 1.0)


    # ~~~STYLE~~~
    def clear_field_error(self) -> None:
        for field in self.digits_fields:
            if field.property("error"):
                field.setProperty("error", False)
                helpers.refresh_style(field)


    # ~~~STYLE~~~
    def flash_empty_fields(self) -> None:
        for field in self.digits_fields:
            field.setProperty("error", True)
            helpers.refresh_style(field)
        QTimer.singleShot(500, self.clear_field_error)


    def pause_timer(self) -> None:
        self.resume_ms = max(self.timer.remainingTime(), 0)
        self.timer.stop()
        self.set_digits_dim(True) # ~~~STYLE~~~
        self.start_and_pause_btn.setIcon(QIcon(str(ICONS["start_btn"])))


    def start_timer(self): 
        if self.timer.isActive():
            self.pause_timer()
            if self.prefs.get(key="play_only_when_timer_on") is True:
                self.background_noise.player.pause()
            return

        #* .isValid() will return False when the time obj (QTime) is null/empty
        if not self.time.isValid():
            h, m, s = (int(field.text() or 0) for field in self.digits_fields)
            tm = QTime(h, m, s)

            if not tm.isValid() or tm == QTime(0, 0, 0):
                self.flash_empty_fields() # ~~~STYLE~~~
                return
            
            self.time = tm
            #* Stores the last session used, so it can be repeated if wanted
            self.last_time = tm 
        
        self.timer.start(self.resume_ms)
        self.set_digits_dim(False) # ~~~STYLE~~~
        self.background_noise.player.play()
        helpers.make_fields_read_only(fields=self.digits_fields, read_only=True)
        self.start_and_pause_btn.setIcon(QIcon(str(ICONS["pause_btn"])))
        self.cancel_btn.setEnabled(True)


    def clear_timer(self) -> None:
        self.timer.stop()
        self.set_digits_dim(False) # ~~~STYLE~~~
        self.clear_field_error() # ~~~STYLE~~~
        if self.prefs.get(key="play_only_when_timer_on"):
            self.background_noise.player.pause()
        self.time = QTime()
        self.resume_ms = 1000
        self.timer.setInterval(1000)
        helpers.clear_all_fields(fields=self.digits_fields)
        helpers.make_fields_read_only(fields=self.digits_fields, read_only=False)
        self.start_and_pause_btn.setIcon(QIcon(str(ICONS["start_btn"])))
        self.cancel_btn.setDisabled(True)

            
    def update_display_time(self):
        if self.timer.interval() != 1000:
            self.timer.setInterval(1000)
            
        self.time = self.time.addSecs(-1)
        digits = [self.time.hour(), self.time.minute(), self.time.second()] 
        self.hours_field.setText(str(digits[0]) if self.time.hour() >=10 else f"0{digits[0]}")
        self.minutes_field.setText(str(digits[1]) if self.time.minute() >= 10 else f"0{digits[1]}")
        self.seconds_field.setText(str(digits[2]) if self.time.second() >= 10 else f"0{digits[2]}")

        #* If it's not off (0) and current time subtracted by the warning value (in seconds) = end
        if self.warning_bfr_end and self.time.addSecs(- self.warning_bfr_end * 60) == QTime(0, 0, 0):
            self.play_warning_notif()
            
        if self.time == QTime(0, 0, 0):
            self.clear_timer()
            self.background_noise.player.pause()
            self.alarm_signal.emit() #* Changes to the alarm page and plays the alarm
            return


    def play_warning_notif(self):
        self.background_noise.duck()
        
        title, text, icon, timeout, = self.message_sys_notif()
        QTimer.singleShot(timeout, self.background_noise.restore_volume) 

        sent = send_notification(title, text, icon=str(ICONS["temp_icon"]), timeout_ms=timeout) #! Placeholder for logo
        if not sent and self.tray_icon.isVisible():
            self.tray_icon.showMessage(title, text, icon, timeout)
        self.notif_sound.play_once()


    def repeat(self) -> None:
        time = self.last_time
        for field, value in zip(self.digits_fields, (time.hour(), time.minute(), time.second())):
            field.setText(f"{value:02d}")
        self.start_timer()

#> ―――――――――――――――――――――――――――――― ALARM PAGE ――――――――――――――――――――――――――――――

class AlarmPage(QWidget):
    repeat_btn_signal = pyqtSignal()
    stop_btn_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.invisible_title_bar = InvisibleTitleBar()

        #* This timer is to connect to set_current_time, for a live clock of the current time
        self.alarm_page_timer = QTimer(self)
        self.alarm_page_timer.setInterval(1000)
        
        self.current_time_txt = QLabel(self)
        self.current_time_value = QLabel(self)

        self.repeat_btn = QPushButton(self)
        self.stop_btn = QPushButton(self)

        self.initUI()


    def initUI(self):
        alarm_page_main_layout = QVBoxLayout()
        self.setLayout(alarm_page_main_layout)
        alarm_page_main_layout.setContentsMargins(0, 0, 0, 0) # ~~~STYLE~~~
        alarm_page_main_layout.setSpacing(0) # ~~~STYLE~~~

        alarm_page_main_layout.addWidget(self.invisible_title_bar)
        
        self.current_time_txt.setText("Time now")
        self.current_time_txt.setObjectName("alarm-clock-label") # ~~~STYLE~~~
        self.current_time_value.setObjectName("alarm-clock-value") # ~~~STYLE~~~
        self.current_time_txt.setAlignment(Qt.AlignmentFlag.AlignCenter) # ~~~STYLE~~~
        self.current_time_value.setAlignment(Qt.AlignmentFlag.AlignCenter) # ~~~STYLE~~~

        current_time_layout = QVBoxLayout()
        current_time_layout.setSpacing(4) # ~~~STYLE~~~
        helpers.add_widget_to_layout(
            layout=current_time_layout,
            widgets=[self.current_time_txt, self.current_time_value]
        )

        self.repeat_btn.setIcon(QIcon(str(ICONS["restart_btn"])))
        self.repeat_btn.setIconSize(QSize(32, 32))
        self.repeat_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.stop_btn.setIcon(QIcon(str(ICONS["stop_btn"])))
        self.stop_btn.setIconSize(QSize(32, 32))
        self.stop_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self.repeat_btn.setText("Repeat")
        self.stop_btn.setText("Stop")
        self.repeat_btn.setObjectName("btn-repeat") # ~~~STYLE~~~
        self.stop_btn.setObjectName("btn-stop") # ~~~STYLE~~~
        self.repeat_btn.setFixedSize(320, 120) # ~~~STYLE~~~
        self.stop_btn.setFixedSize(320, 120) # ~~~STYLE~~~

        alarm_buttons_layout = QVBoxLayout()
        alarm_buttons_layout.setSpacing(26) # ~~~STYLE~~~
        alarm_buttons_layout.addStretch() # ~~~STYLE~~~
        alarm_buttons_layout.addWidget(self.repeat_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        alarm_buttons_layout.addWidget(self.stop_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        alarm_buttons_layout.addStretch() # ~~~STYLE~~~

        alarm_page_main_layout.addStretch(1) # ~~~STYLE~~~
        alarm_page_main_layout.addLayout(current_time_layout)
        alarm_page_main_layout.addStretch(2) # ~~~STYLE~~~
        alarm_page_main_layout.addLayout(alarm_buttons_layout)
        alarm_page_main_layout.addStretch(3) # ~~~STYLE~~~

        self.alarm_page_timer.timeout.connect(self.set_current_time)
        self.repeat_btn.clicked.connect(self.repeat_btn_signal)
        self.stop_btn.clicked.connect(self.stop_btn_signal)


    def start_current_time_clock(self) -> None:
        self.set_current_time()
        self.alarm_page_timer.start()


    def stop_current_time_clock(self) -> None:
        self.alarm_page_timer.stop()
        
        
    def set_current_time(self) -> None:
        self.current_time_value.setText(datetime.now().strftime("%H:%M"))


#* To be able to move the AlarmPage window around
class InvisibleTitleBar(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(40) # ~~~STYLE~~~

        layout = QHBoxLayout()
        self.setLayout(layout)
        layout.setContentsMargins(8, 6, 8, 6)

    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()
        super().mousePressEvent(event)


#> ―――――――――――――――――――――――――――――― ―――――――――――――――――――――――――――――― ――――――――――――――――――――――――――――――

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