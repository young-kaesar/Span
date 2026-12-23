import helpers
from preferences import Preferences
from alarm_audio import AlarmPlayer
from background_audio import BackgroundPlayer
from title_bars import DialogTitleBar
from radio_button import RadioButton
from window_shadow import WindowShadow
from style import RADIO_COLORS, RAISED_BG_COLOR, WINDOW_RADIUS
from config import (
    ALARM_SOUNDS, APP_VERSION, BACKGROUND_SOUNDS, CHOICES, COPYRIGHT, DEFAULT_PREFERENCES, ICONS, NO_SOUND, REPO_URL
    )

from PyQt6.QtCore import Qt, QMargins, QPoint, QPointF, QRect, QSize, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QDesktopServices, QIcon, QMouseEvent, QPainter
from PyQt6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QButtonGroup, QSlider, QStyle, QStyleOptionSlider
    )


class FramelessDialog(QDialog):
    """Rounded, frameless dialog with a close-only title bar.
    Subclasses add their content to self.main_layout."""

    def __init__(self, parent: QWidget, prefs: Preferences, width: int | None = None, height: int | None = None,
                 with_shadow: bool = False):
        super().__init__(parent)
        self.prefs = prefs
        self.custom_title_bar = DialogTitleBar()
        self.shadow = WindowShadow(self) if with_shadow else None

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setObjectName("dialog")
        #* Without an explicit size, the subclass calls fit_to_content() once its layout is built
        if width and height:
            self.setFixedSize(width, height)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(self.shadow.margins() if self.shadow else QMargins())
        self.main_layout.setSpacing(0)
        self.main_layout.addWidget(self.custom_title_bar)

        #* close() rejects the dialog, which emits finished, so cleanup belongs on finished
        self.custom_title_bar.close_dialog_signal.connect(self.close)


    def fit_to_content(self, min_width: int = 0) -> None:
        hint = self.sizeHint()
        if self.shadow:
            min_width += 2 * self.shadow.room
        self.setFixedSize(max(hint.width(), min_width), hint.height())


    def paintEvent(self, event) -> None:
        if self.shadow:
            self.shadow.paint(event.rect())
        helpers.paint_rounded_background(self, rect=self.shadow.body() if self.shadow else None)


    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self.shadow:
            self.shadow.follow(event)


    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.shadow:
            self.shadow.follow(event)


    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if self.shadow:
            self.shadow.follow(event)

#> ―――――――――――――――――――――――――――――― SOUND CHOICE DIALOGS ――――――――――――――――――――――――――――――

SOUND_DIALOG_MIN_WIDTH = 385

#* Each icon covers the volumes up to its top one: muted at 0, then low, normal and high
VOLUME_LEVELS = ((0, "volume_off"), (33, "volume_on_low"), (66, "volume_on_normal"), (100, "volume_on_high"))
VOLUME_ICON_SIZE = QSize(20, 20)


def volume_icon_key(volume: int) -> str:
    return next(key for top, key in VOLUME_LEVELS if volume <= top)


class JumpSlider(QSlider):
    """Horizontal slider that jumps to where it's clicked, and can be dragged from there.
    Qt's own only moves one step towards the click"""

    def handle_rect(self):
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        return self.style().subControlRect(QStyle.ComplexControl.CC_Slider, option,
                                           QStyle.SubControl.SC_SliderHandle, self)


    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            super().mousePressEvent(event)
            return

        handle = self.handle_rect()
        x = event.position().x()
        if not handle.left() <= x <= handle.right():
            #* Pressed before moving, so sliderPressed still finds the volume from before the click
            self.setSliderDown(True)
            self.setSliderPosition(QStyle.sliderValueFromPosition(
                self.minimum(), self.maximum(), round(x - handle.width() / 2), self.width() - handle.width()))
            handle = self.handle_rect()

        #* The click now lands on the handle, also when it was a bit above or below: Qt drags it from here
        on_handle = QPointF(min(max(x, handle.left()), handle.right()), handle.center().y())
        super().mousePressEvent(QMouseEvent(event.type(), on_handle, event.globalPosition(), event.button(),
                                            event.buttons(), event.modifiers()))


def default_first(keys: list[str], sounds: dict, default_key: str) -> list[str]:
    """The default sound first, the rest by name"""
    rest = (key for key in keys if key != default_key)
    return [default_key, *sorted(rest, key=lambda key: helpers.sound_label(key, sounds, NO_SOUND).casefold())]


