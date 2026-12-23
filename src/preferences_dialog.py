import helpers
from preferences import Preferences
from dialogs import (
    FramelessDialog, ChooseAlarmSoundDialog, ChooseBackgroundSoundDialog, ResetToDefaultConfirmationDialog, AboutDialog
    )
from switch import Switch
from minutes_box import MinutesBox
from underline import Underline
from time_entry import ENTER_KEYS, TimeEdit, to_time_text
from style import SWITCH_COLORS
from config import (
    DEFAULT_PREFERENCES, WARNING_OPTIONS, CUSTOM_WARNING, CUSTOM_WARNING_MIN, CUSTOM_WARNING_MAX,
    NO_SOUND, PRESET_SLOTS, preset_time_key, preset_label_key
    )

from PyQt6.QtCore import QCoreApplication, pyqtSignal, Qt
from PyQt6.QtWidgets import QWidget, QLineEdit, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QComboBox, QStyledItemDelegate


PREFERENCES_MIN_WIDTH = 576
SIDE_MARGIN = 28
#* Rows sit closer to each other than to the next category
ROW_SPACING = 13
CATEGORY_SPACING = 28
TITLE_WEIGHT = 700
#* Narrow enough for the indented preset row to end flush with the switches
PREF_FIELD_WIDTH = 160
PRESET_SLOT_SIDE_GAP = 1
CUSTOM_WARNING_BOX_WIDTH = 64
#* What the stylesheet puts around a combo box's text: padding, border and arrow
COMBO_SIDES_WIDTH = 46
SUB_OPTION_INDENT = 20
ICON_SPACING = 2


