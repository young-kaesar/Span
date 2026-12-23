#* Colors used from Python code (custom painting, palettes, third party widgets)
#* that the stylesheet below can't reach
WINDOW_BG_COLOR = "#13131c"
RAISED_BG_COLOR = "#1d1d2a"
WINDOW_RADIUS = 16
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
#* Under the text fields in the preferences, at rest and while typing
UNDERLINE_COLOR = "#1d1d2a"
UNDERLINE_ACTIVE_COLOR = "#4a89d9"
RADIO_COLORS = {
    "ring_color": "#62627e",
    "active_color": "#4a89d9",
    "knob_color": "#f0f6ff",
    "text_color": "#C9C9DB",
    "active_text_color": "#f0f6ff",
    "hover_bg_color": "#1d1d2a",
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

QLabel#tooltip-body {
    color: #f0f6ff;
    background-color: #1d1d2a;
    border-radius: 8px;
    padding: 8px 10px;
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

/* ---------- TITLE BAR BUTTONS (preferences dots, minimize, maximize, close) ---------- */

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

QLabel#pref-title {
    font-size: 15px;
}

QLabel#pref-label {
    color: #f0f6ff;
    margin-right: 0px;
    padding-right: 0px;
}

QLabel#tooltip-icon {
    margin-left: 0px;
    padding: 0px;
}

/* The fields' transparent bottom border is the room for their Underline */

QLineEdit#pref-field {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid transparent;
    padding: 5px 8px;
    color: #f0f6ff;
    selection-background-color: #4a89d9;
}

/* Custom notify time: looks like the fields above, plus its two arrows */

QSpinBox#minutes-box {
    background-color: transparent;
    border: none;
    border-bottom: 1px solid transparent;
    padding: 5px 4px 5px 0;
    color: #f0f6ff;
    selection-background-color: #4a89d9;
}

QSpinBox#minutes-box QLineEdit {
    background-color: transparent;
    border: none;
}

QSpinBox#minutes-box::up-button, QSpinBox#minutes-box::down-button {
    subcontrol-origin: border;
    width: 18px;
    height: 13px;
    border: none;
    border-radius: 4px;
    background-color: transparent;
}

QSpinBox#minutes-box::up-button {
    subcontrol-position: top right;
}

QSpinBox#minutes-box::down-button {
    subcontrol-position: bottom right;
    bottom: 2px;
}

QSpinBox#minutes-box::up-button:hover, QSpinBox#minutes-box::down-button:hover {
    background-color: #26263C;
}

QSpinBox#minutes-box::up-arrow, QSpinBox#minutes-box::down-arrow {
    width: 14px;
    height: 14px;
}

QSpinBox#minutes-box::up-arrow {
    image: url(static/images/icons/up-arrow.svg);
}

QSpinBox#minutes-box::down-arrow {
    image: url(static/images/icons/down-arrow.svg);
}

/* Preset times: 3 slots and 2 colons sharing one Underline */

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
    /* A plain list, without the menu panel Qt would draw behind it */
    combobox-popup: 0;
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

QLabel#about-name {
    font-size: 36px;
}

QLabel#about-description {
    font-size: 14px;
    color: #C9C9DB;
}

QLabel#about-version {
    color: #8A8AA0;
}

QLabel#about-copyright {
    font-size: 12px;
    color: #8A8AA0;
}

QPushButton#btn-github {
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 0px;
}

QPushButton#btn-github:hover {
    background-color: rgba(255,255,255,0.07);
}

/* ---------- ALARM PAGE ---------- */

QLabel#alarm-clock-label, QLabel#alarm-btn-caption {
    color: #8A8AA0;
}

QLabel#alarm-clock-value {
    color: #f0f6ff;
    font-size: 26px;
    font-weight: 300;
}

/* The radius is half of ALARM_BTN_SIZE: a full circle */
QPushButton#btn-alarm {
    background-color: #1d1d2a;
    border: none;
    border-radius: 38px;
}

QPushButton#btn-alarm:hover {
    background-color: #26263C;
}

QPushButton#btn-alarm:pressed {
    background-color: #1B1B2E;
}
"""