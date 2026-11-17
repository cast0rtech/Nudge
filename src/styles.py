"""
Modern Styling and Themes for ZeitTrack / Nudge.
Matches the sleek dark and light aesthetics from the ZeitTrack UI design.
"""

DARK_THEME = """
QWidget {
    background-color: #0f1117;
    color: #e8ecf4;
    font-family: 'Segoe UI', 'Inter', system-ui, sans-serif;
    font-size: 13px;
}

/* ── Sidebar ── */
#sidebar {
    background-color: #181c27;
    border-right: 1px solid #2a3045;
}

#logoLabel {
    font-size: 18px;
    font-weight: bold;
    color: #ffffff;
    padding: 18px 16px 4px 16px;
}
#logoSub {
    font-size: 11px;
    color: #8b95ab;
    padding: 0 16px 16px 16px;
}

QListWidget#navMenu {
    background-color: transparent;
    border: none;
    outline: none;
    padding-top: 10px;
}
QListWidget#navMenu::item {
    padding: 12px 18px;
    color: #8b95ab;
    font-size: 13px;
    font-weight: 500;
    border-left: 3px solid transparent;
}
QListWidget#navMenu::item:hover {
    background-color: #1f2535;
    color: #ffffff;
}
QListWidget#navMenu::item:selected {
    background-color: rgba(61, 127, 255, 0.15);
    color: #3d7fff;
    border-left: 3px solid #3d7fff;
    font-weight: 600;
}

#clockLabel {
    font-family: 'JetBrains Mono', 'Consolas', monospace;
    font-size: 22px;
    font-weight: bold;
    color: #ffffff;
}
#clockDateLabel {
    font-size: 11px;
    color: #8b95ab;
}

/* ── Content Panes ── */
QScrollArea {
    border: none;
    background-color: #0f1117;
}

#pageTitle {
    font-size: 22px;
    font-weight: bold;
    color: #ffffff;
}
#pageSubtitle {
    font-size: 13px;
    color: #8b95ab;
    margin-bottom: 12px;
}

/* ── Cards & Surfaces ── */
QFrame.card {
    background-color: #181c27;
    border: 1px solid #2a3045;
    border-radius: 10px;
    padding: 16px;
}
QFrame.statCard {
    background-color: #181c27;
    border: 1px solid #2a3045;
    border-radius: 10px;
    padding: 14px 18px;
}
.statTitle {
    font-size: 11px;
    font-weight: 600;
    color: #8b95ab;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.statNumber {
    font-family: 'JetBrains Mono', 'Consolas', monospace;
    font-size: 26px;
    font-weight: bold;
    color: #ffffff;
    margin-top: 4px;
}

/* ── NFC Ring / Terminal Box ── */
#terminalBox {
    background-color: #181c27;
    border: 2px solid #2a3045;
    border-radius: 16px;
    padding: 24px;
}
#nfcRingLabel {
    background-color: #1f2535;
    border: 3px solid #3d7fff;
    border-radius: 45px;
    font-size: 34px;
    qproperty-alignment: AlignCenter;
}
#nfcStatusLabel {
    font-size: 16px;
    font-weight: bold;
    color: #ffffff;
}
#nfcHintLabel {
    font-size: 12px;
    color: #8b95ab;
}

/* ── Buttons ── */
QPushButton {
    background-color: #1f2535;
    color: #e8ecf4;
    border: 1px solid #2a3045;
    border-radius: 7px;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 12.5px;
}
QPushButton:hover {
    background-color: #272f42;
    border-color: #3d7fff;
    color: #ffffff;
}
QPushButton:pressed {
    background-color: #181c27;
}

QPushButton.primary {
    background-color: #3d7fff;
    color: #ffffff;
    border: none;
}
QPushButton.primary:hover {
    background-color: #4f8cff;
}
QPushButton.primary:pressed {
    background-color: #2a6ae0;
}

QPushButton.success {
    background-color: #166534;
    color: #4ade80;
    border: 1px solid #22c55e;
}
QPushButton.success:hover {
    background-color: #22c55e;
    color: #ffffff;
}

QPushButton.danger {
    background-color: rgba(239, 68, 68, 0.15);
    color: #ef4444;
    border: 1px solid #ef4444;
}
QPushButton.danger:hover {
    background-color: #ef4444;
    color: #ffffff;
}

/* ── Inputs & Controls ── */
QLineEdit, QComboBox, QDateEdit, QSpinBox {
    background-color: #1f2535;
    color: #e8ecf4;
    border: 1px solid #2a3045;
    border-radius: 7px;
    padding: 7px 12px;
    font-size: 13px;
    selection-background-color: #3d7fff;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {
    border: 1px solid #3d7fff;
}
QComboBox::drop-down {
    border: none;
    padding-right: 8px;
}
QComboBox QAbstractItemView {
    background-color: #181c27;
    border: 1px solid #2a3045;
    selection-background-color: #3d7fff;
    selection-color: #ffffff;
    color: #e8ecf4;
}

/* ── Tables ── */
QTableWidget {
    background-color: #181c27;
    border: 1px solid #2a3045;
    border-radius: 10px;
    gridline-color: #232a3d;
    selection-background-color: #263352;
    selection-color: #ffffff;
    font-size: 13px;
}
QTableWidget::item {
    padding: 8px 12px;
    border-bottom: 1px solid #232a3d;
}
QTableWidget::item:selected {
    background-color: #263352;
}
QHeaderView::section {
    background-color: #1f2535;
    color: #8b95ab;
    font-weight: 600;
    font-size: 12px;
    border: none;
    border-bottom: 1px solid #2a3045;
    padding: 9px 12px;
}

/* ── CheckBox ── */
QCheckBox {
    spacing: 8px;
    font-size: 13px;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid #2a3045;
    background-color: #1f2535;
}
QCheckBox::indicator:checked {
    background-color: #3d7fff;
    border-color: #3d7fff;
    image: none;
}

/* ── Scrollbars ── */
QScrollBar:vertical {
    border: none;
    background-color: #0f1117;
    width: 8px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background-color: #2a3045;
    min-height: 25px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background-color: #3d7fff;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* ── Dialogs ── */
QDialog {
    background-color: #181c27;
    color: #e8ecf4;
}
"""