class PreferencesDialog(FramelessDialog):
    background_dialog_closed = pyqtSignal()
    #* True once it opens, False once it closes
    alarm_dialog_toggled = pyqtSignal(bool)

    def __init__(self, parent: QWidget, prefs: Preferences):
        super().__init__(parent, prefs, with_shadow=True)

        self.switches: dict[str, Switch] = {}
        self.combos: dict[str, QComboBox] = {}

        self.close_to_tray_switch = self.make_switch(key="close_to_tray")
        self.minimize_on_start_switch = self.make_switch(key="minimize_on_start")
        self.show_maximize_btn_switch = self.make_switch(key="show_maximize_btn")

        self.show_presets_switch = self.make_switch(key="show_presets")
        self.preset_time_fields: dict[int, TimeEdit] = {n: self.make_preset_time_field(n) for n in PRESET_SLOTS}
        self.preset_time_labels: dict[int, QLineEdit] = {n: self.make_preset_label_field(n) for n in PRESET_SLOTS}
        #* Dimmed and read-only while presets are off
        self.preset_fields_row = self.make_preset_fields_row()
        self.preset_fields_dim = helpers.make_dim_effect(self.preset_fields_row)

        self.warning_bfr_end = self.make_combo_box(key="warning_bfr_end", options=WARNING_OPTIONS)
        self.custom_warning_box = MinutesBox(CUSTOM_WARNING_MIN, CUSTOM_WARNING_MAX, width=CUSTOM_WARNING_BOX_WIDTH)
        self.custom_warning_box.valueChanged.connect(lambda value: self.prefs.set(key="custom_warning_min", value=value))
        #: Short for minutes, shown after a number
        self.custom_warning_unit = QLabel(self.tr("min"))
        self.custom_warning_unit.setObjectName("pref-label")
        #* The row is dimmed unless "Custom" is picked, with these two hidden. They still take up
        #* their space, so the rows below don't move
        for widget in (self.custom_warning_box, self.custom_warning_unit):
            policy = widget.sizePolicy()
            policy.setRetainSizeWhenHidden(True)
            widget.setSizePolicy(policy)
        self.custom_warning_row = QWidget()
        self.custom_warning_dim = helpers.make_dim_effect(self.custom_warning_row)

        self.change_alarm_btn = self.make_action_button()
        self.background_noise_btn = self.make_action_button()
        self.refresh_change_alarm_btn()

        self.play_only_when_timer_on = self.make_switch(key="play_only_when_timer_on")
        #* Only matters with a background noise picked; dimmed and locked while it's "None"
        self.play_only_row = QWidget()
        self.play_only_dim = helpers.make_dim_effect(self.play_only_row)

        self.reset_prefs_btn = self.make_action_button(self.tr("Restore defaults"))
        self.about_btn = self.make_action_button(self.tr("About"))

        self.alarm_sound_dialog = ChooseAlarmSoundDialog(self, prefs)
        self.background_sound_dialog = ChooseBackgroundSoundDialog(self, prefs)
        self.reset_preferences_dialog = ResetToDefaultConfirmationDialog(self, prefs)
        self.about_dialog = AboutDialog(self, prefs)

        self.change_alarm_btn.clicked.connect(self.alarm_sound_dialog.exec)
        self.background_noise_btn.clicked.connect(self.background_sound_dialog.exec)
        self.reset_prefs_btn.clicked.connect(self.reset_preferences_dialog.exec)
        self.about_btn.clicked.connect(self.about_dialog.open)
        self.background_sound_dialog.finished.connect(lambda _result: self.background_dialog_closed.emit())
        self.alarm_sound_dialog.opened.connect(lambda: self.alarm_dialog_toggled.emit(True))
        self.alarm_sound_dialog.finished.connect(lambda _result: self.alarm_dialog_toggled.emit(False))

        self.prefs.reset_signal.connect(self.refresh_controls)
        self.finished.connect(lambda _result: self.leave_field())

        self.initUI()


    def initUI(self) -> None:
        body_layout = QVBoxLayout()
        body_layout.setContentsMargins(SIDE_MARGIN, 4, SIDE_MARGIN, SIDE_MARGIN)
        body_layout.setSpacing(ROW_SPACING)

        #: Title of the preferences about the app's window
        body_layout.addWidget(self.make_title(self.tr("Window")))
        body_layout.addLayout(self.row(self.tr("Minimize to tray when closed"), None, self.close_to_tray_switch))
        body_layout.addLayout(self.row(self.tr("Automatically minimize when the timer starts or resumes"), None, self.minimize_on_start_switch))
        body_layout.addLayout(self.row(self.tr("Show maximize window button"), None, self.show_maximize_btn_switch))

        self.add_category_gap(body_layout)
        body_layout.addWidget(self.make_title(self.tr("Timer")))
        body_layout.addLayout(self.row(self.tr("Show preset times"), None, self.show_presets_switch))
        body_layout.addWidget(self.preset_fields_row)
        body_layout.addLayout(self.row(
            self.tr("Notify before the timer ends"),
            self.make_info_icon(self.tr("Sends a notification with a sound this long before the timer ends")),
            self.warning_bfr_end,
        ))
        #* Indented under the combo box whose "Custom" item it belongs to
        custom_warning_layout = self.row(
            #: How long before the timer ends to notify
            self.tr("Custom time"),
            self.make_info_icon(
                self.tr("In minutes, from {} up to {} (23h59min)").format(CUSTOM_WARNING_MIN, CUSTOM_WARNING_MAX)),
            self.custom_warning_box, self.custom_warning_unit,
            indent=SUB_OPTION_INDENT,
        )
        custom_warning_layout.setContentsMargins(0, 0, 0, 0)
        self.custom_warning_row.setLayout(custom_warning_layout)
        body_layout.addWidget(self.custom_warning_row)

        self.add_category_gap(body_layout)
        body_layout.addWidget(self.make_title(self.tr("Sound")))
        body_layout.addLayout(self.row(self.tr("Alarm sound"), None, self.change_alarm_btn))
        body_layout.addLayout(self.row(self.tr("Background sound"), None, self.background_noise_btn))
        #* Indented under Background sound, the option it belongs to
        play_only_layout = self.row(
            #: About the background sound
            self.tr("Only play while the timer is running"),
            self.make_info_icon(
                self.tr("Pauses along with the timer. Turn it off to keep the sound playing while Span is open")),
            self.play_only_when_timer_on,
            indent=SUB_OPTION_INDENT,
        )
        play_only_layout.setContentsMargins(0, 0, 0, 0)
        self.play_only_row.setLayout(play_only_layout)
        body_layout.addWidget(self.play_only_row)

        self.add_category_gap(body_layout)
        body_layout.addWidget(self.make_title(self.tr("General")))
        #* One per line, starting where the rows above do
        for button in (self.reset_prefs_btn, self.about_btn):
            body_layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignLeft)

        self.main_layout.addLayout(body_layout)
        self.refresh_custom_warning_controls()
        self.refresh_background_noise_controls()
        self.fit_to_content(min_width=PREFERENCES_MIN_WIDTH)

    #> ――――――――――――――― LEAVING A FIELD ―――――――――――――――

    #* Which also saves it. Qt would keep the focus until something else takes it, and
    #* give it back when the dialog opens again
    def leave_field(self) -> None:
        if self.focusWidget():
            self.focusWidget().clearFocus()


    #* Enter in a text field reaches the dialog, which would click its first button.
    #* A focused button handles its own Enter, so that one never gets here
    def keyPressEvent(self, event) -> None:
        if event.key() in ENTER_KEYS:
            self.leave_field()
        else:
            super().keyPressEvent(event)


    #* Only clicks on an empty spot get here
    def mousePressEvent(self, event) -> None:
        self.leave_field()
        super().mousePressEvent(event)

    #> ――――――――――――――― LAYOUT AND WIDGET FACTORIES ―――――――――――――――

    @staticmethod
    def make_title(text: str) -> QLabel:
        title = QLabel(text)
        title.setObjectName("pref-title")
        helpers.set_font_weight(title, TITLE_WEIGHT)
        return title


    #* On top of the spacing the layout already puts between two rows
    @staticmethod
    def add_category_gap(layout: QVBoxLayout) -> None:
        layout.addSpacing(CATEGORY_SPACING - ROW_SPACING)


    @staticmethod
    def row(text: str | None, icon: QLabel | None, *widgets: QWidget, indent: int = 0) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.addSpacing(indent)
        if text:
            label = QLabel(text)
            label.setObjectName("pref-label")
            #* The info icon sits closer to its text than the row's usual spacing
            text_and_icon = QHBoxLayout()
            text_and_icon.setSpacing(ICON_SPACING)
            text_and_icon.addWidget(label)
            if icon:
                text_and_icon.addWidget(icon)
            layout.addLayout(text_and_icon)
        layout.addStretch()
        for widget in widgets:
            layout.addWidget(widget)
        return layout


    #* Indented under its switch, like the play-only option under Background sound
    def make_preset_fields_row(self) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(SUB_OPTION_INDENT, 0, 0, 0)
        layout.setSpacing(10)
        for n in PRESET_SLOTS:
            column = QVBoxLayout()
            column.setSpacing(6)
            column.addWidget(self.preset_time_fields[n])
            column.addWidget(self.preset_time_labels[n])
            layout.addLayout(column)
        layout.addStretch()
        return row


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


    def make_switch(self, key: str) -> Switch:
        switch = Switch(checked=self.prefs.get(key=key), **SWITCH_COLORS)
        switch.toggled.connect(lambda checked: self.prefs.set(key=key, value=checked))
        self.switches[key] = switch
        return switch


    def make_combo_box(self, key: str, options: dict) -> QComboBox:
        combo = QComboBox()
        combo.setCursor(Qt.CursorShape.PointingHandCursor)
        #* The default list delegate draws items like a menu and ignores the stylesheet's ::item rules
        combo.setItemDelegate(QStyledItemDelegate(combo))
        #* The list opens in a window of its own, square and opaque: it would show behind the rounded corners
        popup = combo.view().window()
        popup.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        popup.setWindowFlag(Qt.WindowType.NoDropShadowWindowHint)
        popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        #* e.g. label="5 min" and value=5
        for label, value in options.items():
            combo.addItem(QCoreApplication.translate("WarningOptions", label), value)
        #* Fits the longest option in any language. The stylesheet has a minimum, enough for English
        combo.ensurePolished()
        longest = max(combo.fontMetrics().horizontalAdvance(combo.itemText(i)) for i in range(combo.count()))
        combo.setFixedWidth(longest + COMBO_SIDES_WIDTH)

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
        field.setFixedWidth(PREF_FIELD_WIDTH)
        field.setAlignment(Qt.AlignmentFlag.AlignCenter)
        Underline(field) #* The field keeps it, as its parent
        return field

    #> ――――――――――――――― PRESET TIMES ―――――――――――――――

    #* Typed into like the timer page's clock: digits slide in from the right, colons stay put
    def make_preset_time_field(self, n: int) -> TimeEdit:
        field = TimeEdit(self.prefs.get(key=preset_time_key(n)), width=PREF_FIELD_WIDTH, slot_side_gap=PRESET_SLOT_SIDE_GAP)
        field.committed.connect(lambda: self.save_preset_time(n))
        #* Its Enter never reaches the dialog
        field.entry.submitted.connect(self.leave_field)
        return field


    #* Called on Enter and when focus leaves the field. Overflow typed in is normalized
    #* (00:00:90 -> 00:01:30); an emptied field goes back to the saved time
    def save_preset_time(self, n: int) -> None:
        key = preset_time_key(n)
        field = self.preset_time_fields[n]
        seconds = field.seconds()
        time = to_time_text(seconds) if seconds else self.prefs.get(key=key)
        field.setText(time)
        self.prefs.set(key=key, value=time)


    def make_preset_label_field(self, n: int) -> QLineEdit:
        field = self.make_pref_field(helpers.preset_label(self.prefs, n))
        field.editingFinished.connect(lambda: self.save_preset_label(n))
        return field


    #* Puts the stripped text back in the field, so stray whitespace never lingers.
    #* A default label is saved in English, so it still follows the system's language
    def save_preset_label(self, n: int) -> None:
        field = self.preset_time_labels[n]
        label = field.text().strip()
        field.setText(label)
        field.setCursorPosition(0)
        key = preset_label_key(n)
        if label == helpers.default_preset_label(n):
            label = DEFAULT_PREFERENCES[key]
        self.prefs.set(key=key, value=label)


    def set_presets_editable(self, editable: bool) -> None:
        for field in (*self.preset_time_fields.values(), *self.preset_time_labels.values()):
            field.setReadOnly(not editable)
        self.preset_fields_dim.setEnabled(not editable)

    #> ――――――――――――――― REFRESHING FROM SAVED PREFERENCES ―――――――――――――――

    def disable_tray_switch(self, reason: str) -> None:
        self.close_to_tray_switch.setEnabled(False)
        self.close_to_tray_switch.setToolTip(reason)


    def refresh_controls(self) -> None:
        for key, switch in self.switches.items():
            switch.setChecked(self.prefs.get(key=key))

        for key, combo in self.combos.items():
            self.select_combo_value(combo, key)

        for n in PRESET_SLOTS:
            self.preset_time_fields[n].setText(self.prefs.get(key=preset_time_key(n)))
            self.preset_time_labels[n].setText(helpers.preset_label(self.prefs, n))
            self.preset_time_labels[n].setCursorPosition(0)
        self.refresh_custom_warning_controls()
        self.refresh_change_alarm_btn()
        self.refresh_background_noise_controls()
        for dialog in (self.alarm_sound_dialog, self.background_sound_dialog):
            dialog.volume_slider.setValue(self.prefs.get(key=dialog.volume_key))


    def refresh_change_alarm_btn(self) -> None:
        self.change_alarm_btn.setText(helpers.sound_label(self.prefs.get(key="alarm_sound")))


    #* The box keeps its value while something else is picked
    def refresh_custom_warning_controls(self) -> None:
        is_custom = self.prefs.get(key="warning_bfr_end") == CUSTOM_WARNING
        self.custom_warning_box.setValue(self.prefs.get(key="custom_warning_min"))
        self.custom_warning_box.setVisible(is_custom)
        self.custom_warning_unit.setVisible(is_custom)
        self.custom_warning_dim.setEnabled(not is_custom)


    def refresh_background_noise_controls(self) -> None:
        noise = self.prefs.get(key="background_noise")
        self.background_noise_btn.setText(helpers.sound_label(noise))
        #* Like the preset fields while presets are off: the switch keeps its value, it just can't be
        #* changed. The effect is only switched on while dimmed, so at rest the row renders directly
        has_noise = noise != NO_SOUND
        self.play_only_when_timer_on.setEnabled(has_noise)
        self.play_only_dim.setEnabled(not has_noise)
