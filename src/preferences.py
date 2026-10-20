from PyQt6.QtCore import QObject, QSettings, pyqtSignal
from .config import DEFAULT_PREFERENCES, CHOICES, PATTERNS


class Preferences(QObject):
    #* Key and value
    changed_signal = pyqtSignal(str, object)
    reset_signal = pyqtSignal()

    def __init__(self, settings: QSettings):
        super().__init__()
        self.settings = settings


    def get(self, key: str):
        default = DEFAULT_PREFERENCES[key]

        try:
            value = self.settings.value(key, default, type=type(default))
        except TypeError:
            return default

        if key in CHOICES and value not in CHOICES[key]:
            return default
        #* Preset time fields
        if key in PATTERNS and not PATTERNS[key].fullmatch(value):
            return default
        
        return value


    #* DEFAULT_PREFERENCES dict is not altered, only the .ini file
    def set(self, key: str, value: object) -> None:
        if key not in DEFAULT_PREFERENCES:
            raise KeyError(key)
        if key in PATTERNS and not PATTERNS[key].fullmatch(value):
            raise ValueError(f"{value!r} is not a valid value for {key}")
        if value == self.get(key):
            return
        self.settings.setValue(key, value)
        self.changed_signal.emit(key, value)


    def reset_all_preferences(self):
        for key, value in DEFAULT_PREFERENCES.items():
            self.set(key=key, value=value)
        self.reset_signal.emit()