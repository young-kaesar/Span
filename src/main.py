import sys, os
from . import helpers
from.config import ALARM_SOUNDS, INFINITE_LOOP, PREVIEW_LOOP
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QWidget, QLineEdit, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QCheckBox, QComboBox, QStackedWidget, QFileDialog
    )
from PyQt6.QtGui import QIcon, QRegularExpressionValidator
from PyQt6.QtCore import (
    QRegularExpression, QTime, QTimer, QUrl, pyqtSignal, QSettings, QStandardPaths,
    QCoreApplication, Qt
)
from PyQt6.QtMultimedia import QSoundEffect, QMediaDevices

PARENT_DIR = Path(__file__).resolve().parent.parent #! TEMP
ICON_PATH = f"{PARENT_DIR}/static/icons/temp-icon.svg" #! TEMP

#> ―――――――――――――――――――――――――――――― Base Structure For All Pages ――――――――――――――――――――――――――――――

class Base(QWidget):
    def __init__(self):
        super().__init__()
        QCoreApplication.setOrganizationName("young-kaesar")
        QCoreApplication.setApplicationName("Span")

        self.user_settings = self.initUserSettings() 

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0) #! Might be TEMP

        self.setObjectName("main-window")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("#main-window { background-color: #151521; }") #! TEMP

        #* Despite not having a default title bar, these are in use on the taskbar
        self.setWindowTitle("Span")
        self.setWindowIcon(QIcon(ICON_PATH)) #! Placeholder

        self.setFixedSize(620, 600) #! TEMP

        self.title_bar = TitleBar()
        self.main_layout.addWidget(self.title_bar)

        self.timer_page = TimerPage()
        self.preferences_page = PreferencesPage()
        self.alarm_page = AlarmPage()

        self.stack = QStackedWidget(self)
        self.stack.addWidget(self.timer_page)
        self.stack.addWidget(self.preferences_page)
        self.stack.addWidget(self.alarm_page)
        
        self.main_layout.addWidget(self.stack)

        self.title_bar.preferences_signal.connect(self.show_preferences_page)
        self.preferences_page.go_back_signal.connect(self.back_to_timer_page)
        self.timer_page.alarm_signal.connect(self.show_alarm_page)
        self.alarm_page.stop_btn_signal.connect(self.stop_timer_alarm)
        self.alarm_page.repeat_btn_signal.connect(self.repeat_timer)


    def initUserSettings(self) -> QSettings:
        user_app_data_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation
        )
        os.makedirs(user_app_data_dir, exist_ok=True)
        config_path = os.path.join(user_app_data_dir, "config.ini")
        return QSettings(config_path, QSettings.Format.IniFormat)


    def show_preferences_page(self) -> None:
        self.title_bar.hide()
        self.stack.setCurrentWidget(self.preferences_page)


    #* This is from the preferences back button
    def back_to_timer_page(self) -> None:
        self.title_bar.show()
        self.stack.setCurrentWidget(self.timer_page)


    def show_alarm_page(self) -> None:
        self.title_bar.hide()
        
        #* This clock that is initialized is the one to display the current time
        self.alarm_page.start_current_time_clock()
        self.stack.setCurrentWidget(self.alarm_page)


    def stop_timer_alarm(self) -> None:
        self.alarm_page.stop_current_time_clock()
        self.title_bar.show()
        self.stack.setCurrentWidget(self.timer_page)

        
    def repeat_timer(self) -> None:
        self.alarm_page.stop_current_time_clock()
        self.title_bar.show()
        self.stack.setCurrentWidget(self.timer_page)
        self.timer_page.repeat()

#> ―――――――――――――――――――――――――――――― Base Title Bar ――――――――――――――――――――――――――――――

