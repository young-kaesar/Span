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