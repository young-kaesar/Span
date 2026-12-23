from datetime import datetime

from config import ICONS
from hover_glow import HoverGlow

from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QTimer, pyqtSignal, Qt, QSize
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel


#* Half of it is the buttons' border-radius in the stylesheet, which makes them circles
ALARM_BTN_SIZE = 76
#* The icon files have empty space around the drawing, which ends up about 30px wide
ALARM_ICON_SIZE = 44


class AlarmPage(QWidget):
    repeat_btn_signal = pyqtSignal()
    stop_btn_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        #* Ticks a live clock of the current time while the alarm is ringing
        self.alarm_page_timer = QTimer(self)
        self.alarm_page_timer.setInterval(1000)

        self.current_time_txt = QLabel(self.tr("Current time"), self)
        self.current_time_value = QLabel(self)

        #: Starts the same timer again
        self.repeat_btn = self.make_alarm_button(self.tr("Repeat"), "restart_btn")
        #: Stops the alarm
        self.stop_btn = self.make_alarm_button(self.tr("Stop"), "stop_btn")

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

        alarm_buttons_layout = QHBoxLayout()
        alarm_buttons_layout.setSpacing(48)
        alarm_buttons_layout.addStretch()
        alarm_buttons_layout.addLayout(self.with_caption(self.repeat_btn))
        alarm_buttons_layout.addLayout(self.with_caption(self.stop_btn))
        alarm_buttons_layout.addStretch()

        alarm_page_main_layout.addStretch(4)
        alarm_page_main_layout.addLayout(current_time_layout)
        alarm_page_main_layout.addSpacing(12)
        alarm_page_main_layout.addStretch(3)
        alarm_page_main_layout.addLayout(alarm_buttons_layout)
        alarm_page_main_layout.addStretch(4)

        self.alarm_page_timer.timeout.connect(self.set_current_time)
        self.repeat_btn.clicked.connect(self.repeat_btn_signal)
        self.stop_btn.clicked.connect(self.stop_btn_signal)


    def make_alarm_button(self, name: str, icon_key: str) -> QPushButton:
        button = QPushButton(self)
        #* Only an icon inside, so screen readers get the name from here (the caption uses it too)
        button.setAccessibleName(name)
        button.setIcon(QIcon(str(ICONS[icon_key])))
        button.setIconSize(QSize(ALARM_ICON_SIZE, ALARM_ICON_SIZE))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setObjectName("btn-alarm")
        HoverGlow(button)
        #* After the glow, which fixes the button at the size its icon asks for
        button.setFixedSize(ALARM_BTN_SIZE, ALARM_BTN_SIZE)
        return button


    def with_caption(self, button: QPushButton) -> QVBoxLayout:
        caption = QLabel(button.accessibleName(), self)
        caption.setObjectName("alarm-btn-caption")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.addWidget(button, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(caption)
        return layout


    def start_current_time_clock(self) -> None:
        self.set_current_time()
        self.alarm_page_timer.start()


    def stop_current_time_clock(self) -> None:
        self.alarm_page_timer.stop()


    def set_current_time(self) -> None:
        self.current_time_value.setText(datetime.now().strftime("%H:%M"))
