import helpers
from preferences import Preferences
from title_bars import PreferencesPageTitleBar
from dialogs import ChooseAlarmSoundDialog, ChooseBackgroundSoundDialog, ResetToDefaultConfirmationDialog
from style import SWITCH_COLORS
from config import (
    PRESET_TIME_TYPING_REGEX, WARNING_OPTIONS, ALARM_SOUNDS, BACKGROUND_SOUNDS, NO_SOUND,
    PRESET_SLOTS, preset_time_key, preset_label_key
    )

from PyQt6_SwitchControl import SwitchControl
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtCore import QRegularExpression, pyqtSignal, Qt, QEasingCurve
from PyQt6.QtWidgets import QWidget, QLineEdit, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QComboBox


class PresetTimeValidator(QRegularExpressionValidator):
    def __init__(self, fallback):
        super().__init__(QRegularExpression(PRESET_TIME_TYPING_REGEX))
        self.fallback = fallback


    def fixup(self, text: str) -> str:
        return helpers.normalize_time(text) or self.fallback()


class PreferencesPage(QWidget):
    go_back_signal = pyqtSignal()
    background_dialog_closed = pyqtSignal()

    def __init__(self, prefs: Preferences):
        super().__init__()
        self.prefs = prefs
        self.preferences_title_bar = PreferencesPageTitleBar()

        self.switches: dict[str, SwitchControl] = {}
        self.combos: dict[str, QComboBox] = {}

        self.close_to_tray_switch = self.make_switch(key="close_to_tray")

        self.show_presets_switch = self.make_switch(key="show_presets")
        self.preset_time_fields: dict[int, QLineEdit] = {n: self.make_preset_time_field(n) for n in PRESET_SLOTS}
        self.preset_time_labels: dict[int, QLineEdit] = {n: self.make_preset_label_field(n) for n in PRESET_SLOTS}

        self.warning_bfr_end = self.make_combo_box(key="warning_bfr_end", options=WARNING_OPTIONS)

        self.change_alarm_btn = self.make_action_button()
        self.background_noise_btn = self.make_action_button()
        self.refresh_change_alarm_btn()
        self.refresh_background_noise_btn()

        self.play_only_when_timer_on = self.make_switch(key="play_only_when_timer_on")

        self.reset_prefs_btn = self.make_action_button("Reset to Default")

        self.alarm_sound_dialog = ChooseAlarmSoundDialog(self, prefs)
        self.background_sound_dialog = ChooseBackgroundSoundDialog(self, prefs)
        self.reset_preferences_dialog = ResetToDefaultConfirmationDialog(self, prefs)

        self.change_alarm_btn.clicked.connect(self.alarm_sound_dialog.exec)
        self.background_noise_btn.clicked.connect(self.background_sound_dialog.exec)
        self.reset_prefs_btn.clicked.connect(self.reset_preferences_dialog.exec)
        self.background_sound_dialog.finished.connect(lambda _result: self.background_dialog_closed.emit())

        self.preferences_title_bar.back_signal.connect(self.go_back_signal)
        self.prefs.reset_signal.connect(self.refresh_controls)

        self.initUI()


    def initUI(self) -> None:
        preferences_page_layout = QVBoxLayout(self)
        preferences_page_layout.setContentsMargins(0, 0, 0, 0)
        preferences_page_layout.setSpacing(0)
        preferences_page_layout.addWidget(self.preferences_title_bar)

        body_layout = QVBoxLayout()
        body_layout.setContentsMargins(24, 16, 24, 24)
        body_layout.setSpacing(16)
        body_layout.addLayout(self.row("When clicking the close button, minimize to tray", None, self.close_to_tray_switch))
        body_layout.addLayout(self.row("Add preset times to timer page", None, self.show_presets_switch))
        body_layout.addLayout(self.preset_row())
        body_layout.addLayout(self.row("Warning before end", self.make_info_icon("test 123"), self.warning_bfr_end))
        body_layout.addLayout(self.row("Alarm sound", None, self.change_alarm_btn))
        body_layout.addLayout(self.row("Background Noise", None, self.background_noise_btn))
        body_layout.addLayout(self.row(
            "Only play background noise as the timer is active", self.make_info_icon("test 456"), self.play_only_when_timer_on
        ))
        body_layout.addStretch()

        reset_row = QHBoxLayout()
        reset_row.addStretch()
        reset_row.addWidget(self.reset_prefs_btn)
        reset_row.addStretch()
        body_layout.addLayout(reset_row)

        preferences_page_layout.addLayout(body_layout)

    #> ――――――――――――――― LAYOUT AND WIDGET FACTORIES ―――――――――――――――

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


    def preset_row(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(10)
        for n in PRESET_SLOTS:
            column = QVBoxLayout()
            column.setSpacing(6)
            column.addWidget(self.preset_time_fields[n])
            column.addWidget(self.preset_time_labels[n])
            layout.addLayout(column)
        layout.addStretch()
        return layout


    def make_info_icon(self, tooltip: str) -> QLabel:
        icon = QLabel(self)
        icon.setPixmap(helpers.icon_pixmap("info", width=20))
        icon.setToolTip(tooltip)
        icon.setObjectName("tooltip-icon")
        return icon


    def make_action_button(self, text: str = "") -> QPushButton:
        button = QPushButton(text, self)
        button.setObjectName("btn-action")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button


    def make_switch(self, key: str) -> SwitchControl:
        switch = SwitchControl(
            checked=self.prefs.get(key=key),
            **SWITCH_COLORS,
            animation_curve=QEasingCurve.Type.InOutCubic,
            animation_duration=300,
        )
        switch.toggled.connect(lambda checked: self.prefs.set(key=key, value=checked))
        self.switches[key] = switch
        return switch


    def make_combo_box(self, key: str, options: dict) -> QComboBox:
        combo = QComboBox()
        combo.setCursor(Qt.CursorShape.PointingHandCursor)
        combo.setFixedWidth(65)

        #* e.g. label="5 min" and value=5
        for label, value in options.items():
            combo.addItem(label, value)

        self.select_combo_value(combo, key)
        combo.activated.connect(lambda index: self.prefs.set(key=key, value=combo.itemData(index)))
        self.combos[key] = combo
        return combo


    def select_combo_value(self, combo: QComboBox, key: str) -> None:
        #* findData returns -1 when not found, so fall back to the first item
        combo.setCurrentIndex(max(combo.findData(self.prefs.get(key=key)), 0))


    def make_pref_field(self, text: str) -> QLineEdit:
        field = QLineEdit(text)
        field.setObjectName("pref-field")
        field.setFixedWidth(150)
        field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return field

    #> ――――――――――――――― PRESET TIMES ―――――――――――――――

    def make_preset_time_field(self, n: int) -> QLineEdit:
        key = preset_time_key(n)
        field = self.make_pref_field(self.prefs.get(key=key))
        field.setPlaceholderText("00:00:00")
        field.setValidator(PresetTimeValidator(fallback=lambda: self.prefs.get(key=key)))
        field.editingFinished.connect(lambda: self.save_preset_time(n))
        return field


    #* Whenever one of the preset time fields is edited, this is called to save the settings
    def save_preset_time(self, n: int) -> None:
        key = preset_time_key(n)
        field = self.preset_time_fields[n]
        #* This helps lazy editing like "3: 30" to become "03:30:00"
        time = helpers.normalize_time(text=field.text()) or self.prefs.get(key=key)
        field.setText(time)
        self.prefs.set(key=key, value=time)


    def make_preset_label_field(self, n: int) -> QLineEdit:
        field = self.make_pref_field(self.prefs.get(key=preset_label_key(n)))
        field.editingFinished.connect(lambda: self.save_preset_label(n))
        return field


    #* Puts the stripped text back in the field, so stray whitespace never lingers
    def save_preset_label(self, n: int) -> None:
        field = self.preset_time_labels[n]
        label = field.text().strip()
        field.setText(label)
        field.setCursorPosition(0)
        self.prefs.set(key=preset_label_key(n), value=label)


    def set_presets_editable(self, editable: bool) -> None:
        for field in (*self.preset_time_fields.values(), *self.preset_time_labels.values()):
            field.setReadOnly(not editable)
            #* [readOnly="true"/"false"] QSS rules only re-evaluate after a re-polish;
            #* this is what makes the gray <-> white swap dynamic
            helpers.refresh_style(field)

    #> ――――――――――――――― REFRESHING FROM SAVED PREFERENCES ―――――――――――――――

    def disable_tray_switch(self, reason: str) -> None:
        self.close_to_tray_switch.setEnabled(False)
        self.close_to_tray_switch.setToolTip(reason)


    def refresh_controls(self) -> None:
        for key, switch in self.switches.items():
            wanted: bool = self.prefs.get(key=key)
            if switch.isChecked() != wanted:
                switch.start_animation(wanted)

        for key, combo in self.combos.items():
            self.select_combo_value(combo, key)

        for n in PRESET_SLOTS:
            self.preset_time_fields[n].setText(self.prefs.get(key=preset_time_key(n)))
            self.preset_time_labels[n].setText(self.prefs.get(key=preset_label_key(n)))
            self.preset_time_labels[n].setCursorPosition(0)
        self.refresh_change_alarm_btn()
        self.refresh_background_noise_btn()
        self.background_sound_dialog.volume_slider.setValue(self.prefs.get(key="user_volume"))


    def refresh_change_alarm_btn(self) -> None:
        self.change_alarm_btn.setText(helpers.sound_label(self.prefs.get(key="alarm_sound"), ALARM_SOUNDS, NO_SOUND))


    def refresh_background_noise_btn(self) -> None:
        self.background_noise_btn.setText(helpers.sound_label(self.prefs.get(key="background_noise"), BACKGROUND_SOUNDS, NO_SOUND))
