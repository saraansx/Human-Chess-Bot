import os
import sys

COLORS = {
    "background": "#0a0a0b",
    "surface": "#101113",
    "surface_hover": "#17181b",
    "surface_border": "#1e2024",

    "text_primary": "#e7e9ec",
    "text_secondary": "#858b95",
    "text_disabled": "#484d55",

    "accent": "#2dd4bf",
    "accent_hover": "#5eead4",
    "accent_pressed": "#14b8a6",

    "success": "#34d399",
    "error": "#f87171",
    "warning": "#fbbf24",
    "neutral": "#71717a",

    "eval_positive": "#34d399",
    "eval_negative": "#f87171",
    "eval_neutral": "#858b95",

    "table_header": "#101113",
    "table_row_alt": "#0d0e10",
    "table_row": "#101113",
    "table_selection": "#2dd4bf",
}

_ASSETS = os.path.join(
    getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))),
    "assets",
).replace("\\", "/")

_TEMPLATE = """
QMainWindow, QWidget#centralWidget {
    background-color: #0a0a0b;
}

QWidget {
    background-color: transparent;
    color: #e7e9ec;
    font-family: "Segoe UI Variable Text", "Segoe UI", "Arial", sans-serif;
    font-size: 13px;
}

QFrame#card {
    background-color: #101113;
    border: 1px solid #1b1d21;
    border-radius: 12px;
}

QFrame#sep {
    background-color: #1e2024;
    border: none;
}

QLabel {
    color: #e7e9ec;
    font-size: 13px;
    background-color: transparent;
}

QLabel#title {
    font-size: 10px;
    font-weight: 700;
    color: #6f7680;
    padding-bottom: 1px;
}

QLabel#muted {
    color: #6f7680;
    font-size: 12px;
}

QLabel#metricLabel {
    color: #5f6670;
    font-size: 10px;
    font-weight: 700;
}

QLabel#statusRunning {
    color: #34d399;
    font-weight: 600;
}

QLabel#statusInactive {
    color: #f87171;
    font-weight: 600;
}

QLabel#evalPositive {
    color: #34d399;
    font-weight: 600;
}

QLabel#evalNegative {
    color: #f87171;
    font-weight: 600;
}

QLabel#evalNeutral {
    color: #858b95;
    font-weight: 600;
}

QPushButton {
    background-color: #17181b;
    color: #e7e9ec;
    border: 1px solid #24262b;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 500;
    min-height: 18px;
}

QPushButton:hover {
    background-color: #1d1f23;
    border-color: #303339;
}

QPushButton:pressed {
    background-color: #121316;
}

QPushButton:disabled {
    background-color: #0e0f11;
    color: #484d55;
    border-color: #191a1d;
}

QPushButton#primary {
    background-color: #2dd4bf;
    color: #042f2e;
    border: 1px solid #2dd4bf;
    font-weight: 700;
}

QPushButton#primary:hover {
    background-color: #5eead4;
    border-color: #5eead4;
}

QPushButton#primary:pressed {
    background-color: #14b8a6;
    border-color: #14b8a6;
}

QPushButton#primary:disabled {
    background-color: #12302d;
    color: #3c6a65;
    border-color: #12302d;
}

QPushButton#danger {
    background-color: #ef4444;
    color: #ffffff;
    border: 1px solid #ef4444;
    font-weight: 700;
}

QPushButton#danger:hover {
    background-color: #f87171;
    border-color: #f87171;
}

QPushButton#danger:pressed {
    background-color: #dc2626;
    border-color: #dc2626;
}

QRadioButton, QCheckBox {
    color: #d5d8dd;
    spacing: 10px;
    font-size: 13px;
    padding: 2px 0;
}

QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border: none;
    background: transparent;
    image: url("__ASSETS__/radio_off.png");
}

QRadioButton::indicator:hover {
    image: url("__ASSETS__/radio_off.png");
}

QRadioButton::indicator:checked {
    image: url("__ASSETS__/radio_on.png");
}

QCheckBox::indicator:hover {
    border-color: #4a515c;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1.5px solid #34383f;
    background-color: #17181b;
}

QCheckBox::indicator:checked {
    background-color: #2dd4bf;
    border-color: #2dd4bf;
    image: url("__ASSETS__/check.png");
}

QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {
    background-color: #0e0f11;
    border-color: #191a1d;
}

QSlider::groove:horizontal {
    height: 3px;
    background-color: #22252a;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    width: 12px;
    height: 12px;
    margin: -5px 0;
    background-color: #e7e9ec;
    border: none;
    border-radius: 6px;
}

QSlider::handle:horizontal:hover {
    background-color: #2dd4bf;
}

QSlider::handle:horizontal:disabled {
    background-color: #484d55;
}

QSlider::sub-page:horizontal {
    background-color: #2dd4bf;
    border-radius: 2px;
}

QSlider::sub-page:horizontal:disabled {
    background-color: #24262b;
}

QSpinBox, QDoubleSpinBox {
    background-color: #17181b;
    color: #e7e9ec;
    border: 1px solid #24262b;
    border-radius: 7px;
    padding: 6px 8px;
    padding-right: 22px;
    font-size: 13px;
    min-width: 62px;
    selection-background-color: #2dd4bf;
}

QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #2dd4bf;
}

QSpinBox:disabled, QDoubleSpinBox:disabled {
    color: #484d55;
    background-color: #0e0f11;
    border-color: #191a1d;
}

QSpinBox::up-button, QDoubleSpinBox::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 18px;
    border: none;
    border-left: 1px solid #24262b;
    border-top-right-radius: 7px;
    background-color: transparent;
}

QSpinBox::down-button, QDoubleSpinBox::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 18px;
    border: none;
    border-left: 1px solid #24262b;
    border-bottom-right-radius: 7px;
    background-color: transparent;
}

QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: #22252a;
}

QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {
    image: url("__ASSETS__/chevron_up.png");
    width: 10px;
    height: 10px;
}

QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
    image: url("__ASSETS__/chevron_down.png");
    width: 10px;
    height: 10px;
}

QSpinBox::up-arrow:disabled, QSpinBox::down-arrow:disabled {
    image: none;
}

QLineEdit {
    background-color: #17181b;
    color: #e7e9ec;
    border: 1px solid #24262b;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 13px;
    selection-background-color: #2dd4bf;
}

QLineEdit:focus {
    border-color: #2dd4bf;
}

QTableWidget {
    background-color: transparent;
    gridline-color: transparent;
    border: none;
    font-size: 13px;
    outline: none;
}

QTableWidget::item {
    color: #d5d8dd;
    padding: 6px;
    border: none;
}

QTableWidget::item:selected {
    background-color: #15302d;
    color: #e7e9ec;
}

QTableWidget::item:alternate {
    background-color: #0d0e10;
}

QHeaderView::section {
    background-color: transparent;
    color: #5f6670;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #1b1d21;
    font-weight: 700;
    font-size: 10px;
}

QTableCornerButton::section {
    background-color: transparent;
    border: none;
}

QScrollArea {
    background: transparent;
    border: none;
}

QScrollBar:vertical {
    background-color: transparent;
    width: 6px;
    margin: 2px 0;
}

QScrollBar::handle:vertical {
    background-color: #26292e;
    border-radius: 3px;
    min-height: 28px;
}

QScrollBar::handle:vertical:hover {
    background-color: #383c43;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background-color: transparent;
}

QScrollBar:horizontal {
    background-color: transparent;
    height: 6px;
    margin: 0 2px;
}

QScrollBar::handle:horizontal {
    background-color: #26292e;
    border-radius: 3px;
    min-width: 28px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #383c43;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background-color: transparent;
}

QProgressBar {
    background-color: #17181b;
    border: 1px solid #24262b;
    border-radius: 7px;
    height: 18px;
    text-align: center;
    color: #e7e9ec;
    font-weight: 600;
}

QProgressBar::chunk {
    background-color: #2dd4bf;
    border-radius: 6px;
}

QMessageBox {
    background-color: #101113;
}

QMessageBox QLabel {
    color: #e7e9ec;
}

QMessageBox QPushButton {
    min-width: 80px;
}

QToolTip {
    background-color: #17181b;
    color: #e7e9ec;
    border: 1px solid #24262b;
    border-radius: 6px;
    padding: 5px 8px;
}

QGroupBox {
    font-weight: 600;
    border: 1px solid #1b1d21;
    border-radius: 10px;
    margin-top: 12px;
    padding-top: 12px;
}

QGroupBox::title {
    color: #6f7680;
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
}

QFileDialog {
    background-color: #101113;
}

QProgressDialog {
    background-color: #101113;
}
"""

MAIN_STYLESHEET = _TEMPLATE.replace("__ASSETS__", _ASSETS)
