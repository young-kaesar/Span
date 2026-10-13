from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ALARMS_DIR = BASE_DIR / "static" / "audio" / "alarms"

ALARM_SOUNDS = {
    #! Placeholder names
    "sample1": ALARMS_DIR / "sample.wav",
    "sample2": ALARMS_DIR / "sample2.wav",
    "sample3": ALARMS_DIR / "sample3.wav",
    "sample4": ALARMS_DIR / "sample4.wav",
    "sample5": ALARMS_DIR / "sample5.wav",
}

INFINITE_LOOP = -2
PREVIEW_LOOP = 3

# NO_SOUND = "none"

# WARNING_OPTIONS = {
#     "Off": 0,
#     "5 min": 5,
#     "10 min": 10,
#     "20 min": 20,
# }



DEFAULT_PREFERENCES = {
    "close_to_tray": False,

    "show_presets": False,
    "preset_time_01": "00:30:00",
    "preset_label_01": "Language Learning",
    "preset_time_02": "01:00:00",
    "preset_label_02": "Reading Session",
    "preset_time_03": "03:00:00",
    "preset_label_03": "Work Stuff",

}

CHOICES = {
    
}