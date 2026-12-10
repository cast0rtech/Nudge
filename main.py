"""
ZeitTrack — NFC Zeiterfassung & Control Horario
Portable Windows Application.
Entry point.
"""

import sys
import os

# Ensure project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from src.database import Database
from src.i18n import set_language
from src.ui.main_window import MainWindow

def main():
    # Enable High DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("ZeitTrack NFC")
    app.setOrganizationName("ZeitTrack")

    # Initialize Database & Seed demo data if first run
    db = Database()
    db.seed_demo_data()

    # Load configured language before building UI
    set_language(db.get_setting("language", "de"))

    window = MainWindow(db)
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
