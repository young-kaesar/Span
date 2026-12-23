import helpers
from preferences import Preferences
from notifier import send_notification
from alarm_audio import AlarmPlayer, NotificationSound, WAKE_OUTPUT_SECS
from background_audio import BackgroundPlayer
from hover_glow import HoverGlow
from preset_button import PresetButton
from time_entry import DigitSlot, TimeEntry, to_digits, total_seconds, MAX_SECONDS
from config import APP_ID, CUSTOM_WARNING, ICONS, PRESET_SLOTS, preset_time_key

from PyQt6.QtGui import QIcon, QShortcut, QKeySequence
from PyQt6.QtCore import QTime, QTimer, pyqtSignal, Qt, QSize, QPropertyAnimation, QEasingCurve
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QSystemTrayIcon, QGraphicsOpacityEffect, QGridLayout
    )


TICK_MS = 1000
MIDNIGHT = QTime(0, 0, 0)
PRESET_LABEL_MAX_CHARS = 20
#* Three of these, their gaps and the page margins add up to exactly the default window width (440px).
#* Any wider and switching presets on would widen the window, visibly shifting everything to the right
PRESET_BTN_SIZE = (124, 52)
PRESET_STRIP_HEIGHT = PRESET_BTN_SIZE[1] + 24
#* With presets switched off the clock sits this much above the middle. Exactly centered, the
#* buttons under it outweigh the empty space above; with presets on, they balance each other
PRESETS_OFF_LIFT = 12
#* With the 40px title bar this makes the window's minimum a 380x380 square (presets off)
MIN_HEIGHT = 340
#* The clock sits in the window's exact middle: what's above it (title bar, this margin, the preset strip)
#* and below it (the gap, the buttons) add up to the same height, and the spare height is split evenly.
#* A few px more above, as the digits' ink sits slightly above the middle of their slot
PAGE_TOP_MARGIN = 19
PAGE_BOTTOM_MARGIN = 0
PRESET_FADE_MS = 250
#* How long the digits stay red after start is pressed with no time set
EMPTY_WARNING_MS = 500
CLOCK_HEIGHT = 104
#* Room on each side of a slot's digits, and the colon's whole width: together they set the gaps
DIGIT_SIDE_GAP = 2
COLON_WIDTH = 22


