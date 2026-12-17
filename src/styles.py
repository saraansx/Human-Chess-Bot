COLORS = {
    "background": "#0b0c0e",
    "surface": "#131518",
    "surface_hover": "#1a1d22",
    "surface_border": "#22262d",

    "text_primary": "#e8eaed",
    "text_secondary": "#8b93a1",
    "text_disabled": "#4b515c",

    "accent": "#2dd4bf",
    "accent_hover": "#5eead4",
    "accent_pressed": "#14b8a6",

    "success": "#34d399",
    "error": "#f87171",
    "warning": "#fbbf24",
    "neutral": "#71717a",

    "eval_positive": "#34d399",
    "eval_negative": "#f87171",
    "eval_neutral": "#8b93a1",

    "table_header": "#131518",
    "table_row_alt": "#101216",
    "table_row": "#131518",
    "table_selection": "#2dd4bf",
}

MAIN_STYLESHEET = """
QMainWindow, QWidget#centralWidget {
    background-color: #0b0c0e;
}

QWidget {
    background-color: transparent;
    color: #e8eaed;
    font-family: "Segoe UI Variable", "Segoe UI", "Arial", sans-serif;
    font-size: 13px;
}

QFrame#card {
    background-color: #131518;
    border: 1px solid #22262d;
    border-radius: 10px;
}

QFrame#sep {
    background-color: #22262d;
    border: none;
}

QLabel {
    color: #e8eaed;
    font-size: 13px;
    background-color: transparent;
}

QLabel#title {
    font-size: 11px;
    font-weight: 700;
    color: #8b93a1;
    padding-bottom: 2px;
}

QLabel#muted {
    color: #7d8590;
    font-size: 12px;
}

QLabel#metricLabel {
    color: #6f7785;
    font-size: 11px;
    font-weight: 600;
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
    color: #8b93a1;
    font-weight: 600;
}

QPushButton {
    background-color: #191c21;
    color: #e8eaed;
    border: 1px solid #262a32;
    border-radius: 7px;
    padding: 9px 14px;
    font-size: 13px;
    font-weight: 500;
    min-height: 18px;
}

QPushButton:hover {
    background-color: #20242b;
    border-color: #323844;
}

QPushButton:pressed {
    background-color: #14171b;
}

QPushButton:disabled {
    background-color: #111317;
    color: #4b515c;
    border-color: #1c1f25;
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
    background-color: #16302e;
    color: #3f6b66;
    border-color: #16302e;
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
    color: #d7dbe0;
    spacing: 9px;
    font-size: 13px;
    padding: 3px 0;
}

QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 1.5px solid #303540;
    background-color: #191c21;
}

QRadioButton::indicator:hover, QCheckBox::indicator:hover {
    border-color: #465063;
}

QRadioButton::indicator:checked {
    border: 5px solid #2dd4bf;
    background-color: #0b0c0e;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1.5px solid #303540;
    background-color: #191c21;
}

QCheckBox::indicator:checked {
    background-color: #2dd4bf;
    border-color: #2dd4bf;
}

QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {
    background-color: #111317;
    border-color: #1c1f25;
}

QSlider::groove:horizontal {
    height: 4px;
    background-color: #22262d;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    width: 14px;
    height: 14px;
    margin: -6px 0;
    background-color: #e8eaed;
    border: 1px solid #0b0c0e;
    border-radius: 8px;
}

QSlider::handle:horizontal:hover {
    background-color: #2dd4bf;
}

QSlider::handle:horizontal:disabled {
    background-color: #4b515c;
}

QSlider::sub-page:horizontal {
    background-color: #2dd4bf;
    border-radius: 2px;
}

QSlider::sub-page:horizontal:disabled {
    background-color: #2a3038;
}

QSpinBox, QDoubleSpinBox {
    background-color: #191c21;
    color: #e8eaed;
    border: 1px solid #262a32;
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 13px;
    min-width: 68px;
    selection-background-color: #2dd4bf;
}

QSpinBox:focus, QDoubleSpinBox:focus {
    border-color: #2dd4bf;
}

QSpinBox:disabled, QDoubleSpinBox:disabled {
    color: #4b515c;
    background-color: #111317;
    border-color: #1c1f25;
}

QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    background-color: transparent;
    border: none;
    width: 16px;
}

QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: #262a32;
}

QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {
    image: none;
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-bottom: 4px solid #8b93a1;
    width: 0;
    height: 0;
}

QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
    image: none;
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-top: 4px solid #8b93a1;
    width: 0;
    height: 0;
}

QLineEdit {
    background-color: #191c21;
    color: #e8eaed;
    border: 1px solid #262a32;
    border-radius: 6px;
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
    color: #d7dbe0;
    padding: 6px;
    border: none;
}

QTableWidget::item:selected {
    background-color: #1d3a38;
    color: #e8eaed;
}

QTableWidget::item:alternate {
    background-color: #101216;
}

QHeaderView::section {
    background-color: transparent;
    color: #6f7785;
    padding: 6px;
    border: none;
    border-bottom: 1px solid #22262d;
    font-weight: 600;
    font-size: 11px;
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
    background-color: #2a2f38;
    border-radius: 3px;
    min-height: 28px;
}

QScrollBar::handle:vertical:hover {
    background-color: #3d4452;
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
    background-color: #2a2f38;
    border-radius: 3px;
    min-width: 28px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #3d4452;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background-color: transparent;
}

QProgressBar {
    background-color: #191c21;
    border: 1px solid #262a32;
    border-radius: 6px;
    height: 18px;
    text-align: center;
    color: #e8eaed;
    font-weight: 600;
}

QProgressBar::chunk {
    background-color: #2dd4bf;
    border-radius: 5px;
}

QMessageBox {
    background-color: #131518;
}

QMessageBox QLabel {
    color: #e8eaed;
}

QMessageBox QPushButton {
    min-width: 80px;
}

QToolTip {
    background-color: #191c21;
    color: #e8eaed;
    border: 1px solid #262a32;
    border-radius: 6px;
    padding: 5px 8px;
}

QGroupBox {
    font-weight: 600;
    border: 1px solid #22262d;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 12px;
}

QGroupBox::title {
    color: #8b93a1;
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
}

QFileDialog {
    background-color: #131518;
}

QProgressDialog {
    background-color: #131518;
}
"""
