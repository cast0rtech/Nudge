"""
Database module for ZeitTrack / Nudge NFC Zeiterfassung.
Manages SQLite connection, schema creation, employees, logs, and settings.
"""

import os
import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional

def get_db_path() -> str:
    # Store database in the current application directory for 100% portability
    app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(app_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "zeittrack.db")

class Database:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or get_db_path()
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Employees table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    uid TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    company TEXT NOT NULL,
                    email TEXT,
                    default_lunch_break_minutes INTEGER DEFAULT 60,
                    default_morning_break INTEGER DEFAULT 0,
                    active INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL
                )
            """)

            # Time entries (Stempellog)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS time_entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employee_id INTEGER NOT NULL,
                    clock_in TEXT NOT NULL,
                    clock_out TEXT,
                    lunch_break_minutes INTEGER DEFAULT 60,
                    morning_break_enabled INTEGER DEFAULT 0,
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (employee_id) REFERENCES employees (id) ON DELETE CASCADE
                )
            """)

            # Settings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)

            # Default settings
            default_settings = {
                "company_name": "ZeitTrack Systems",
                "reports_folder": os.path.join(os.path.dirname(self.db_path), "reportes"),
                "auto_reports_folder": os.path.join(os.path.dirname(self.db_path), "reportes_semanales"),
                "language": "de",  # 'de', 'es', or 'en'
                "theme": "dark",
                "auto_weekly_reports": "1",
                "nfc_reader": ""
            }
            for k, v in default_settings.items():
                cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
            
            conn.commit()

    # ── Settings ──
    def get_setting(self, key: str, default: str = "") -> str:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
            row = cursor.fetchone()
            return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value))
            )
            conn.commit()

    # ── Employees ──
    def get_employees(self, active_only: bool = True) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM employees" + (" WHERE active = 1" if active_only else "") + " ORDER BY name ASC"
            cursor.execute(query)
            return [dict(row) for row in cursor.fetchall()]

    def get_employee_by_id(self, emp_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM employees WHERE id = ?", (emp_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_employee_by_uid(self, uid: str) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM employees WHERE UPPER(uid) = UPPER(?) AND active = 1", (uid.strip(),))
            row = cursor.fetchone()
            return dict(row) if row else None

    def add_employee(self, uid: str, name: str, company: str, email: str = "",
                     lunch_break: int = 60, morning_break: int = 0) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute("""
                INSERT INTO employees (uid, name, company, email, default_lunch_break_minutes, default_morning_break, active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """, (uid.strip().upper(), name.strip(), company.strip(), email.strip(), lunch_break, morning_break, now))
            conn.commit()
            return cursor.lastrowid

    def update_employee(self, emp_id: int, uid: str, name: str, company: str, email: str = "",
                        lunch_break: int = 60, morning_break: int = 0):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE employees
                SET uid = ?, name = ?, company = ?, email = ?, default_lunch_break_minutes = ?, default_morning_break = ?
                WHERE id = ?
            """, (uid.strip().upper(), name.strip(), company.strip(), email.strip(), lunch_break, morning_break, emp_id))
            conn.commit()

    def delete_employee(self, emp_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE employees SET active = 0 WHERE id = ?", (emp_id,))
            conn.commit()

    # ── Time Entries (Stempellog) ──
    def get_open_entry(self, employee_id: int) -> Optional[Dict[str, Any]]:
        """Check if employee currently has an unclosed clock_in."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM time_entries WHERE employee_id = ? AND clock_out IS NULL ORDER BY id DESC LIMIT 1",
                (employee_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def clock_in(self, employee_id: int, custom_time: Optional[datetime] = None) -> Dict[str, Any]:
        """Clock in an employee, assigning default breaks from their profile."""
        emp = self.get_employee_by_id(employee_id)
        lunch_break = emp["default_lunch_break_minutes"] if emp else 60
        morning_break = emp["default_morning_break"] if emp else 0
        now = (custom_time or datetime.now()).isoformat()

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO time_entries (employee_id, clock_in, clock_out, lunch_break_minutes, morning_break_enabled, notes, created_at)
                VALUES (?, ?, NULL, ?, ?, '', ?)
            """, (employee_id, now, lunch_break, morning_break, now))
            entry_id = cursor.lastrowid
            conn.commit()
            return self.get_entry_by_id(entry_id)

    def clock_out(self, entry_id: int, custom_time: Optional[datetime] = None) -> Dict[str, Any]:
        """Clock out an open entry."""
        now = (custom_time or datetime.now()).isoformat()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE time_entries SET clock_out = ? WHERE id = ?", (now, entry_id))
            conn.commit()
            return self.get_entry_by_id(entry_id)

    def get_entry_by_id(self, entry_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT t.*, e.name as employee_name, e.company as employee_company, e.uid as employee_uid, e.email as employee_email
                FROM time_entries t
                JOIN employees e ON t.employee_id = e.id
                WHERE t.id = ?
            """, (entry_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_entry(self, entry_id: int, clock_in: str, clock_out: Optional[str],
                     lunch_break_minutes: int, morning_break_enabled: int, notes: str = ""):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE time_entries
                SET clock_in = ?, clock_out = ?, lunch_break_minutes = ?, morning_break_enabled = ?, notes = ?
                WHERE id = ?
            """, (clock_in, clock_out, lunch_break_minutes, morning_break_enabled, notes, entry_id))
            conn.commit()

    def delete_entry(self, entry_id: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM time_entries WHERE id = ?", (entry_id,))
            conn.commit()

    def get_entries(self, employee_id: Optional[int] = None, company: Optional[str] = None,
                    start_date: Optional[str] = None, end_date: Optional[str] = None,
                    limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Query time entries with filters.
        Dates in 'YYYY-MM-DD' or ISO format.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT t.*, e.name as employee_name, e.company as employee_company, e.uid as employee_uid, e.email as employee_email
                FROM time_entries t
                JOIN employees e ON t.employee_id = e.id
                WHERE 1=1
            """
            params = []

            if employee_id:
                query += " AND t.employee_id = ?"
                params.append(employee_id)

            if company:
                query += " AND e.company = ?"
                params.append(company)

            if start_date:
                query += " AND t.clock_in >= ?"
                params.append(start_date if "T" in start_date else f"{start_date}T00:00:00")

            if end_date:
                query += " AND t.clock_in <= ?"
                params.append(end_date if "T" in end_date else f"{end_date}T23:59:59")

            query += " ORDER BY t.clock_in DESC"

            if limit:
                query += f" LIMIT {int(limit)}"

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def seed_demo_data(self):
        """Populate initial demo data matching ZeitTrack mockup if database is empty."""
        if self.get_employees():
            return

        # Demo employees
        e1 = self.add_employee("A1:B2:C3:D4", "Anna Meier", "Bau AG", "anna@bau-ag.ch", lunch_break=60, morning_break=1)
        e2 = self.add_employee("F5:E6:D7:C8", "Thomas Brunner", "IT Solutions GmbH", "tb@it-solutions.ch", lunch_break=60, morning_break=0)
        e3 = self.add_employee("11:22:33:44", "Sandra Koch", "Bau AG", "s.koch@bau-ag.ch", lunch_break=45, morning_break=1)
        e4 = self.add_employee("FF:00:AB:CD", "Carlos Gomez", "Nudge Logistics", "carlos@nudge.com", lunch_break=60, morning_break=0)

        # Add some demo entries for today and previous days
        from datetime import timedelta
        today = datetime.now()

        # Today's entries
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # e1: 07:55 - 16:30 today
            t1_in = today.replace(hour=7, minute=55, second=0).isoformat()
            t1_out = today.replace(hour=16, minute=30, second=0).isoformat()
            cursor.execute("""
                INSERT INTO time_entries (employee_id, clock_in, clock_out, lunch_break_minutes, morning_break_enabled, created_at)
                VALUES (?, ?, ?, 60, 1, ?)
            """, (e1, t1_in, t1_out, t1_in))

            # e2: 08:30 - still active today
            t2_in = today.replace(hour=8, minute=30, second=0).isoformat()
            cursor.execute("""
                INSERT INTO time_entries (employee_id, clock_in, clock_out, lunch_break_minutes, morning_break_enabled, created_at)
                VALUES (?, ?, NULL, 60, 0, ?)
            """, (e2, t2_in, t2_in))

            # e3: 09:00 - still active today
            t3_in = today.replace(hour=9, minute=0, second=0).isoformat()
            cursor.execute("""
                INSERT INTO time_entries (employee_id, clock_in, clock_out, lunch_break_minutes, morning_break_enabled, created_at)
                VALUES (?, ?, NULL, 45, 1, ?)
            """, (e3, t3_in, t3_in))

            # Entries for earlier this week to have great report demonstrations
            for day_offset in [1, 2, 3]:
                past_day = today - timedelta(days=day_offset)
                if past_day.weekday() < 5:  # Monday to Friday
                    p_in = past_day.replace(hour=8, minute=0, second=0).isoformat()
                    p_out = past_day.replace(hour=17, minute=0, second=0).isoformat()
                    cursor.execute("""
                        INSERT INTO time_entries (employee_id, clock_in, clock_out, lunch_break_minutes, morning_break_enabled, created_at)
                        VALUES (?, ?, ?, 60, 1, ?)
                    """, (e1, p_in, p_out, p_in))
                    cursor.execute("""
                        INSERT INTO time_entries (employee_id, clock_in, clock_out, lunch_break_minutes, morning_break_enabled, created_at)
                        VALUES (?, ?, ?, 60, 0, ?)
                    """, (e2, p_in, p_out, p_in))

            conn.commit()
