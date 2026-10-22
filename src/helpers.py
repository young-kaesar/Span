from __future__ import annotations
import re
from typing import TYPE_CHECKING
from PyQt6.QtCore import QTime

if TYPE_CHECKING:
    from PyQt6.QtWidgets import(
        QVBoxLayout,
        QHBoxLayout,
        QPushButton,
        QCheckBox,
        QComboBox,
        QLineEdit,
        QLabel,
    )


def sound_label(key: str, sounds: dict, no_sound: str, default_key: str | None = None) -> str:
    label = sounds[key].stem.title().replace("-", " ") if key != no_sound else no_sound
    return f"{label} (Default)" if key == default_key else label







#! MIGHT BE USELESS NOW
def add_widget_to_layout(
    layout: QVBoxLayout | QHBoxLayout,
    widgets: list[QPushButton | QCheckBox | QComboBox | QLabel]
) -> None:
    for widget in widgets:
        layout.addWidget(widget)


def add_layout_to_layout(
    parent_layout: QVBoxLayout | QHBoxLayout,
    child_layouts: list[QVBoxLayout | QHBoxLayout]
) -> None:
    for layout in child_layouts:
        parent_layout.addLayout(layout)


def set_to_detect_input_in_fields(fields: list[QLineEdit], slot) -> None:
    for field in fields:
        field.textChanged.connect(slot)


def clear_all_fields(fields: list[QLineEdit]) -> None:
    for field in fields:
        field.clear()


def make_fields_read_only(fields: list[QLineEdit], read_only=True) -> None:
    for field in fields:
        field.setReadOnly(read_only)


def add_items_to_combo_box(config_const: dict, combo_box: QComboBox) -> None:
    for label, path in config_const.items():
        combo_box.addItem(label, str(path))


# ~~~STYLE~~~ 
def refresh_style(widget) -> None:
    widget.style().unpolish(widget)
    widget.style().polish(widget)


#* This helper function is to fix non proper fields when saving preset times
#* "3" -> "03:00:00" or "3:5:0" -> "03:05:00"
#* and it returns None for when it's not a valid time under 24 hrs or 00:00:00
def normalize_time(text: str) -> str | None:
    parts = text.strip().split(":")
    if len(parts) > 3 or not all(re.fullmatch(r"[0-9]{0,2}", part) for part in parts):
        return None

    h, m, s = (int(part or 0) for part in parts + ["0"] * (3 - len(parts)))
    time = QTime(h, m, s)
    if not time.isValid() or time == QTime(0, 0, 0):
        return None
    return time.toString("HH:mm:ss")