class TimerPage(QWidget):
    alarm_signal = pyqtSignal()
    #* Every time the countdown gets going: a new one, or one resumed from a pause
    timer_started_signal = pyqtSignal()

    def __init__(self, prefs: Preferences, tray_icon: QSystemTrayIcon):
        super().__init__()
        self.prefs = prefs
        self.tray_icon = tray_icon

        self.time = QTime()
        self.timer = QTimer(self)
        #* One timer rather than a singleShot per press: pressing again restarts it instead of
        #* letting an earlier press end the warning early
        self.empty_warning = QTimer(self)
        self.empty_warning.setSingleShot(True)
        self.empty_warning.setInterval(EMPTY_WARNING_MS)
        self.empty_warning.timeout.connect(self.clear_field_error)
        self.timer.setInterval(TICK_MS)
        self.resume_ms = TICK_MS

        self.update_warning_bfr_end()
        self.notif_sound = NotificationSound()
        self.alarm_sound = AlarmPlayer(sound_key=self.prefs.get("alarm_sound"), prefs=prefs)
        self.background_noise = BackgroundPlayer(sound_key=self.prefs.get("background_noise"), prefs=prefs)
        self.background_noise_constantly_decision(only_with_timer=self.prefs.get(key="play_only_when_timer_on"))

        self.start_icon = QIcon(str(ICONS["start_btn"]))
        self.pause_icon = QIcon(str(ICONS["pause_btn"]))

        self.hours_field = DigitSlot(self, side_gap=DIGIT_SIDE_GAP)
        self.minutes_field = DigitSlot(self, side_gap=DIGIT_SIDE_GAP)
        self.seconds_field = DigitSlot(self, side_gap=DIGIT_SIDE_GAP)
        self.digits_fields = [self.hours_field, self.minutes_field, self.seconds_field]

        self.colon = QLabel(self)
        self.colon2 = QLabel(self)
        self.colon_opacities: list[QGraphicsOpacityEffect] = []
        self.digits_dimmed = False

        self.start_and_pause_btn = QPushButton(self)
        self.cancel_btn = QPushButton(self)

        #* The buttons live in a container widget so they can be shown/hidden as one. Its height stays
        #* reserved while hidden mid-countdown, so the clock doesn't move then (see refresh_preset_strip_height)
        self.preset_buttons_container = QWidget()
        self.presets_enabled = False
        #* Presets fade in and out. The effect is only switched on while fading: at rest it would
        #* needlessly render the buttons through an offscreen pixmap
        self.presets_opacity = QGraphicsOpacityEffect(self.preset_buttons_container)
        self.presets_opacity.setEnabled(False)
        self.preset_buttons_container.setGraphicsEffect(self.presets_opacity)
        self.presets_fade = QPropertyAnimation(self.presets_opacity, b"opacity", self)
        self.presets_fade.setDuration(PRESET_FADE_MS)
        self.presets_fade.setEasingCurve(QEasingCurve.Type.InOutQuad)
        #* A method, not a lambda: with a lambda, Python often crashed as a fade ended (tests on Wayland)
        self.presets_fade.finished.connect(self.settle_faded_presets)
        policy = self.preset_buttons_container.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        self.preset_buttons_container.setSizePolicy(policy)
        self.preset_buttons: dict[int, QPushButton] = {n: self.make_preset_button(n) for n in PRESET_SLOTS}
        self.refresh_preset_buttons()

        self.initUI()


    def initUI(self) -> None:
        timer_page_layout = QVBoxLayout(self)
        timer_page_layout.setContentsMargins(24, PAGE_TOP_MARGIN, 24, PAGE_BOTTOM_MARGIN)
        timer_page_layout.setSpacing(0)
        self.setMinimumHeight(MIN_HEIGHT)

        self.refresh_preset_strip_height()
        preset_buttons_layout = QHBoxLayout(self.preset_buttons_container)
        preset_buttons_layout.setContentsMargins(0, 8, 0, 16)
        preset_buttons_layout.setSpacing(10)
        preset_buttons_layout.addStretch()
        for button in self.preset_buttons.values():
            preset_buttons_layout.addWidget(button)
        preset_buttons_layout.addStretch()

        for field in self.digits_fields:
            field.setObjectName("digits-field")
            field.setFixedHeight(CLOCK_HEIGHT)
            field.fit_width()
            field.textChanged.connect(self.update_clear_btn_state)

        colon_pixmap = helpers.icon_pixmap("colon", width=52)
        for colon in (self.colon, self.colon2):
            colon.setPixmap(colon_pixmap)
            colon.setObjectName("digits-colon")
            colon.setFixedSize(COLON_WIDTH, CLOCK_HEIGHT)
            colon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            opacity = QGraphicsOpacityEffect(colon)
            colon.setGraphicsEffect(opacity)
            self.colon_opacities.append(opacity)

        digits_layout = QHBoxLayout()
        digits_layout.setSpacing(0)
        digits_layout.setContentsMargins(0, 0, 0, 0)
        digits_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        for widget in (self.hours_field, self.colon, self.minutes_field, self.colon2, self.seconds_field):
            digits_layout.addWidget(widget)

        self.start_and_pause_btn.setObjectName("btn-start")
        self.start_and_pause_btn.setIcon(self.start_icon)
        self.start_and_pause_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_and_pause_btn.setFixedWidth(52)
        self.start_and_pause_btn.setMinimumHeight(52)
        self.start_and_pause_btn.setIconSize(QSize(105, 105))

        self.cancel_btn.setObjectName("btn-cancel")
        self.cancel_btn.setIcon(QIcon(str(ICONS["cancel_btn"])))
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.setIconSize(QSize(34, 34))
        self.cancel_btn.setDisabled(True)

        #* After their icons and sizes are set: the glow takes those as the resting look
        self.start_and_pause_glow = HoverGlow(self.start_and_pause_btn)
        self.cancel_glow = HoverGlow(self.cancel_btn)

        buttons_layout = QGridLayout()
        buttons_layout.setColumnStretch(0, 1)
        buttons_layout.setColumnStretch(1, 0)
        buttons_layout.setColumnStretch(2, 1)
        buttons_layout.addWidget(self.start_and_pause_btn, 0, 1, alignment=Qt.AlignmentFlag.AlignCenter)
        buttons_layout.addWidget(self.cancel_btn, 0, 0, alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom)

        timer_page_layout.addWidget(self.preset_buttons_container)
        timer_page_layout.addStretch(1)
        timer_page_layout.addLayout(digits_layout)
        timer_page_layout.addSpacing(28)
        timer_page_layout.addLayout(buttons_layout)
        timer_page_layout.addStretch(1)

        #* Typing goes through TimeEntry, which shifts digits across the slots Google timer style
        self.time_entry = TimeEntry(self.digits_fields)
        self.time_entry.submitted.connect(self.start_from_enter)

        #* WindowShortcut: only fires while this window is the active one, never when another app
        #* (or the Preferences dialog) has focus. It's also off while the alarm page is showing
        self.pause_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Space), self)
        self.pause_shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
        self.pause_shortcut.activated.connect(self.toggle_pause)

        #* A focused button gets "clicked" by Space, which would fight the shortcut above
        for button in (self.start_and_pause_btn, self.cancel_btn, *self.preset_buttons.values()):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.start_and_pause_btn.clicked.connect(self.start_timer)
        self.cancel_btn.clicked.connect(self.clear_timer)
        self.timer.timeout.connect(self.update_display_time)

    #* Seconds is where typing starts by default, like Google's timer. Done on show because
    #* focus set before the window is on screen doesn't stick
    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.seconds_field.setFocus()

    #> ――――――――――――――― PRESET BUTTONS ―――――――――――――――

    def make_preset_button(self, n: int) -> QPushButton:
        button = PresetButton()
        button.setObjectName("btn-preset")
        button.setFixedSize(*PRESET_BTN_SIZE)
        button.clicked.connect(lambda _checked: self.start_from_preset(self.prefs.get(key=preset_time_key(n))))
        return button


    def refresh_preset_buttons(self) -> None:
        for n, button in self.preset_buttons.items():
            time = self.prefs.get(key=preset_time_key(n))
            label = helpers.preset_label(self.prefs, n)
            if len(label) > PRESET_LABEL_MAX_CHARS:
                label = f"{label[:PRESET_LABEL_MAX_CHARS]}..."
            button.setText(f"{time}\n{label}")


    #* Called when the "show presets" preference changes
    def set_presets_visible(self, visible: bool) -> None:
        self.presets_enabled = visible
        self.refresh_preset_strip_height()
        if visible:
            self.set_preset_buttons_shown(True)
        self.refresh_presets_visibility()


    #* The buttons are hidden too when presets are off, otherwise the reserved strip would still
    #* demand their width
    def set_preset_buttons_shown(self, shown: bool) -> None:
        for button in self.preset_buttons.values():
            button.setVisible(shown)
        #* Applies that now instead of on the next event loop pass, so the window's minimum
        #* size reflects it right away (it matters before the window is first shown)
        self.preset_buttons_container.layout().activate()


    #* Presets are out of the way while a countdown exists, running or paused. They come back once it's
    #* cleared or finished. Only the container hides, so the window keeps its size and the clock its place
    def refresh_presets_visibility(self) -> None:
        show = self.presets_enabled and not self.time.isValid()
        container = self.preset_buttons_container
        self.presets_fade.stop()

        #* Nothing to watch fade: the page isn't on screen, or the presets are already gone
        if not self.isVisible() or (not show and container.isHidden()):
            self.settle_presets(show)
            return

        if show and container.isHidden():
            self.presets_opacity.setOpacity(0.0)
            container.show()
        self.presets_opacity.setEnabled(True)
        self.presets_fade.setStartValue(self.presets_opacity.opacity())
        self.presets_fade.setEndValue(1.0 if show else 0.0)
        self.presets_fade.start()


    def finish_presets_fade(self) -> None:
        if self.presets_fade.state() == QPropertyAnimation.State.Running:
            self.presets_fade.stop()
            self.settle_faded_presets()


    def settle_faded_presets(self) -> None:
        self.settle_presets(self.presets_fade.endValue() == 1.0)


    def settle_presets(self, show: bool) -> None:
        self.presets_opacity.setEnabled(False)
        self.presets_opacity.setOpacity(1.0)
        self.preset_buttons_container.setVisible(show)
        if not self.presets_enabled:
            self.set_preset_buttons_shown(False)
        self.refresh_preset_strip_height()


    #* Full height while presets are on, or still fading out after being switched off. Once they're
    #* gone the strip shortens, lifting the clock (the spare height is split evenly, hence twice the lift).
    #* Hidden mid-countdown it keeps its height, so the clock doesn't move then
    def refresh_preset_strip_height(self) -> None:
        full = self.presets_enabled or not self.preset_buttons_container.isHidden()
        self.preset_buttons_container.setFixedHeight(PRESET_STRIP_HEIGHT - (0 if full else 2 * PRESETS_OFF_LIFT))


    def start_from_preset(self, time: str) -> None:
        #* Prevents a button from setting the time in an existing countdown
        if self.time.isValid():
            return

        parsed = QTime.fromString(time, "HH:mm:ss")
        if not parsed.isValid():
            return

        self.show_time(parsed)
        self.start_timer()

    #> ――――――――――――――― SOUNDS ―――――――――――――――

    def background_noise_constantly_decision(self, only_with_timer: bool) -> None:
        if not only_with_timer:
            self.background_noise.play()
        #* Paused with the timer, it stays paused, to resume from the same spot
        elif self.background_noise.is_on() and not self.timer.isActive():
            self.background_noise.stop()


    def updated_background_noise_sound(self) -> None:
        self.background_noise.set_sound(key=self.prefs.get(key="background_noise"))


    def play_background_noise_if_wanted(self) -> None:
        wanted = self.timer.isActive() or not self.prefs.get(key="play_only_when_timer_on")
        if wanted:
            self.background_noise.play()


    def pause_background_noise_if_timer_only(self) -> None:
        if self.prefs.get(key="play_only_when_timer_on"):
            self.background_noise.pause()


    #* Low while the Alarm sound dialog is open, so the alarms being tried out are easy to hear
    def on_alarm_dialog_toggled(self, is_open: bool) -> None:
        if is_open:
            self.background_noise.duck("alarm dialog")
        else:
            self.background_noise.unduck("alarm dialog")


    def update_alarm_sound(self) -> None:
        self.alarm_sound.set_sound(key=self.prefs.get(key="alarm_sound"))


    def ring_alarm(self) -> None:
        self.alarm_sound.play_infinite_loop()


    def silence_alarm(self) -> None:
        self.alarm_sound.stop_playing()
        self.background_noise_constantly_decision(only_with_timer=self.prefs.get("play_only_when_timer_on"))

    #> ――――――――――――――― WARNING BEFORE END ―――――――――――――――

    #* In minutes, 0 is off
    def update_warning_bfr_end(self) -> None:
        self.warning_bfr_end = self.prefs.get(key="warning_bfr_end")
        if self.warning_bfr_end == CUSTOM_WARNING:
            self.warning_bfr_end = self.prefs.get(key="custom_warning_min")


    def play_warning_notif(self) -> None:
        title = self.tr("Timer ending soon")
        #* "min" has no plural to deal with in each language
        text = self.tr("{} min left").format(self.warning_bfr_end)
        timeout_ms = 4500

        self.background_noise.duck("warning")
        QTimer.singleShot(timeout_ms, self.on_warning_over)

        icon_path = str(ICONS["logo"])
        sent = send_notification(title, text, icon=icon_path, timeout_ms=timeout_ms, desktop_entry=APP_ID)
        if not sent and self.tray_icon.isVisible():
            self.tray_icon.showMessage(title, text, QIcon(icon_path), timeout_ms)
        self.notif_sound.play()


    def on_warning_over(self) -> None:
        self.background_noise.unduck("warning")

    #> ――――――――――――――― DIGITS DISPLAY ―――――――――――――――

    def show_time(self, time: QTime) -> None:
        for field, value in zip(self.digits_fields, (time.hour(), time.minute(), time.second())):
            field.setText(f"{value:02d}")


    #* When the timer is not on, the cancel button is only enabled while any field has input
    def update_clear_btn_state(self) -> None:
        self.cancel_btn.setEnabled(any(field.text() for field in self.digits_fields))


    def set_fields_read_only(self, read_only: bool) -> None:
        for field in self.digits_fields:
            field.setReadOnly(read_only)


    def set_digits_dim(self, dim: bool) -> None:
        if dim == self.digits_dimmed:
            return
        self.digits_dimmed = dim
        for widget in (*self.digits_fields, self.colon, self.colon2):
            widget.setProperty("dim", dim)
            helpers.refresh_style(widget)
        for opacity in self.colon_opacities:
            opacity.setOpacity(0.35 if dim else 1.0)


    def clear_field_error(self) -> None:
        if not any(field.warning for field in self.digits_fields):
            return
        self.empty_warning.stop()
        for field in self.digits_fields:
            field.set_warning(False)
        #* A preset may have started a countdown meanwhile, and that keeps them read-only
        self.set_fields_read_only(self.time.isValid())


    #* Start with no time set: the digits go red for a moment. Read-only meanwhile, which also
    #* hides the text cursor
    def flash_empty_fields(self) -> None:
        for field in self.digits_fields:
            field.set_warning(True)
        self.set_fields_read_only(True)
        self.empty_warning.start()

    #> ――――――――――――――― COUNTDOWN ―――――――――――――――

    def pause_timer(self) -> None:
        self.resume_ms = max(self.timer.remainingTime(), 0)
        self.timer.stop()
        self.set_digits_dim(True)
        self.start_and_pause_glow.set_icon(self.start_icon)


    #* Enter in the fields starts or resumes, but unlike the start button it never pauses
    def start_from_enter(self) -> None:
        if not self.timer.isActive():
            self.start_timer()


    #* Space only pauses/resumes a countdown that exists; it doesn't start a new one like Enter
    def toggle_pause(self) -> None:
        if self.time.isValid():
            self.start_timer()


    #* The start button toggles: it starts or resumes a countdown, or pauses a running one
    def start_timer(self) -> None:
        if self.timer.isActive():
            self.pause_timer()
            self.pause_background_noise_if_timer_only()
            return

        #* .isValid() is False when the QTime is null, meaning no countdown has been set yet
        if not self.time.isValid():
            seconds = total_seconds(to_digits([field.text() for field in self.digits_fields]))
            if not 0 < seconds <= MAX_SECONDS:
                self.flash_empty_fields()
                return

            #* Normalizes overflowing values typed in, e.g. 00:00:90 -> 00:01:30
            self.time = MIDNIGHT.addSecs(seconds)
            self.show_time(self.time)
            #* Stores the last session used, so it can be repeated if wanted
            self.last_time = self.time
            self.refresh_presets_visibility()

        self.timer.start(self.resume_ms)
        self.set_digits_dim(False)
        self.background_noise.play()
        self.set_fields_read_only(True)
        self.start_and_pause_glow.set_icon(self.pause_icon)
        self.cancel_btn.setEnabled(True)
        self.timer_started_signal.emit()


    def clear_timer(self) -> None:
        self.timer.stop()
        self.set_digits_dim(False)
        self.clear_field_error()
        self.pause_background_noise_if_timer_only()
        self.time = QTime()
        self.refresh_presets_visibility()
        self.resume_ms = TICK_MS
        self.timer.setInterval(TICK_MS)
        for field in self.digits_fields:
            field.clear()
        self.set_fields_read_only(False)
        self.start_and_pause_glow.set_icon(self.start_icon)
        self.cancel_btn.setDisabled(True)
        self.seconds_field.setFocus()


    def update_display_time(self) -> None:
        #* After resuming from a pause the first tick uses the leftover ms, so go back to a full second.
        #* Guarded because setInterval restarts a running timer
        if self.timer.interval() != TICK_MS:
            self.timer.setInterval(TICK_MS)

        self.time = self.time.addSecs(-1)
        self.show_time(self.time)

        #* If the warning is on and the remaining time equals it, warn the user
        if self.warning_bfr_end:
            secs_to_warning = MIDNIGHT.secsTo(self.time) - self.warning_bfr_end * 60
            if secs_to_warning == 0:
                self.play_warning_notif()
            elif 0 < secs_to_warning <= WAKE_OUTPUT_SECS:
                self.notif_sound.wake_output()

        if self.time == MIDNIGHT:
            self.clear_timer()
            self.background_noise.pause()
            self.alarm_signal.emit() #* Changes to the alarm page and plays the alarm


    def repeat(self) -> None:
        self.show_time(self.last_time)
        self.start_timer()
