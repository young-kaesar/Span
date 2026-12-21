from datetime import datetime

from config import ICONS

from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QTimer, pyqtSignal, Qt, QSize
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QLabel


class AlarmPage(QWidget):
    repeat_btn_signal = pyqtSignal()
    stop_btn_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        #* Ticks a live clock of the current time while the alarm is ringing
        self.alarm_page_timer = QTimer(self)
        self.alarm_page_timer.setInterval(1000)

        self.current_time_txt = QLabel("Current time", self)
        self.current_time_value = QLabel(self)

        self.repeat_btn = self.make_alarm_button("Repeat", "restart_btn", "btn-repeat")
        self.stop_btn = self.make_alarm_button("Stop", "stop_btn", "btn-stop")

        self.initUI()


    def initUI(self) -> None:
        alarm_page_main_layout = QVBoxLayout(self)
        #* The bottom margin and the spacing keep the buttons off the edges at the minimum window size
        alarm_page_main_layout.setContentsMargins(0, 0, 0, 28)
        alarm_page_main_layout.setSpacing(0)

        self.current_time_txt.setObjectName("alarm-clock-label")
        self.current_time_value.setObjectName("alarm-clock-value")
        self.current_time_txt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.current_time_value.setAlignment(Qt.AlignmentFlag.AlignCenter)

        current_time_layout = QVBoxLayout()
        current_time_layout.setSpacing(4)
        current_time_layout.addWidget(self.current_time_txt)
        current_time_layout.addWidget(self.current_time_value)

        alarm_buttons_layout = QVBoxLayout()
        alarm_buttons_layout.setSpacing(18)
        alarm_buttons_layout.addStretch()
        alarm_buttons_layout.addWidget(self.repeat_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        alarm_buttons_layout.addWidget(self.stop_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        alarm_buttons_layout.addStretch()

        alarm_page_main_layout.addStretch(1)
        alarm_page_main_layout.addLayout(current_time_layout)
        alarm_page_main_layout.addSpacing(12)
        alarm_page_main_layout.addStretch(2)
        alarm_page_main_layout.addLayout(alarm_buttons_layout)
        alarm_page_main_layout.addStretch(3)

        self.alarm_page_timer.timeout.connect(self.set_current_time)
        self.repeat_btn.clicked.connect(self.repeat_btn_signal)
        self.stop_btn.clicked.connect(self.stop_btn_signal)


    def make_alarm_button(self, text: str, icon_key: str, object_name: str) -> QPushButton:
        button = QPushButton(text, self)
        button.setIcon(QIcon(str(ICONS[icon_key])))
        button.setIconSize(QSize(24, 24))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setObjectName(object_name)
        button.setFixedSize(240, 84)
        return button


    def start_current_time_clock(self) -> None:
        self.set_current_time()
        self.alarm_page_timer.start()


    def stop_current_time_clock(self) -> None:
        self.alarm_page_timer.stop()


    def set_current_time(self) -> None:
        self.current_time_value.setText(datetime.now().strftime("%H:%M"))
