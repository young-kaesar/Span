#* Colors used from Python code (custom painting, palettes, third party widgets)
#* that the stylesheet below can't reach
WINDOW_BG_COLOR = "#13131c"
WINDOW_RADIUS = 20
PLACEHOLDER_COLOR = "#55556E"
#* The timer digits' red, when start is pressed with no time set
ERROR_COLOR = "#a63040"
#* Opacity of preferences that only matter once something else is switched on or picked
#* (preset fields while presets are off, background noise options while it's "None")
DIM_OPACITY = 0.22
SWITCH_COLORS = {
    "bg_color": "#2A2A40",
    "circle_color": "#f0f6ff",
    "active_color": "#4a89d9",
}

STYLESHEET = """
/* ---------- SURFACES ---------- */

QWidget {
    font-family: "Inter Variable", "Inter", "Segoe UI", "Noto Sans", "Ubuntu", sans-serif;
    font-size: 13px;
    color: #f0f6ff;
}

QLabel {
    background: transparent;
    color: #f0f6ff;
}

/* ---------- SIZE GRIP ---------- */
QSizeGrip {
    background: transparent;
}

/* ---------- TOOLTIPS & MENUS ---------- */

QToolTip {
    color: #f0f6ff;
    background-color: #1d1d2a;
    border: 1px solid #f0f6ff;
    border-radius: 4px;
    padding: 4px;
}

QMenu {
    background-color: #1d1d2a;
    border: 1px solid #2A2A40;
    border-radius: 6px;
    padding: 6px;
    color: #f0f6ff;
}

QMenu::item {
    padding: 6px 24px;
    border-radius: 4px;
}

QMenu::item:selected {
    background-color: #189BF2;
    color: #FFFFFF;
}

/* ---------- TITLE BAR BUTTONS (preferences dots, minimize, close) ---------- */

QPushButton#btn-title, QPushButton#btn-close {
    background: transparent;
    border: none;
    border-radius: 6px;
    min-width: 32px;
    min-height: 28px;
    padding: 0 3px;
}

QPushButton#btn-title:hover {
    background-color: rgba(255,255,255,0.07);
    color: #FFFFFF;
    border: none;
    border-radius: 12px;
}

QPushButton#btn-title:pressed {
    background-color: rgba(255,255,255,0.12);
}

QPushButton#btn-close:hover {
    background-color: rgba(255,82,82,0.16);
    border-radius: 12px;
}

/* ---------- TIMER DIGITS ---------- */

QLineEdit#digits-field {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 0;
    color: #f0f6ff;
    font-size: 73px;
    font-weight: 300;
    selection-background-color: #4a89d9;
}

QLineEdit#digits-field[dim="true"] {
    color: #55556E;
}

QLabel#digits-colon {
    background: transparent;
}

/* ---------- START/CANCEL BUTTONS ---------- */

QPushButton#btn-start {
    background-color: transparent;
    border: none;
    padding: 0px;
    margin: 0px;
}

QPushButton#btn-cancel {
    background: transparent;
    border: none;
    padding-bottom: 12px;
    margin-right: 10px;
}

QPushButton#btn-cancel:disabled {
    color: #4A4A5E;
}

/* ---------- PRESET (timer page) ---------- */

QPushButton#btn-preset {
    background-color: #13131c;
    border: none;
    border-radius: 10px;
    /* #C9C9DB faded: the presets stay in the background until pointed at */
    color: rgba(201, 201, 219, 0.45);
    font-size: 12px;
}

QPushButton#btn-preset:hover {
    color: #E2E2EE;
}

QPushButton#btn-preset:pressed {
    background-color: #1d1d2a;
    color: #f0f6ff;
}

/* ---------- PREFERENCES PAGE ---------- */

QLabel#pref-label {
    color: #f0f6ff;
    margin-right: 0px;
    padding-right: 0px;
}

QLabel#tooltip-icon {
    margin-left: 0px;
    padding: 0px;
}

QLineEdit#pref-field {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid #1d1d2a;
    padding: 5px 8px;
    color: #f0f6ff;
    selection-background-color: #4a89d9;
}

/* Read-only fields are dimmed as a group (DIM_OPACITY) and never light up */
QLineEdit#pref-field[readOnly="false"]:focus {
    border-color: #4a89d9;
}

/* Preset times: 3 slots and 2 colons sharing one underline, drawn by their container */

QWidget#time-edit {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid #1d1d2a;
}

QWidget#time-edit[focused="true"] {
    border-bottom-color: #4a89d9;
}

QWidget#time-edit[readOnly="true"] {
    border-bottom-color: #1d1d2a;
}

QLineEdit#time-edit-slot {
    background-color: transparent;
    border: none;
    padding: 0;
    color: #f0f6ff;
    selection-background-color: #4a89d9;
}

QLabel#time-edit-colon {
    color: #f0f6ff;
}

QPushButton#btn-action {
    background-color: #1d1d2a;
    border: 1px solid #2A2A40;
    border-radius: 5px;
    padding: 6px 14px;
    color: #f0f6ff;
}

QPushButton#btn-action:hover {
    background-color: #26263C;
    border-color: #3D3D5C;
}

QPushButton#btn-action:pressed {
    background-color: #1B1B2E;
}

QComboBox {
    background-color: #1d1d2a;
    border: 1px solid #2A2A40;
    border-radius: 6px;
    padding: 5px 10px;
    color: #f0f6ff;
    min-width: 88px;
}

QComboBox:hover {
    border-color: #3D3D5C;
}

QComboBox:focus {
    border-color: #4a89d9;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    image: url(static/images/icons/down-arrow.svg);
    min-height: 20px;
}

QComboBox QAbstractItemView {
    background-color: #1d1d2a;
    border: 1px solid #2A2A40;
    border-radius: 6px;
    padding: 4px;
    outline: none;
}

QComboBox QAbstractItemView::item {
    border: none;
    border-radius: 4px;
    padding: 6px 8px;
    color: #f0f6ff;
}

/* The item under the cursor is also the selected one while the list is open */
QComboBox QAbstractItemView::item:hover, QComboBox QAbstractItemView::item:selected {
    background-color: #26263C;
}

/* ---------- DIALOGS ---------- */

QRadioButton {
    color: #f0f6ff;
    spacing: 10px;
    padding: 7px 2px;
}

QRadioButton:hover {
    color: #FFFFFF;
}

QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 7px;
    background: #212130;
}

QRadioButton::indicator:hover {
    background: #2d2d43;
}

QRadioButton::indicator:checked {
    background-color: #4a89d9;
}

QPushButton#btn-volume {
    background: transparent;
    border: none;
    padding: 0px;
}

QSlider::groove:horizontal {
    height: 4px;
    border-radius: 2px;
    background-color: #1d1d2a;
}

QSlider::sub-page:horizontal {
    background-color: #4a89d9;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
    background-color: #f0f6ff;
}

QSlider::handle:horizontal:hover {
    background-color: #FFFFFF;
}

/* ---------- ALARM PAGE ---------- */

QLabel#alarm-clock-label {
    color: #8A8AA0;
}

QLabel#alarm-clock-value {
    color: #f0f6ff;
    font-size: 26px;
    font-weight: 300;
}

QPushButton#btn-repeat, QPushButton#btn-stop {
    background-color: #1d1d2a;
    border: 1px solid #3A3A52;
    border-radius: 8px;
    color: #f0f6ff;
    font-size: 30px;
    font-weight: 300;
}

QPushButton#btn-repeat:hover, QPushButton#btn-stop:hover {
    border-color: #4a4a68;
}
"""