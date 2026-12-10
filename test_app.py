"""
Verification test suite for ZeitTrack calculations, database, and PDF report generation.
"""

import os
import sys
from datetime import datetime, date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.database import Database
from src.calculations import calculate_entry_durations, format_minutes_hhmm, get_week_bounds
from src.pdf_generator import PDFReportGenerator

def test_calculations():
    print("[1/3] Testing Calculations...")
    # Case 1: Entry at 08:00, Exit at 17:00 (9 hours = 540 min)
    # Default lunch break = 60 min, morning break = 0
    # Net hours should be 540 - 60 = 480 min (8h 00m)
    entry1 = {
        "clock_in": "2026-11-17T08:00:00",
        "clock_out": "2026-11-17T17:00:00",
        "lunch_break_minutes": 60,
        "morning_break_enabled": 0
    }
    calc1 = calculate_entry_durations(entry1)
    assert calc1["gross_minutes"] == 540, f"Expected 540, got {calc1['gross_minutes']}"
    assert calc1["lunch_break_minutes"] == 60
    assert calc1["morning_break_minutes"] == 0
    assert calc1["net_minutes"] == 480, f"Expected 480, got {calc1['net_minutes']}"
    assert calc1["net_str"] == "8h 00m"

    # Case 2: Entry at 08:00, Exit at 17:00 (540 min)
    # Lunch break = 60 min, Morning 9:00 break enabled = 30 min (Total break = 90 min)
    # Net hours should be 540 - 90 = 450 min (7h 30m)
    entry2 = {
        "clock_in": "2026-11-17T08:00:00",
        "clock_out": "2026-11-17T17:00:00",
        "lunch_break_minutes": 60,
        "morning_break_enabled": 1
    }
    calc2 = calculate_entry_durations(entry2)
    assert calc2["morning_break_minutes"] == 30
    assert calc2["total_break_minutes"] == 90
    assert calc2["net_minutes"] == 450, f"Expected 450, got {calc2['net_minutes']}"
    assert calc2["net_str"] == "7h 30m"

    # Case 3: Custom lunch break per person = 45 min, Morning break enabled = 30 min
    # Total break = 75 min. 540 - 75 = 465 min (7h 45m)
    entry3 = {
        "clock_in": "2026-11-17T08:00:00",
        "clock_out": "2026-11-17T17:00:00",
        "lunch_break_minutes": 45,
        "morning_break_enabled": 1
    }
    calc3 = calculate_entry_durations(entry3)
    assert calc3["total_break_minutes"] == 75
    assert calc3["net_minutes"] == 465
    assert calc3["net_str"] == "7h 45m"

    print(" -> Calculations test PASSED!")

def test_database_and_pdf():
    print("[2/3] Testing Database and PDF generation...")
    test_db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_db.db")
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

    db = Database(test_db_path)
    db.seed_demo_data()

    employees = db.get_employees()
    assert len(employees) >= 3, "Demo employees should be seeded"

    entries = db.get_entries()
    assert len(entries) >= 3, "Demo entries should be seeded"

    # Test PDF generation
    gen = PDFReportGenerator(company_name="ZeitTrack Test GmbH")
    test_pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_report.pdf")
    gen.generate_employee_report(
        output_filepath=test_pdf_path,
        employee=employees[0],
        entries=entries,
        report_title="Reporte de Prueba",
        period_str="Noviembre 2026"
    )
    assert os.path.exists(test_pdf_path), "Test PDF must be created"
    assert os.path.getsize(test_pdf_path) > 1000, "Test PDF must not be empty"

    # Test weekly batch generator
    target_d = date.today()
    auto_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_weekly_reports")
    weekly_results = gen.generate_all_weekly_reports(
        target_week_date=target_d,
        employees=employees,
        get_entries_fn=db.get_entries,
        output_base_dir=auto_dir
    )
    assert len(weekly_results) > 0, "Should generate weekly reports"
    for r in weekly_results:
        assert os.path.exists(r["filepath"]), f"Weekly report file must exist: {r['filepath']}"

    print(f" -> Database & PDF test PASSED! ({len(weekly_results)} weekly PDFs generated)")

def test_ui_import():
    print("[3/3] Testing PyQt6 UI imports and setup...")
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    from src.ui.main_window import MainWindow
    test_db = Database()
    window = MainWindow(test_db)
    assert window is not None
    window.close()
    print(" -> UI import & initialization PASSED!")

def test_i18n_and_nfc():
    print("[4/4] Testing i18n translations and NFC reader module...")
    from src.i18n import TRANSLATIONS, set_language, tr
    de_keys = set(TRANSLATIONS["de"].keys())
    es_keys = set(TRANSLATIONS["es"].keys())
    en_keys = set(TRANSLATIONS["en"].keys())
    assert de_keys == es_keys, f"DE vs ES key mismatch: {de_keys ^ es_keys}"
    assert de_keys == en_keys, f"DE vs EN key mismatch: {de_keys ^ en_keys}"

    set_language("de")
    assert tr("term_ready") == "Bereit zum Lesen"
    set_language("es")
    assert tr("term_ready") == "Listo para escanear"
    set_language("en")
    assert tr("term_ready") == "Ready to scan"

    from src.nfc_reader import select_preferred_reader
    sel = select_preferred_reader(["ACS ACR1552 1S CL Reader SAM 0", "ACS ACR1552 1S CL Reader PICC 0"])
    assert sel == "ACS ACR1552 1S CL Reader PICC 0", f"Expected PICC reader, got {sel}"
    print(" -> i18n & NFC reader selection PASSED!")

if __name__ == "__main__":
    test_calculations()
    test_database_and_pdf()
    test_ui_import()
    test_i18n_and_nfc()
    print("\nALL VERIFICATION TESTS COMPLETED SUCCESSFULLY! 🎉")
