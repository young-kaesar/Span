import sys
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLineEdit, QHBoxLayout, QVBoxLayout, QPushButton,
    QLabel, QCheckBox, QComboBox
    )
from PyQt6.QtGui import QIcon, QRegularExpressionValidator
from PyQt6.QtCore import (
    QRegularExpression, QTime, QTimer
)
from pathlib import Path


PARENT_DIR = Path(__file__).resolve().parent
ICON_PATH = f"{PARENT_DIR}/static/icons/temp-icon.svg"


class TimerApp(QWidget):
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
        self.timer.setInterval(1000)

        self.start_and_pause_btn = QPushButton(self)
        self.cancel_btn = QPushButton(self)

        self.end_sound_check = QCheckBox(self)
        self.end_sound_options = QComboBox(self)

        self.warning_bfr_end_check = QCheckBox(self)
        self.warning_bfr_end_options = QComboBox(self)

        self.background_noise_check = QCheckBox(self)
        self.background_noise_options = QComboBox(self)

        self.initUI()



    def initUI(self) -> None:
        self.setWindowTitle("[TIMER]") #! Placeholder
        self.setWindowIcon(QIcon(ICON_PATH)) #! Placeholder

        #TODO STYLE: Font stuff should be here

        main_layout = QVBoxLayout()
        self.setLayout(main_layout)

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
        self.add_widget_to_layout(
            layout=digits_layout,
            widgets=[
                self.hours_field,
                self.colon,
                self.minutes_field,
                self.colon2,
                self.seconds_field,
            ]
        )
        
        #* Sets a regular expression for all three fields (hours, minutes, seconds)
        self.set_regex()

        buttons_layout = QHBoxLayout()
        self.add_widget_to_layout(
            layout=buttons_layout,
            widgets=[
                self.cancel_btn,
                self.start_and_pause_btn,
            ]
        )

        options_layout = QVBoxLayout()

        end_sound_layout = QHBoxLayout()
        self.end_sound_check.setText("End of timer sound")
        self.end_sound_options.addItems(["x", "y", "z"])
        self.add_widget_to_layout(
            layout=end_sound_layout,
            widgets=[
                self.end_sound_check,
                self.end_sound_options,
            ]
        )

        warning_layout = QHBoxLayout()
        self.warning_bfr_end_check.setText("Warning notif before end of timer")
        self.warning_bfr_end_options.addItems(["5min", "10min", "20min"])
        self.add_widget_to_layout(
            layout=warning_layout,
            widgets=[
                self.warning_bfr_end_check,
                self.warning_bfr_end_options,
            ]
        )

        background_noise_layout = QHBoxLayout()
        self.background_noise_check.setText("Background noise")
        self.background_noise_options.addItems(["x", "y", "z"])
        self.add_widget_to_layout(
            layout=background_noise_layout,
            widgets=[
                self.background_noise_check,
                self.background_noise_options,
            ]
        )

        #* Adds all three optional settings into one layout/container.
        self.add_layout_to_layout(
            parent_layout=options_layout,
            child_layouts=[
                end_sound_layout,
                warning_layout,
                background_noise_layout,
            ]
        )

        #* Adds everything into their respective places
        self.add_layout_to_layout(
            parent_layout=main_layout,
            child_layouts=[
                digits_layout,
                buttons_layout,
                options_layout,
            ]
        )

        self.cancel_btn.setDisabled(True)
        self.end_sound_check.setChecked(True)

        #TODO STYLE: The start button should not be disabled like cancel, but only with lower opacity.

        self.start_and_pause_btn.clicked.connect(self.start_timer)
        self.cancel_btn.clicked.connect(self.clear_timer)

        self.timer.timeout.connect(self.update_display_time)


  
    @staticmethod
    def add_widget_to_layout(
        layout: QVBoxLayout | QHBoxLayout,
        widgets: list[QPushButton | QCheckBox | QComboBox]
    ) -> None:
        for widget in widgets:
            layout.addWidget(widget)


    @staticmethod
    def add_layout_to_layout(
        parent_layout: QVBoxLayout | QHBoxLayout,
        child_layouts: list[QVBoxLayout | QHBoxLayout]
    ) -> None:
        for layout in child_layouts:
            parent_layout.addLayout(layout)


    @staticmethod
    def clear_all_fields(fields: list[QLineEdit]) -> None:
        for field in fields:
            field.clear()


    @staticmethod
    def make_fields_read_only(fields: list[QLineEdit], bool=True) -> None:
        for field in fields:
            field.setReadOnly(bool)


    def pause_timer(self) -> None:
        self.timer.stop()
        #TODO STYLE: Make opacity of digits low
        self.start_and_pause_btn.setText(">>>") #! TEMP


    def start_timer(self): 
        if self.timer.isActive():
            self.pause_timer()
            return

        #* isValid() returns false if the time is null/empty or invalid (invalid format is handled by the regex anyway).
        if not self.time.isValid():
            h, m, s = (int(field.text() or 0) for field in self.digits_fields)
            tm = QTime(h, m, s)
            if not tm.isValid() or tm == QTime(0, 0, 0):
                #TODO STYLE: Subtle red highlight on the digits fields line
                return
            self.time = tm
        
        self.timer.start()
        self.make_fields_read_only(fields=self.digits_fields, bool=True)
        self.start_and_pause_btn.setText("||") #! TEMP
        self.cancel_btn.setEnabled(True)
        


    def clear_timer(self):
        self.timer.stop()
        self.time = QTime()
        self.clear_all_fields(fields=self.digits_fields)
        self.make_fields_read_only(fields=self.digits_fields, bool=False)
        self.start_and_pause_btn.setText(">>>") #! TEMP
        self.cancel_btn.setDisabled(True)


    def update_display_time(self):
        self.time = self.time.addSecs(-1)
        digits = [self.time.hour(), self.time.minute(), self.time.second()] 
        self.hours_field.setText(str(digits[0]) if self.time.hour() >=10 else f"0{digits[0]}")
        self.minutes_field.setText(str(digits[1]) if self.time.minute() >= 10 else f"0{digits[1]}")
        self.seconds_field.setText(str(digits[2]) if self.time.second() >= 10 else f"0{digits[2]}")

        # IF END OF TIMER
        if self.time == QTime(0, 0, 0):
            self.clear_timer()
            print("ENDED")
            #TODO AUDIO: Alarm sound
            return


    def set_regex(self):
        regex_hour = QRegularExpression(r"^([01]?[0-9]|2[0-3])?$")
        regex_min_sec = QRegularExpression(r"^([0-5]?[0-9]?)$")
        self.hours_field.setValidator(QRegularExpressionValidator(regex_hour))
        self.minutes_field.setValidator(QRegularExpressionValidator(regex_min_sec))
        self.seconds_field.setValidator(QRegularExpressionValidator(regex_min_sec))        



def main():
    app = QApplication(sys.argv)
    timer_app = TimerApp()
    timer_app.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

