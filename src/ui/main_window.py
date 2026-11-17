"""
Main Window for ZeitTrack / Nudge.
Provides sidebar navigation, live digital clock, and tab switching.
"""

from datetime import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QStackedWidget, QFrame
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon

from src.database import Database
from src.styles import DARK_THEME
from src.ui.terminal_tab import TerminalTab
from src.ui.log_tab import LogTab
from src.ui.employees_tab import EmployeesTab
from src.ui.reports_tab import ReportsTab
from src.ui.settings_tab import SettingsTab

class MainWindow(QMainWindow):
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.setWindowTitle("ZeitTrack — NFC Zeiterfassung & Control Horario")
        self.resize(1180, 780)
        self.setMinimumSize(960, 640)

        # Apply dark theme
        self.setStyleSheet(DARK_THEME)

        self.init_ui()
        self.init_clock()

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

        # Logo
        lbl_logo = QLabel("Zeit<span style='color:#3d7fff;'>Track</span>")
        lbl_logo.setObjectName("logoLabel")
        lbl_sub = QLabel("NFC Zeiterfassung")
        lbl_sub.setObjectName("logoSub")
        sidebar_layout.addWidget(lbl_logo)
        sidebar_layout.addWidget(lbl_sub)

        # Divider line
        div = QFrame()
        div.setStyleSheet("background-color: #2a3045; max-height: 1px;")
        sidebar_layout.addWidget(div)

        # Navigation List
        self.nav_menu = QListWidget()
        self.nav_menu.setObjectName("navMenu")

        nav_items = [
            ("📡  NFC Terminal", 0),
            ("📋  Stempellog", 1),
            ("👥  Mitarbeiter", 2),
            ("📊  Reports & PDFs", 3),
            ("⚙️  Einstellungen", 4),
        ]

        for text, _ in nav_items:
            item = QListWidgetItem(text)
            self.nav_menu.addItem(item)

        self.nav_menu.setCurrentRow(0)
        self.nav_menu.currentRowChanged.connect(self.on_nav_changed)
        sidebar_layout.addWidget(self.nav_menu)

        sidebar_layout.addStretch()

        # Sidebar Footer: Live Clock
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

        # ── Content Pages (Stacked Widget) ──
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

    def init_clock(self):
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_clock)
        self.timer.start(1000)
        self.update_clock()

    def update_clock(self):
        now = datetime.now()
        self.lbl_clock.setText(now.strftime("%H:%M:%S"))
        # Weekday and date
        weekdays = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        months = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        day_str = weekdays[now.weekday()]
        month_str = months[now.month - 1]
        self.lbl_date.setText(f"{day_str}, {now.day} de {month_str}")
