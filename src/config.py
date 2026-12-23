import getpass
import os
import re
from pathlib import Path
from PyQt6.QtCore import QDir

#* Must match the installed launcher's file name (span.desktop): it's how the desktop finds the app's
#* name and icon, for the taskbar on Wayland and for notifications
APP_ID = "span"

#* Shown in the About dialog
APP_VERSION = "1.0.0"
COPYRIGHT = "Copyright © 2026 young-kaesar"
REPO_URL = "https://github.com/young-kaesar/timer"

#* One instance per user, not per computer: on Linux everyone shares the same temp folder.
#* Windows has no getuid
USER_ID = os.getuid() if hasattr(os, "getuid") else getpass.getuser()

TEMP_LOCK_DIR = f"{QDir.tempPath()}/span-{USER_ID}.lock"

INSTANCE_SOCKET_NAME = f"span-single-instance-{USER_ID}"

BASE_DIR = Path(__file__).resolve().parent.parent

ALARMS_DIR = BASE_DIR / "static" / "audio" / "alarms"
BACKGROUND_DIR = BASE_DIR / "static" / "audio" / "background"
NOTIFICATION_DIR = BASE_DIR / "static" / "audio" / "notification"
ICONS_PATH = BASE_DIR / "static" / "images" / "icons"
#* Bundled so the app looks the same on any system (SIL Open Font License, see Inter-LICENSE.txt)
FONT_PATH = BASE_DIR / "static" / "fonts" / "InterVariable.ttf"

DEFAULT_PREFERENCES = {
    "close_to_tray": True,
    "minimize_on_start": False,
    "show_maximize_btn": True,

    "show_presets": False,
    "preset_time_01": "00:30:00",
    "preset_label_01": "Quick",
    "preset_time_02": "01:00:00",
    "preset_label_02": "Intermediate",
    "preset_time_03": "03:00:00",
    "preset_label_03": "Deep",

    "warning_bfr_end": 0,
    "custom_warning_min": 1,

    "alarm_sound": "alarm1",
    "alarm_volume": 50,

    "background_noise": "None",
    "play_only_when_timer_on": True,
    "user_volume": 50,
}

PRESET_TIME_PATTERN = re.compile(r"(?!00:00:00)([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]")

PRESET_SLOTS = (1, 2, 3)


def preset_time_key(n: int) -> str:
    return f"preset_time_0{n}"


def preset_label_key(n: int) -> str:
    return f"preset_label_0{n}"


#* This is used on the Preferences module for checking bad input
PATTERNS = {preset_time_key(n): PRESET_TIME_PATTERN for n in PRESET_SLOTS}

#* Not a real amount of minutes: the ones to use are saved in "custom_warning_min"
CUSTOM_WARNING = -1
CUSTOM_WARNING_MIN = 1
#* The longest timer is 23:59:59
CUSTOM_WARNING_MAX = 24 * 60 - 1

#* Used to create the warning bfr alarm combo box and transfer its value to the users's .ini file
WARNING_OPTIONS = {
    "Off": 0,
    "5 min": 5,
    "10 min": 10,
    "20 min": 20,
    "Custom": CUSTOM_WARNING,
}

#* The dialogs list them by name, not in this order
ALARM_SOUNDS = {
    "alarm1": ALARMS_DIR / "gentle-reminder.wav",
    "alarm2": ALARMS_DIR / "airplane-cabin.wav",
    "alarm3": ALARMS_DIR / "kalimba-melody.wav",
    "alarm4": ALARMS_DIR / "marimba-ringtone.wav",
}

#* Plays with the "ending soon" notification
NOTIFICATION_SOUND = NOTIFICATION_DIR / "default.wav"

PREVIEW_LOOP = 3

NO_SOUND = "None"

BACKGROUND_SOUNDS = {
    "background1": BACKGROUND_DIR / "brown-noise.ogg",
    "background2": BACKGROUND_DIR / "deep-space.ogg",
    "background3": BACKGROUND_DIR / "rain.ogg",
}


CHOICES = {
    "warning_bfr_end": list(WARNING_OPTIONS.values()),
    "custom_warning_min": range(CUSTOM_WARNING_MIN, CUSTOM_WARNING_MAX + 1),
    "alarm_sound": [NO_SOUND, *ALARM_SOUNDS],
    "background_noise": [NO_SOUND, *(key for key in BACKGROUND_SOUNDS)],
}

ICONS = {
    "cancel_btn": ICONS_PATH / "cancel-btn.svg",
    "close_btn": ICONS_PATH / "close-btn.svg",
    "colon": ICONS_PATH / "colon.svg",
    "dots_btn": ICONS_PATH / "dots-btn.svg",
    "down_arrow": ICONS_PATH / "down-arrow.svg",
    "github": ICONS_PATH / "github.svg",
    "info": ICONS_PATH / "info.svg",
    "logo": ICONS_PATH / "logo.svg",
    "logo_mark": ICONS_PATH / "logo-mark.svg",
    "logo_tray": ICONS_PATH / "logo-tray.svg",
    "maximize_btn": ICONS_PATH / "maximize-btn.svg",
    "minimize_btn": ICONS_PATH / "minimize-btn.svg",
    "pause_btn": ICONS_PATH / "pause-btn.svg",
    "restart_btn": ICONS_PATH / "restart-btn.svg",
    "start_btn": ICONS_PATH / "start-btn.svg",
    "stop_btn": ICONS_PATH / "stop-btn.svg",
    "volume_off": ICONS_PATH / "volume-off.svg",
    "volume_on_high": ICONS_PATH / "volume-on-high.svg",
    "volume_on_low": ICONS_PATH / "volume-on-low.svg",
    "volume_on_normal": ICONS_PATH / "volume-on-normal.svg",
}
