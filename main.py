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


#* IF ALL INPUT FIELDS ARE EMPTY
#* THEN START BUTTON SHOULD NOT BE CLICKABLE

#* BY DEFAULT CANCEL BUTTON SHOULD BE NOT BE CLICKABLE
#* EVEN IF THERE IS TEXT, ONLY ALLOWED WHEN THE TIMER IS RUNNING


class TimerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.hours_field = QLineEdit(self)
        self.minutes_field = QLineEdit(self)
        self.seconds_field = QLineEdit(self)

        self.colon = QLabel(self)
        self.colon2 = QLabel(self)

        self.time = QTime(0, 0, 0)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)

        self.end_sound_check = QCheckBox(self)
        self.end_sound_options = QComboBox(self)

        self.warning_bfr_end_check = QCheckBox(self)
        self.warning_bfr_end_options = QComboBox(self)

        self.background_noise_check = QCheckBox(self)
        self.background_noise_options = QComboBox(self)

        self.start_and_pause_btn = QPushButton(self)
        self.cancel_btn = QPushButton(self)

        self.initUI()






    def initUI(self):

        self.setWindowTitle("[TIMER]") #! Placeholder
        self.setWindowIcon(QIcon(ICON_PATH)) #! Placeholder

        #TODO: FONT SHOULD BE HERE STUFF

        main_layout = QVBoxLayout()
        self.setLayout(main_layout)

        self.start_and_pause_btn.setIcon(QIcon(ICON_PATH)) #! Placeholder
        self.cancel_btn.setIcon(QIcon(ICON_PATH)) #! Placeholder
        self.start_and_pause_btn.setText(">") #! Temp
        self.cancel_btn.setText("x") #! Temp

        self.hours_field.setPlaceholderText("00")
        self.minutes_field.setPlaceholderText("00")
        self.seconds_field.setPlaceholderText("00")
        self.colon.setText(":")
        self.colon2.setText(":")

        digits_layout = QHBoxLayout()
        self.add_widget_to_layout(layout=digits_layout, widgets=[self.hours_field, self.colon, self.minutes_field, self.colon2, self.seconds_field])
        
        #* Sets a regular expression for all three fields (hours, minutes, seconds)
        self.set_regex()

        buttons_layout = QHBoxLayout()
        self.add_widget_to_layout(layout=buttons_layout, widgets=[self.cancel_btn, self.start_and_pause_btn])

        options_layout = QVBoxLayout()

        end_sound_layout = QHBoxLayout()
        self.end_sound_check.setText("End of timer sound")
        self.end_sound_options.addItems(["x", "y", "z"])
        self.add_widget_to_layout(layout=end_sound_layout, widgets=[self.end_sound_check, self.end_sound_options])

        warning_layout = QHBoxLayout()
        self.warning_bfr_end_check.setText("Warning notif before end of timer")
        self.warning_bfr_end_options.addItems(["5min", "10min", "20min"])
        self.add_widget_to_layout(layout=warning_layout, widgets=[self.warning_bfr_end_check, self.warning_bfr_end_options])

        background_noise_layout = QHBoxLayout()
        self.background_noise_check.setText("Background noise")
        self.background_noise_options.addItems(["x", "y", "z"])
        self.add_widget_to_layout(layout=background_noise_layout, widgets=[self.background_noise_check, self.background_noise_options])

        #* Adds all three optional settings into one layout/container.
        #* First they're added them this container, then the container is added to the main layout
        self.add_layout_to_layout(parent_layout=options_layout, child_layouts=[end_sound_layout, warning_layout, background_noise_layout])

        #* This puts everything into their respective places
        self.add_layout_to_layout(parent_layout=main_layout, child_layouts=[digits_layout, buttons_layout, options_layout])

        #TODO When initializing the UI, cancel should be deactivated
        # and the start button only with lower opacity. if clicked and there is nothing
        # then it highlights red the digits fields
        self.start_and_pause_btn.clicked.connect(self.start_timer)
        self.timer.timeout.connect(self.update_display_time)


  
    @staticmethod
    def add_widget_to_layout(layout: QVBoxLayout | QHBoxLayout, widgets: list[QPushButton | QCheckBox | QComboBox]):
        for widget in widgets:
            layout.addWidget(widget)


    @staticmethod
    def add_layout_to_layout(parent_layout: QVBoxLayout | QHBoxLayout, child_layouts: list[QVBoxLayout | QHBoxLayout]):
        for layout in child_layouts:
            parent_layout.addLayout(layout)


    def start_timer(self):
        #TODO Check if null
        h, m, s = (int(field.text()) if field.text() else 0 for field in (self.hours_field, self.minutes_field, self.seconds_field))
        self.time.setHMS(h, m, s)
        self.timer.start()

        self.start_and_pause_btn.setText("||") #! TEMP

        

    def update_display_time(self):
        self.time = self.time.addSecs(-1)
        digits = [self.time.hour(), self.time.minute(), self.time.second()] 
        self.hours_field.setText(str(digits[0]))
        self.minutes_field.setText(str(digits[1]))
        self.seconds_field.setText(str(digits[2]))
  


    def set_regex(self):
        regex_hour = QRegularExpression(r"^(0[0-9]|1[0-9]|2[0-3])$")
        regex_min_sec = QRegularExpression(r"^(0[0-9]|1[0-9]|2[0-9]|3[0-9]|4[0-9]|5[0-9]|)$")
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

