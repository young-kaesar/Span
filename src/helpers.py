from __future__ import annotations
from typing import TYPE_CHECKING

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