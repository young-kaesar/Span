import re
from pathlib import Path
from PyQt6.QtCore import QDir

TEMP_LOCK_DIR = QDir.tempPath() + "/span.lock"

INSTANCE_SOCKET_NAME = "span-single-instance"

BASE_DIR = Path(__file__).resolve().parent.parent

ALARMS_DIR = BASE_DIR / "static" / "audio" / "alarms"

DEFAULT_PREFERENCES = {
    "close_to_tray": False,

    "show_presets": False,
    "preset_time_01": "00:30:00",
    "preset_label_01": "Language Learning",
    "preset_time_02": "01:00:00",
    "preset_label_02": "Reading Session",
    "preset_time_03": "03:00:00",
    "preset_label_03": "Work Stuff",

    "warning_bfr_end": 0,

    "alarm_sound": "sample1",
}

PRESET_TIME_PATTERN = re.compile(r"(?!00:00:00)([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]")

#* This is what the preset fields accepts
PRESET_TIME_TYPING_REGEX = r"^([01]?[0-9]|2[0-3])(:[0-5]?[0-9]){0,2}$"

#* This is used on the Preferences module for checking bad input
PATTERNS = {f"preset_time_0{n}": PRESET_TIME_PATTERN for n in (1, 2, 3)}

#* Used to create the warning bfr alarm combo box and transfer its value to the users's .ini file
WARNING_OPTIONS = {
    "Off": 0,
    "5 min": 5,
    "10 min": 10,
    "20 min": 20,
}

ALARM_SOUNDS = {
    #! Placeholder names for both the keys and file names
    "sample1": ALARMS_DIR / "ding.wav",
    "sample2": ALARMS_DIR / "blop.wav",
    "sample3": ALARMS_DIR / "tudu.wav",
    "sample4": ALARMS_DIR / "blum.wav",
    "sample5": ALARMS_DIR / "tan.wav",

    "warning_bfr_end_notif": ALARMS_DIR / "notif.wav",
}

NOTIFICATION_SOUND_KEYS = {"warning_bfr_end_notif"}

INFINITE_LOOP = -2
PREVIEW_LOOP = 3

NO_SOUND = "None"

CHOICES = {
    "warning_bfr_end": list(WARNING_OPTIONS.values()),
    "alarm_sound": [NO_SOUND, *(key for key in ALARM_SOUNDS if key not in NOTIFICATION_SOUND_KEYS)],
}