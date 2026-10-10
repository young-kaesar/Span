import sys, os
from . import helpers
from.config import ALARM_SOUNDS
from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QWidget, QLineEdit, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QCheckBox, QComboBox, QStackedWidget, QFileDialog
    )
from PyQt6.QtGui import QIcon, QRegularExpressionValidator
from PyQt6.QtCore import (
    QRegularExpression, QTime, QTimer, QUrl, pyqtSignal, QSettings, QStandardPaths,
    QCoreApplication
)
from PyQt6.QtMultimedia import QSoundEffect, QMediaDevices

PARENT_DIR = Path(__file__).resolve().parent.parent #! TEMP
ICON_PATH = f"{PARENT_DIR}/static/icons/temp-icon.svg" #! TEMP


#> ―――――――――――――――――――――――――――――― Timer Page ――――――――――――――――――――――――――――――

class TimerApp(QWidget):
    alarm_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.user_settings = "" #* Gets the obj from MainWindow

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

        self.alarm_sound_checkbox = QCheckBox(self)
        self.alarm_sound_options = QComboBox(self)

        self.alarm_sound = QSoundEffect()
        
        self.warning_bfr_alarm_checkbox = QCheckBox(self)
        self.warning_bfr_alarm_options = QComboBox(self)

        self.background_sounds_checkbox = QCheckBox(self)
        self.background_sounds_options = QComboBox(self)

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
                    slot=self.clear_fields_bfr_timer
                )

        self.start_and_pause_btn.clicked.connect(self.start_timer)
        self.cancel_btn.clicked.connect(self.clear_timer)

        self.timer.timeout.connect(self.update_display_time)

        self.alarm_sound_checkbox.checkStateChanged.connect(self.mute_or_unmute_alarm_sound)
        self.alarm_sound_checkbox.setChecked(True)
        self.alarm_sound_options.currentIndexChanged.connect(self.change_alarm_sound)
    
        #! Placeholder / Temp
        src = QUrl.fromLocalFile(str(ALARM_SOUNDS["sample1"]))
        self.alarm_sound.setSource(src)
        
        self.alarm_sound.setAudioDevice(QMediaDevices.defaultAudioOutput())
        self.alarm_sound.setLoopCount(-2) #* Infinite loop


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

        options_layout = QVBoxLayout()

        alarm_sound_layout = QHBoxLayout()
        self.alarm_sound_checkbox.setText("Alarm Sound")
        #* Adds a label to each option, along with the file path for the file. These are only the defaults 
        helpers.add_items_to_combo_box(
            config_const=ALARM_SOUNDS,
            combo_box=self.alarm_sound_options
        )

        helpers.add_widget_to_layout(
            layout=alarm_sound_layout,
            widgets=[
                self.alarm_sound_checkbox,
                self.alarm_sound_options,
            ]
        )

        warning_bfr_alarm_layout = QHBoxLayout()
        self.warning_bfr_alarm_checkbox.setText("Warning Before End")
        self.warning_bfr_alarm_options.addItems(["5min", "10min", "20min"])
        helpers.add_widget_to_layout(
            layout=warning_bfr_alarm_layout,
            widgets=[
                self.warning_bfr_alarm_checkbox,
                self.warning_bfr_alarm_options,
            ]
        )

        background_sounds_layout = QHBoxLayout()
        self.background_sounds_checkbox.setText("Background sound")
        self.background_sounds_options.addItems(["x", "y", "z"])
        helpers.add_widget_to_layout(
            layout=background_sounds_layout,
            widgets=[
                self.background_sounds_checkbox,
                self.background_sounds_options,
            ]
        )

        #* Adds all three optional settings into one layout/container.
        helpers.add_layout_to_layout(
            parent_layout=options_layout,
            child_layouts=[
                alarm_sound_layout,
                warning_bfr_alarm_layout,
                background_sounds_layout,
            ]
        )

        #* Adds everything into their respective places
        helpers.add_layout_to_layout(
            parent_layout=timer_page_layout,
            child_layouts=[
                digits_layout,
                buttons_layout,
                options_layout,
            ]
        )

        #TODO STYLE: If user clicks on start button without an input, a red highlight displays on the digits fields


    #* When timer is not on, by default, cancel button is disabled. If user inputs anything,
    #* then it sets the button enabled. And if the user manually clears the fields,
    #* the button is disabled again
    def clear_fields_bfr_timer(self):
        if any(field.text() for field in self.digits_fields):
            self.cancel_btn.setEnabled(True)
            return
        self.cancel_btn.setEnabled(False)


    def start_timer(self): 
        if self.timer.isActive():
            self.pause_timer()
            return

        #* .isValid() returns false here, bc the time obj (QTime) is null/empty, activating this block
        if not self.time.isValid():
            h, m, s = (int(field.text() or 0) for field in self.digits_fields)
            tm = QTime(h, m, s)
            if not tm.isValid() or tm == QTime(0, 0, 0):
                #TODO STYLE: Subtle red highlight on the digits fields line
                return
            self.time = tm
            self.last_time = tm #* Stores the last session setup the user used, so it can be repeated
        
        self.timer.start(self.resume_ms)
        helpers.make_fields_read_only(fields=self.digits_fields, read_only=True)
        self.start_and_pause_btn.setText("||") #! TEMP, should set to a pause icon
        self.cancel_btn.setEnabled(True)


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
            self.alarm_sound.play() #! Placeholder
            return

    
    def pause_timer(self) -> None:
        self.resume_ms = max(self.timer.remainingTime(), 0)
        self.timer.stop()
        #TODO STYLE: Make opacity of digits low
        self.start_and_pause_btn.setText(">>>") #! TEMP, should set to the start icon again


    def clear_timer(self) -> None:
        self.timer.stop()
        self.time = QTime()
        self.resume_ms = 1000
        self.timer.setInterval(1000)
        helpers.clear_all_fields(fields=self.digits_fields)
        helpers.make_fields_read_only(fields=self.digits_fields, read_only=False)
        self.start_and_pause_btn.setText(">>>") #! TEMP, should set the start icon again
        self.cancel_btn.setDisabled(True)


    def repeat(self) -> None:
        time = self.last_time
        for field, value in zip(self.digits_fields, (time.hour(), time.minute(), time.second())):
            field.setText(f"{value:02d}")
        self.start_timer()


    def mute_or_unmute_alarm_sound(self) -> None:
        if self.alarm_sound_checkbox.isChecked():
            self.alarm_sound.setMuted(False)
        else:
            self.alarm_sound.setMuted(True)

    
    def change_alarm_sound(self, index: int) -> None:
            #* Within the combo box options, each one has an index and path attached to it
            path = self.alarm_sound_options.itemData(index)
            src = QUrl.fromLocalFile(path)
            self.alarm_sound.setSource(src)
    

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
        
        self.current_time_txt.setText("Current Time")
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


    def start_clock(self) -> None:
        self.set_current_time()
        self.alarm_page_timer.start()


    def stop_clock(self) -> None:
        self.alarm_page_timer.stop()
        
        
    def set_current_time(self):
        self.current_time_value.setText(datetime.now().strftime("%H:%M"))