class SoundChoiceDialog(FramelessDialog):
    """One radio button per sound, with a volume slider below. Picking a sound saves it under pref_key
    and plays a preview; the volume is saved under volume_key, which the player follows by itself"""
    opened = pyqtSignal()

    def __init__(self, parent: QWidget, prefs: Preferences, pref_key: str, volume_key: str, sounds: dict,
                 keys: list[str], player: AlarmPlayer | BackgroundPlayer, default_key: str | None = None):
        super().__init__(parent, prefs)
        self.pref_key = pref_key
        self.volume_key = volume_key
        self.player = player

        self.btn_group = QButtonGroup(self)
        self.radio_buttons: dict[str, RadioButton] = {}

        btn_group_layout = QVBoxLayout()
        #* The rows' own padding lines their circles up with the volume icon below
        btn_group_layout.setContentsMargins(12, 10, 12, 16)
        btn_group_layout.setSpacing(1)
        for key in keys:
            btn = RadioButton(helpers.sound_label(key, sounds, NO_SOUND, default_key=default_key), **RADIO_COLORS)
            btn.clicked.connect(lambda _checked, k=key: self.save_choice_and_play_preview(sound_key=k))
            self.btn_group.addButton(btn)
            btn_group_layout.addWidget(btn)
            self.radio_buttons[key] = btn
        self.main_layout.addLayout(btn_group_layout)
        self.main_layout.addLayout(self.make_volume_row())

        self.finished.connect(lambda _result: self.stop_preview())
        self.fit_to_content(min_width=SOUND_DIALOG_MIN_WIDTH)


    def make_volume_row(self) -> QHBoxLayout:
        self.volume_icons = {key: QIcon(str(ICONS[key])) for _top, key in VOLUME_LEVELS}
        self.volume_btn = QPushButton(self)
        self.volume_btn.setObjectName("btn-volume")
        self.volume_btn.setFixedSize(VOLUME_ICON_SIZE)
        self.volume_btn.setIconSize(VOLUME_ICON_SIZE)
        self.volume_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        #* Enter in the dialog shouldn't toggle mute
        self.volume_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.volume_btn.setAutoDefault(False)

        self.volume_slider = JumpSlider(Qt.Orientation.Horizontal, self)
        self.volume_slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(self.prefs.get(key=self.volume_key))
        self.update_volume_icon(self.volume_slider.value())

        self.volume_before_mute = DEFAULT_PREFERENCES[self.volume_key]
        self.remember_volume()

        self.volume_slider.valueChanged.connect(lambda value: self.prefs.set(key=self.volume_key, value=value))
        self.volume_slider.valueChanged.connect(self.update_volume_icon)
        self.volume_slider.sliderPressed.connect(self.remember_volume)
        self.volume_btn.clicked.connect(self.toggle_mute)

        row = QHBoxLayout()
        row.setContentsMargins(24, 10, 24, 30)
        row.setSpacing(12)
        row.addWidget(self.volume_btn)
        row.addWidget(self.volume_slider)
        return row


    def update_volume_icon(self, value: int) -> None:
        self.volume_btn.setIcon(self.volume_icons[volume_icon_key(value)])


    #* Unmuting goes back to the last volume heard, whether it was muted by the icon or by dragging to 0
    def remember_volume(self) -> None:
        if self.volume_slider.value():
            self.volume_before_mute = self.volume_slider.value()


    def toggle_mute(self) -> None:
        self.remember_volume()
        muted = self.volume_slider.value() == 0
        self.volume_slider.setValue(self.volume_before_mute if muted else 0)


    def stop_preview(self) -> None:
        raise NotImplementedError


    def showEvent(self, event) -> None:
        saved_button = self.radio_buttons.get(self.prefs.get(key=self.pref_key))
        if saved_button:
            saved_button.setChecked(True)
        for btn in self.radio_buttons.values():
            btn.settle()
        super().showEvent(event)
        self.opened.emit()


    def save_choice_and_play_preview(self, sound_key: str) -> None:
        self.player.set_sound(key=sound_key)
        self.player.play_preview()
        self.prefs.set(key=self.pref_key, value=sound_key)


class ChooseAlarmSoundDialog(SoundChoiceDialog):
    def __init__(self, parent: QWidget, prefs: Preferences):
        default_key = DEFAULT_PREFERENCES["alarm_sound"]
        super().__init__(
            parent, prefs,
            pref_key="alarm_sound",
            volume_key="alarm_volume",
            sounds=ALARM_SOUNDS,
            keys=default_first(CHOICES["alarm_sound"], ALARM_SOUNDS, default_key),
            player=AlarmPlayer(sound_key="", prefs=prefs),
            default_key=default_key,
        )


    def stop_preview(self) -> None:
        self.player.stop_playing()


class ChooseBackgroundSoundDialog(SoundChoiceDialog):
    def __init__(self, parent: QWidget, prefs: Preferences):
        super().__init__(
            parent, prefs,
            pref_key="background_noise",
            volume_key="user_volume",
            sounds=BACKGROUND_SOUNDS,
            keys=default_first(CHOICES["background_noise"], BACKGROUND_SOUNDS, DEFAULT_PREFERENCES["background_noise"]),
            player=BackgroundPlayer(sound_key="", prefs=prefs),
        )


    #* Even if "play only when timer is on" is False, the preview should stop
    #* so that the constant one starts
    def stop_preview(self) -> None:
        self.player.stop()

