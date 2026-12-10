"""
Terminal Tab (NFC Scanner & Simulation) for ZeitTrack / Nudge.
Handles NFC badge reading via PC/SC (winscard.dll), USB HID keyboard wedge, and manual simulation.
"""

from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QMessageBox, QDialog, QFormLayout, QSpinBox, QCheckBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal

from src.database import Database
from src.calculations import calculate_entry_durations
from src.i18n import tr

class TerminalTab(QWidget):
    entry_updated = pyqtSignal()

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self._reader_connected = False
        self._reader_info = ""
        self.init_ui()
        self.retranslate_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Title
        title_box = QVBoxLayout()
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("pageTitle")
        self.lbl_sub = QLabel()
        self.lbl_sub.setObjectName("pageSubtitle")
        title_box.addWidget(self.lbl_title)
        title_box.addWidget(self.lbl_sub)
        layout.addLayout(title_box)

        # Hardware Reader Status Pill
        self.lbl_reader_status = QLabel()
        self.lbl_reader_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_reader_status.setStyleSheet("""
            background-color: #181c27;
            border: 1px solid #2a3045;
            border-radius: 8px;
            padding: 6px 14px;
            font-size: 12px;
            color: #8b95ab;
        """)
        layout.addWidget(self.lbl_reader_status, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Terminal Center Card
        self.terminal_card = QFrame()
        self.terminal_card.setObjectName("terminalBox")
        self.terminal_card.setMaximumWidth(620)
        card_layout = QVBoxLayout(self.terminal_card)
        card_layout.setContentsMargins(30, 30, 30, 30)
        card_layout.setSpacing(14)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Big Ring Icon
        self.lbl_ring = QLabel("📶")
        self.lbl_ring.setObjectName("nfcRingLabel")
        self.lbl_ring.setFixedSize(90, 90)
        self.lbl_ring.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_ring, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lbl_status = QLabel()
        self.lbl_status.setObjectName("nfcStatusLabel")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_status, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lbl_hint = QLabel()
        self.lbl_hint.setObjectName("nfcHintLabel")
        self.lbl_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_hint, alignment=Qt.AlignmentFlag.AlignCenter)

        # Input row
        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self.txt_uid = QLineEdit()
        self.txt_uid.setFixedHeight(40)
        self.txt_uid.returnPressed.connect(self.process_nfc_scan)
        input_row.addWidget(self.txt_uid)

        self.btn_scan = QPushButton()
        self.btn_scan.setProperty("class", "primary")
        self.btn_scan.setFixedHeight(40)
        self.btn_scan.clicked.connect(self.process_nfc_scan)
        input_row.addWidget(self.btn_scan)

        self.btn_random = QPushButton()
        self.btn_random.setFixedHeight(40)
        self.btn_random.clicked.connect(self.simulate_random_tag)
        input_row.addWidget(self.btn_random)

        card_layout.addLayout(input_row)
        layout.addWidget(self.terminal_card, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Recent activities header
        self.lbl_recent = QLabel()
        self.lbl_recent.setStyleSheet("font-size: 14px; font-weight: bold; color: #e8ecf4; margin-top: 8px;")
        layout.addWidget(self.lbl_recent)

        # Container for recent logs
        self.recent_container = QVBoxLayout()
        self.recent_container.setSpacing(8)
        layout.addLayout(self.recent_container)

        layout.addStretch()

    def retranslate_ui(self):
        self.lbl_title.setText(tr("term_title"))
        self.lbl_sub.setText(tr("term_sub"))
        self.txt_uid.setPlaceholderText(tr("term_uid_placeholder"))
        self.btn_scan.setText(tr("term_btn_scan"))
        self.btn_random.setText(tr("term_btn_random"))
        self.lbl_recent.setText(tr("term_recent_title"))
        self.update_reader_status(self._reader_connected, self._reader_info)
        self.reset_terminal_state()
        self.refresh_recent_logs()

    def update_reader_status(self, connected: bool, info: str):
        self._reader_connected = connected
        self._reader_info = info
        if connected:
            self.lbl_reader_status.setText(tr("term_reader_connected", reader=info))
            self.lbl_reader_status.setStyleSheet("""
                background-color: rgba(34, 197, 94, 0.12);
                border: 1px solid #22c55e;
                border-radius: 8px;
                padding: 6px 14px;
                font-size: 12px;
                font-weight: 600;
                color: #4ade80;
            """)
        else:
            self.lbl_reader_status.setText(tr("term_reader_disconnected"))
            self.lbl_reader_status.setStyleSheet("""
                background-color: rgba(245, 158, 11, 0.12);
                border: 1px solid #f59e0b;
                border-radius: 8px;
                padding: 6px 14px;
                font-size: 12px;
                color: #fbbf24;
            """)

    def on_hardware_tag_scanned(self, uid: str):
        """Called when the PC/SC background worker reads a physical NFC tag."""
        self.txt_uid.setText(uid)
        self.process_nfc_scan()

    def focus_input(self):
        self.txt_uid.setFocus()
        self.txt_uid.selectAll()

    def simulate_random_tag(self):
        import random
        emps = self.db.get_employees()
        if emps and random.random() < 0.8:
            selected_emp = random.choice(emps)
            self.txt_uid.setText(selected_emp["uid"])
        else:
            bytes_rand = [f"{random.randint(0,255):02X}" for _ in range(4)]
            self.txt_uid.setText(":".join(bytes_rand))
        self.process_nfc_scan()

    def process_nfc_scan(self):
        raw_uid = self.txt_uid.text().strip().upper()
        if not raw_uid:
            self.set_terminal_state("error", tr("term_err_empty_uid"), tr("term_err_empty_uid_hint"))
            return

        emp = self.db.get_employee_by_uid(raw_uid)

        if emp:
            open_entry = self.db.get_open_entry(emp["id"])
            if open_entry:
                closed_entry = self.db.clock_out(open_entry["id"])
                calc = calculate_entry_durations(closed_entry)
                self.set_terminal_state("success", tr("term_out_ok"), f"{emp['name']} — {calc['net_str']}")
            else:
                self.db.clock_in(emp["id"])
                self.set_terminal_state("success", tr("term_in_ok"), tr("term_welcome", name=emp["name"], company=emp["company"]))

            self.txt_uid.clear()
            self.refresh_recent_logs()
            self.entry_updated.emit()
        else:
            self.set_terminal_state("error", tr("term_unknown_tag"), f"UID: {raw_uid}")
            self.txt_uid.clear()
            self.prompt_register_new_employee(raw_uid)

    def set_terminal_state(self, state: str, status_text: str, hint_text: str):
        if state == "success":
            self.lbl_ring.setText("✅")
            self.lbl_ring.setStyleSheet("background-color: rgba(34, 197, 94, 0.2); border: 3px solid #22c55e;")
        elif state == "error":
            self.lbl_ring.setText("❌")
            self.lbl_ring.setStyleSheet("background-color: rgba(239, 68, 68, 0.2); border: 3px solid #ef4444;")
        else:
            self.lbl_ring.setText("📶")
            self.lbl_ring.setStyleSheet("background-color: #1f2535; border: 3px solid #3d7fff;")

        self.lbl_status.setText(status_text)
        self.lbl_hint.setText(hint_text)
        QTimer.singleShot(3500, self.reset_terminal_state)

    def reset_terminal_state(self):
        self.lbl_ring.setText("📶")
        self.lbl_ring.setStyleSheet("background-color: #1f2535; border: 3px solid #3d7fff;")
        self.lbl_status.setText(tr("term_ready"))
        self.lbl_hint.setText(tr("term_hint"))
        self.txt_uid.setFocus()

    def refresh_recent_logs(self):
        while self.recent_container.count():
            item = self.recent_container.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        entries = self.db.get_entries(limit=5)
        if not entries:
            lbl_empty = QLabel(tr("term_recent_empty"))
            lbl_empty.setStyleSheet("color: #8b95ab; font-style: italic;")
            self.recent_container.addWidget(lbl_empty)
            return

        for e in entries:
            card = QFrame()
            card.setStyleSheet("""
                QFrame {
                    background-color: #181c27;
                    border: 1px solid #2a3045;
                    border-radius: 8px;
                    padding: 8px 14px;
                }
            """)
            h_layout = QHBoxLayout(card)
            h_layout.setContentsMargins(10, 6, 10, 6)

            name = e.get("employee_name", "T")
            initials = "".join(part[0] for part in name.split()[:2]).upper()
            lbl_avatar = QLabel(initials)
            lbl_avatar.setFixedSize(36, 36)
            lbl_avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl_avatar.setStyleSheet("""
                background-color: rgba(61, 127, 255, 0.15);
                color: #3d7fff;
                border: 1px solid #3d7fff;
                border-radius: 18px;
                font-weight: bold;
            """)
            h_layout.addWidget(lbl_avatar)

            info_layout = QVBoxLayout()
            info_layout.setSpacing(2)
            lbl_name = QLabel(f"<b>{name}</b>")
            lbl_name.setStyleSheet("color: #ffffff; font-size: 13px;")
            lbl_comp = QLabel(e.get("employee_company", "—"))
            lbl_comp.setStyleSheet("color: #8b95ab; font-size: 11px;")
            info_layout.addWidget(lbl_name)
            info_layout.addWidget(lbl_comp)
            h_layout.addLayout(info_layout)

            h_layout.addStretch()

            is_active = (e.get("clock_out") is None)
            if is_active:
                badge = QLabel(tr("term_badge_in"))
                badge.setStyleSheet("""
                    background-color: rgba(34, 197, 94, 0.15);
                    color: #22c55e;
                    border: 1px solid #22c55e;
                    border-radius: 12px;
                    padding: 3px 10px;
                    font-weight: bold;
                    font-size: 11px;
                """)
            else:
                badge = QLabel(tr("term_badge_out"))
                badge.setStyleSheet("""
                    background-color: rgba(239, 68, 68, 0.15);
                    color: #ef4444;
                    border: 1px solid #ef4444;
                    border-radius: 12px;
                    padding: 3px 10px;
                    font-weight: bold;
                    font-size: 11px;
                """)
            h_layout.addWidget(badge)

            dt_str = e.get("clock_out") if not is_active else e.get("clock_in")
            time_display = ""
            if dt_str:
                try:
                    time_dt = datetime.fromisoformat(dt_str.split(".")[0])
                    time_display = time_dt.strftime("%H:%M:%S")
                except Exception:
                    time_display = dt_str

            lbl_time = QLabel(time_display)
            lbl_time.setStyleSheet("font-family: 'JetBrains Mono', Consolas; color: #8b95ab; font-size: 12px;")
            h_layout.addWidget(lbl_time)

            self.recent_container.addWidget(card)

    def prompt_register_new_employee(self, uid: str):
        reply = QMessageBox.question(
            self,
            tr("term_new_tag_title"),
            tr("term_new_tag_msg", uid=uid),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.show_new_employee_dialog(uid)

    def show_new_employee_dialog(self, uid: str):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("term_dlg_reg_title"))
        dialog.setFixedWidth(440)

        form = QFormLayout(dialog)
        form.setSpacing(12)

        txt_uid = QLineEdit(uid)
        txt_uid.setReadOnly(True)
        form.addRow("NFC UID:", txt_uid)

        txt_name = QLineEdit()
        txt_name.setPlaceholderText(tr("emp_ph_name"))
        form.addRow(tr("emp_lbl_name"), txt_name)

        txt_company = QLineEdit()
        txt_company.setPlaceholderText(tr("emp_ph_company"))
        form.addRow(tr("emp_lbl_company"), txt_company)

        txt_email = QLineEdit()
        txt_email.setPlaceholderText(tr("emp_ph_email"))
        form.addRow(tr("emp_lbl_email"), txt_email)

        spin_lunch = QSpinBox()
        spin_lunch.setRange(0, 180)
        spin_lunch.setValue(60)
        spin_lunch.setSuffix(tr("emp_lunch_suffix"))
        form.addRow(tr("emp_lbl_lunch"), spin_lunch)

        chk_morning = QCheckBox(tr("log_chk_morning"))
        chk_morning.setChecked(False)
        form.addRow(tr("emp_lbl_morning"), chk_morning)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton(tr("btn_cancel"))
        btn_cancel.clicked.connect(dialog.reject)
        btn_save = QPushButton(tr("term_btn_save_stamp"))
        btn_save.setProperty("class", "primary")

        def save_and_clock_in():
            name = txt_name.text().strip()
            company = txt_company.text().strip()
            if not name or not company:
                QMessageBox.warning(dialog, tr("emp_req_title"), tr("emp_req_msg"))
                return
            new_id = self.db.add_employee(
                uid=uid,
                name=name,
                company=company,
                email=txt_email.text().strip(),
                lunch_break=spin_lunch.value(),
                morning_break=1 if chk_morning.isChecked() else 0
            )
            self.db.clock_in(new_id)
            dialog.accept()
            self.set_terminal_state("success", tr("term_in_ok"), tr("term_welcome", name=name, company=company))
            self.refresh_recent_logs()
            self.entry_updated.emit()

        btn_save.clicked.connect(save_and_clock_in)
        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        form.addRow(btn_box)

        dialog.exec()