#> ―――――――――――――――――――――――――――――― Main Structure ――――――――――――――――――――――――――――――

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        QCoreApplication.setOrganizationName("young-kaesar")
        QCoreApplication.setApplicationName("Span")

        self.user_settings = self.initUserSettings() 

        self.timer_page = TimerApp()
        self.timer_page.user_settings = self.user_settings

        self.alarm_page = AlarmPage()

        self.stack = QStackedWidget(self)
        self.stack.addWidget(self.timer_page)
        self.stack.addWidget(self.alarm_page)

        self.setWindowTitle("Span")
        self.setWindowIcon(QIcon(ICON_PATH)) #! Placeholder

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(self.stack)

        self.timer_page.alarm_signal.connect(self.show_alarm_page)
        self.alarm_page.stop_btn_signal.connect(self.stop_timer)
        self.alarm_page.repeat_btn_signal.connect(self.repeat_timer)


    def initUserSettings(self) -> QSettings:
        user_app_data_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation
        )
        os.makedirs(user_app_data_dir, exist_ok=True)
        config_path = os.path.join(user_app_data_dir, "config.ini")
        return QSettings(config_path, QSettings.Format.IniFormat)


    def show_alarm_page(self) -> None:
        self.alarm_page.start_clock()
        self.stack.setCurrentWidget(self.alarm_page)


    def stop_timer(self) -> None:
        self.alarm_page.stop_clock()
        self.timer_page.alarm_sound.stop()
        self.stack.setCurrentWidget(self.timer_page)
        

    def repeat_timer(self) -> None:
        self.alarm_page.stop_clock()
        self.timer_page.alarm_sound.stop()
        self.stack.setCurrentWidget(self.timer_page)
        self.timer_page.repeat()

#> ―――――――――――――――――――――――――――――― ―――――――――――――――――――――――――――――― ――――――――――――――――――――――――――――――

def main():
    app = QApplication(sys.argv)
    timer_app = MainWindow()
    timer_app.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()