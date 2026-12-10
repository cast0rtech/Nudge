"""
Main Window for ZeitTrack / Nudge.
Provides sidebar navigation, live digital clock, PC/SC NFC reader worker, and live i18n.
"""

from datetime import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QStackedWidget, QFrame
)
from PyQt6.QtCore import Qt, QTimer

from src.database import Database
from src.styles import DARK_THEME
from src.i18n import tr, get_weekdays, get_months
from src.nfc_reader import NFCReaderWorker
from src.ui.terminal_tab import TerminalTab
from src.ui.log_tab import LogTab
from src.ui.employees_tab import EmployeesTab
from src.ui.reports_tab import ReportsTab
from src.ui.settings_tab import SettingsTab

class MainWindow(QMainWindow):
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.resize(1180, 780)
        self.setMinimumSize(960, 640)
        self.setStyleSheet(DARK_THEME)

        self.init_ui()
        self.retranslate_ui()
        self.init_clock()
        self.init_nfc_reader()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── Sidebar ──
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 16)
        sidebar_layout.setSpacing(0)

        lbl_logo = QLabel("Zeit<span style='color:#3d7fff;'>Track</span>")
        lbl_logo.setObjectName("logoLabel")
        self.lbl_sub = QLabel()
        self.lbl_sub.setObjectName("logoSub")
        sidebar_layout.addWidget(lbl_logo)
        sidebar_layout.addWidget(self.lbl_sub)

        div = QFrame()
        div.setStyleSheet("background-color: #2a3045; max-height: 1px;")
        sidebar_layout.addWidget(div)

        self.nav_menu = QListWidget()
        self.nav_menu.setObjectName("navMenu")
        for _ in range(5):
            self.nav_menu.addItem(QListWidgetItem(""))

        self.nav_menu.setCurrentRow(0)
        self.nav_menu.currentRowChanged.connect(self.on_nav_changed)
        sidebar_layout.addWidget(self.nav_menu)

        sidebar_layout.addStretch()

        footer = QFrame()
        footer.setStyleSheet("border-top: 1px solid #2a3045; padding: 14px 18px 0 18px;")
        v_footer = QVBoxLayout(footer)
        v_footer.setContentsMargins(0, 0, 0, 0)
        v_footer.setSpacing(3)

        self.lbl_clock = QLabel("00:00:00")
        self.lbl_clock.setObjectName("clockLabel")
        self.lbl_date = QLabel("")
        self.lbl_date.setObjectName("clockDateLabel")

        v_footer.addWidget(self.lbl_clock)
        v_footer.addWidget(self.lbl_date)
        sidebar_layout.addWidget(footer)

        main_layout.addWidget(sidebar)

        # ── Content Pages ──
        self.stack = QStackedWidget()

        self.tab_terminal = TerminalTab(self.db)
        self.tab_log = LogTab(self.db)
        self.tab_employees = EmployeesTab(self.db)
        self.tab_reports = ReportsTab(self.db)
        self.tab_settings = SettingsTab(self.db)

        self.stack.addWidget(self.tab_terminal)
        self.stack.addWidget(self.tab_log)
        self.stack.addWidget(self.tab_employees)
        self.stack.addWidget(self.tab_reports)
        self.stack.addWidget(self.tab_settings)

        main_layout.addWidget(self.stack)

        # Connect inter-tab signals
        self.tab_terminal.entry_updated.connect(self.tab_log.refresh_table)
        self.tab_terminal.entry_updated.connect(self.tab_employees.refresh_table)

        self.tab_log.data_changed.connect(self.tab_terminal.refresh_recent_logs)
        self.tab_log.data_changed.connect(self.tab_employees.refresh_table)

        self.tab_employees.employees_changed.connect(self.tab_log.refresh_table)
        self.tab_employees.employees_changed.connect(self.tab_reports.refresh_dropdowns)

        self.tab_settings.language_changed.connect(self.on_language_changed)
        self.tab_settings.reader_changed.connect(self.on_reader_changed)

    def retranslate_ui(self):
        self.setWindowTitle(tr("app_title"))
        self.lbl_sub.setText(tr("logo_sub"))

        nav_keys = ["nav_terminal", "nav_log", "nav_employees", "nav_reports", "nav_settings"]
        for i, key in enumerate(nav_keys):
            item = self.nav_menu.item(i)
            if item:
                item.setText(tr(key))

        self.tab_terminal.retranslate_ui()
        self.tab_log.retranslate_ui()
        self.tab_employees.retranslate_ui()
        self.tab_reports.retranslate_ui()
        self.tab_settings.retranslate_ui()
        self.update_clock()

    def on_language_changed(self, _lang: str):
        self.retranslate_ui()

    def init_nfc_reader(self):
        preferred = self.db.get_setting("nfc_reader", "")
        self.nfc_worker = NFCReaderWorker(preferred_reader=preferred, parent=self)
        self.nfc_worker.tag_scanned.connect(self.on_hardware_tag_scanned)
        self.nfc_worker.status_changed.connect(self.tab_terminal.update_reader_status)
        self.nfc_worker.start()

    def on_reader_changed(self, reader_name: str):
        if hasattr(self, "nfc_worker") and self.nfc_worker:
            self.nfc_worker.set_preferred_reader(reader_name)

    def on_hardware_tag_scanned(self, uid: str):
        # Switch to terminal tab if not currently on it, or process directly
        if self.stack.currentIndex() != 0:
            self.nav_menu.setCurrentRow(0)
        self.tab_terminal.on_hardware_tag_scanned(uid)

    def on_nav_changed(self, row: int):
        self.stack.setCurrentIndex(row)
        if row == 0:
            self.tab_terminal.focus_input()
        elif row == 1:
            self.tab_log.refresh_table()
        elif row == 2:
            self.tab_employees.refresh_table()
        elif row == 3:
            self.tab_reports.refresh_dropdowns()
            self.tab_reports.generate_manual_preview()
        elif row == 4:
            self.tab_settings.refresh_nfc_readers()

    def init_clock(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

    def update_clock(self):
        now = datetime.now()
        self.lbl_clock.setText(now.strftime("%H:%M:%S"))
        weekdays = get_weekdays()
        months = get_months()
        day_str = weekdays[now.weekday()]
        month_str = months[now.month - 1]
        self.lbl_date.setText(f"{day_str}, {now.day}. {month_str}")

    def closeEvent(self, event):
        if hasattr(self, "nfc_worker") and self.nfc_worker:
            self.nfc_worker.stop()
        super().closeEvent(event)