class TitleBar(QWidget):
    preferences_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.preferences_btn = QPushButton("...", self) #! TEMP, add icon later
        self.minimize_btn = QPushButton("-", self) #! TEMP, add icon later
        self.close_btn = QPushButton("x", self) #! TEMP, add icon later

        title_bar_layout = QHBoxLayout(self)
        title_bar_layout.setContentsMargins(8, 6, 8, 6)
        title_bar_layout.addWidget(self.preferences_btn)
        title_bar_layout.addStretch()
        title_bar_layout.addWidget(self.minimize_btn)
        title_bar_layout.addWidget(self.close_btn)

        self.setObjectName("title-bar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True) #! TEMP
        self.setStyleSheet("#title-bar { background-color: #189bf2; } ") #! TEMP

        self.preferences_btn.clicked.connect(self.preferences_signal)
        self.minimize_btn.clicked.connect(lambda: self.window().showMinimized())
        self.close_btn.clicked.connect(lambda: self.window().close()) #! This one might have to be changed for the system tray option


    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()
        super().mousePressEvent(event)

#> ―――――――――――――――――――――――――――――― Preferences Page ――――――――――――――――――――――――――――――

class PreferencesPage(QWidget):
    go_back_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.preferences_title_bar = PreferencesPageTitleBar()

        self.x = QPushButton("x", self)

        preferences_page_layout = QVBoxLayout(self)
        preferences_page_layout.setContentsMargins(0, 0, 0, 0)
        preferences_page_layout.setSpacing(0) #! Might be TEMP
        preferences_page_layout.addWidget(self.preferences_title_bar)
        preferences_page_layout.addWidget(self.x)

        self.preferences_title_bar.back_signal.connect(self.go_back_signal)
        

        
class PreferencesPageTitleBar(QWidget):
    back_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.back_btn = QPushButton("<", self) #! TEMP, should get an icon

        preferences_title_bar_layout = QHBoxLayout(self)
        preferences_title_bar_layout.setContentsMargins(8, 6, 8, 6)
        preferences_title_bar_layout.addWidget(self.back_btn)
        preferences_title_bar_layout.addStretch()

        self.back_btn.clicked.connect(self.back_signal)        

    def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                self.window().windowHandle().startSystemMove()
            super().mousePressEvent(event)

#> ―――――――――――――――――――――――――――――― Timer Page ――――――――――――――――――――――――――――――

class TimerPage(QWidget):
    alarm_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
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
        #TODO STYLE: Font stuff should be here

        timer_page_layout = QVBoxLayout()
        self.setLayout(timer_page_layout)

        self.start_and_pause_btn.setIcon(QIcon(ICON_PATH)) #! Placeholder
        self.cancel_btn.setIcon(QIcon(ICON_PATH)) #! Placeholder
        self.start_and_pause_btn.setText(">") #! Temp (to delete)
        self.cancel_btn.setText("x") #! Temp (to delete)

        self.hours_field.setPlaceholderText("00")
        self.minutes_field.setPlaceholderText("00")
        self.seconds_field.setPlaceholderText("00")
        self.colon.setText(":")
        self.colon2.setText(":")

        digits_layout = QHBoxLayout()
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
        
        buttons_layout = QHBoxLayout()
        helpers.add_widget_to_layout(
            layout=buttons_layout,
            widgets=[
                self.cancel_btn,
                self.start_and_pause_btn,
            ]
        )

        helpers.add_layout_to_layout(
            parent_layout=timer_page_layout,
            child_layouts=[
                digits_layout,
                buttons_layout,
            ]
        )

        #TODO STYLE: If user clicks on start button without an input, a red highlight displays on the digits fields


    #* When timer is not on, by default, cancel button is disabled. If user inputs anything,
    #* then it sets the button enabled. And if the user manually clears the fields,
    #* the button is disabled again
    def update_clear_btn_state(self):
        if any(field.text() for field in self.digits_fields):
            self.cancel_btn.setEnabled(True)
            return
        self.cancel_btn.setEnabled(False)


    def pause_timer(self) -> None:
        self.resume_ms = max(self.timer.remainingTime(), 0)
        self.timer.stop()
        #TODO STYLE: Make opacity of digits low
        self.start_and_pause_btn.setText(">>>") #! TEMP, should set to the start icon again


    def start_timer(self): 
        if self.timer.isActive():
            self.pause_timer()
            return

        #* .isValid() will return False when the time obj (QTime) is null/empty
        if not self.time.isValid():
            h, m, s = (int(field.text() or 0) for field in self.digits_fields)
            tm = QTime(h, m, s)

            if not tm.isValid() or tm == QTime(0, 0, 0):
                #TODO STYLE: Subtle red highlight on the digits fields line
                return
            
            self.time = tm
            #* Stores the last session setup the user used, so it can be repeated
            self.last_time = tm 
        
        self.timer.start(self.resume_ms)
        helpers.make_fields_read_only(fields=self.digits_fields, read_only=True)
        self.start_and_pause_btn.setText("||") #! TEMP, should set to a pause icon
        self.cancel_btn.setEnabled(True)


    def clear_timer(self) -> None:
        self.timer.stop()
        self.time = QTime()
        self.resume_ms = 1000
        self.timer.setInterval(1000)
        helpers.clear_all_fields(fields=self.digits_fields)
        helpers.make_fields_read_only(fields=self.digits_fields, read_only=False)
        self.start_and_pause_btn.setText(">>>") #! TEMP, should set the start icon again
        self.cancel_btn.setDisabled(True)

            
    def update_display_time(self):
        if self.timer.interval() != 1000:
            self.timer.setInterval(1000)
            
        self.time = self.time.addSecs(-1)
        digits = [self.time.hour(), self.time.minute(), self.time.second()] 
        self.hours_field.setText(str(digits[0]) if self.time.hour() >=10 else f"0{digits[0]}")
        self.minutes_field.setText(str(digits[1]) if self.time.minute() >= 10 else f"0{digits[1]}")
        self.seconds_field.setText(str(digits[2]) if self.time.second() >= 10 else f"0{digits[2]}")

        if self.time == QTime(0, 0, 0):
            self.clear_timer()
            self.alarm_signal.emit() #* This changes to the alarm page
            print("ENDED") #! TEMP
            return


    def repeat(self) -> None:
        time = self.last_time
        for field, value in zip(self.digits_fields, (time.hour(), time.minute(), time.second())):
            field.setText(f"{value:02d}")
        self.start_timer()

#> ―――――――――――――――――――――――――――――― Alarm Page ――――――――――――――――――――――――――――――

class AlarmPage(QWidget):
    repeat_btn_signal = pyqtSignal()
    stop_btn_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        #* This timer is to connect to set_current_time, for a live clock of the current time
        self.alarm_page_timer = QTimer(self)
        self.alarm_page_timer.setInterval(1000)
        
        self.current_time_txt = QLabel(self)
        self.current_time_value = QLabel(self)

        self.repeat_btn = QPushButton(self)
        self.stop_btn = QPushButton(self)

        self.initAlarmPageUI()


    def initAlarmPageUI(self):

        alarm_page_main_layout = QVBoxLayout()
        self.setLayout(alarm_page_main_layout)
        
        self.current_time_txt.setText("Time now")
        current_time_layout = QVBoxLayout()
        helpers.add_widget_to_layout(
            layout=current_time_layout,
            widgets=[self.current_time_txt, self.current_time_value]
        )
  
        self.repeat_btn.setText("Repeat")
        self.stop_btn.setText("Stop")

        alarm_buttons_layout = QVBoxLayout()
        helpers.add_widget_to_layout(
            layout=alarm_buttons_layout,
            widgets=[self.repeat_btn, self.stop_btn]
        )

        helpers.add_layout_to_layout(
            parent_layout=alarm_page_main_layout,
            child_layouts=[
                current_time_layout,
                alarm_buttons_layout,
            ]
        )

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

#> ―――――――――――――――――――――――――――――― ―――――――――――――――――――――――――――――― ――――――――――――――――――――――――――――――

def main():
    app = QApplication(sys.argv)
    timer_app = Base()
    timer_app.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()