#> ―――――――――――――――――――――――――――――― RESET CONFIRMATION ――――――――――――――――――――――――――――――

class ResetToDefaultConfirmationDialog(FramelessDialog):
    def __init__(self, parent: QWidget, prefs: Preferences):
        super().__init__(parent, prefs, width=320, height=260)

        self.lbl = QLabel("Restore all preferences to their defaults?", self)
        self.lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl.setWordWrap(True)

        self.yes_btn = QPushButton("Restore", self)
        self.no_btn = QPushButton("Cancel", self)
        self.yes_btn.setObjectName("btn-action")
        self.no_btn.setObjectName("btn-action")

        btns_layout = QHBoxLayout()
        btns_layout.addStretch()
        btns_layout.addWidget(self.no_btn)
        btns_layout.addWidget(self.yes_btn)
        btns_layout.addStretch()

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(24)
        content_layout.addWidget(self.lbl)
        content_layout.addLayout(btns_layout)
        self.main_layout.addLayout(content_layout)

        self.no_btn.clicked.connect(self.close)
        self.yes_btn.clicked.connect(self.reset_all)


    def reset_all(self) -> None:
        self.prefs.reset_all_preferences()
        self.close()

#> ―――――――――――――――――――――――――――――― ABOUT ――――――――――――――――――――――――――――――

#* The lighter strip on the left, with the logo in the middle of it
ABOUT_PANEL_WIDTH = 144
ABOUT_LOGO_SIZE = QSize(95, 77)
#* The icon file has empty space around the drawing, which ends up about 18px wide
GITHUB_ICON_SIZE = QSize(36, 36)
GITHUB_BTN_SIZE = 26
ABOUT_TEXT_INDENT = 3


class AboutDialog(FramelessDialog):
    def __init__(self, parent: QWidget, prefs: Preferences):
        #* The shadow sets it apart from Preferences, which has the same background
        super().__init__(parent, prefs, with_shadow=True)
        self.logo = QIcon(str(ICONS["logo_mark"]))

        self.name_lbl = QLabel("Span", self)
        self.name_lbl.setObjectName("about-name")
        helpers.set_font_weight(self.name_lbl, 300)
        self.description_lbl = QLabel("Time. Attention. Immersion", self)
        self.description_lbl.setObjectName("about-description")
        self.copyright_lbl = QLabel(COPYRIGHT, self)
        self.copyright_lbl.setObjectName("about-copyright")
        #* Lines the text up with the GitHub icon, which is a bit inside its button
        for label in (self.name_lbl, self.description_lbl, self.copyright_lbl):
            label.setIndent(ABOUT_TEXT_INDENT)
        self.version_lbl = QLabel(f"Version {APP_VERSION}", self)
        self.version_lbl.setObjectName("about-version")

        self.github_btn = QPushButton(self)
        self.github_btn.setObjectName("btn-github")
        self.github_btn.setIcon(QIcon(str(ICONS["github"])))
        self.github_btn.setIconSize(GITHUB_ICON_SIZE)
        self.github_btn.setFixedSize(GITHUB_BTN_SIZE, GITHUB_BTN_SIZE)
        self.github_btn.setToolTip("View on GitHub")
        self.github_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        #* Enter in the dialog shouldn't open the browser
        self.github_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.github_btn.setAutoDefault(False)
        self.github_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(REPO_URL)))

        version_row = QHBoxLayout()
        version_row.setSpacing(6)
        version_row.addWidget(self.github_btn)
        version_row.addWidget(self.version_lbl)
        version_row.addStretch()

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(ABOUT_PANEL_WIDTH + 25, 0, 40, 36)
        text_layout.setSpacing(0)
        text_layout.addWidget(self.name_lbl)
        text_layout.addSpacing(6)
        text_layout.addWidget(self.description_lbl)
        text_layout.addSpacing(18)
        text_layout.addLayout(version_row)
        text_layout.addSpacing(8)
        text_layout.addWidget(self.copyright_lbl)
        self.main_layout.addLayout(text_layout)

        self.fit_to_content()


    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        body = self.shadow.body()
        panel = QRect(body.topLeft(), QSize(ABOUT_PANEL_WIDTH, body.height()))
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        #* The whole dialog's shape, cut at the panel's edge: only the left corners are rounded
        painter.setClipRect(panel)
        painter.setBrush(QColor(RAISED_BG_COLOR))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(body, WINDOW_RADIUS, WINDOW_RADIUS)

        logo_rect = QRect(QPoint(), ABOUT_LOGO_SIZE)
        logo_rect.moveCenter(panel.center())
        self.logo.paint(painter, logo_rect)
