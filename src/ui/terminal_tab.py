"""
Terminal Tab (NFC Scanner & Simulation) for ZeitTrack / Nudge.
Handles NFC badge reading via USB HID keyboard wedge and manual simulation.
"""

from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QScrollArea, QMessageBox, QDialog, QFormLayout, QSpinBox, QCheckBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont

from src.database import Database
from src.calculations import calculate_entry_durations, format_minutes_hhmm

class TerminalTab(QWidget):
    entry_updated = pyqtSignal()

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        # Title
        title_box = QVBoxLayout()
        lbl_title = QLabel("📡 Terminal NFC")
        lbl_title.setObjectName("pageTitle")
        lbl_sub = QLabel("Acerque la tarjeta o llavero NFC al lector o ingrese el UID manualmente.")
        lbl_sub.setObjectName("pageSubtitle")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)
        layout.addLayout(title_box)

        # Terminal Center Card
        self.terminal_card = QFrame()
        self.terminal_card.setObjectName("terminalBox")
        self.terminal_card.setMaximumWidth(600)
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

        self.lbl_status = QLabel("Listo para escanear")
        self.lbl_status.setObjectName("nfcStatusLabel")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_status, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lbl_hint = QLabel("Mantenga el identificador NFC frente al dispositivo")
        self.lbl_hint.setObjectName("nfcHintLabel")
        self.lbl_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.lbl_hint, alignment=Qt.AlignmentFlag.AlignCenter)

        # Input row
        input_row = QHBoxLayout()
        input_row.setSpacing(10)

        self.txt_uid = QLineEdit()
        self.txt_uid.setPlaceholderText("UID NFC (ej. A1:B2:C3:D4 o pase tarjeta)...")
        self.txt_uid.setFixedHeight(40)
        self.txt_uid.returnPressed.connect(self.process_nfc_scan)
        input_row.addWidget(self.txt_uid)

        btn_scan = QPushButton("📡 Fichar")
        btn_scan.setProperty("class", "primary")
        btn_scan.setFixedHeight(40)
        btn_scan.clicked.connect(self.process_nfc_scan)
        input_row.addWidget(btn_scan)

        btn_random = QPushButton("🎲 Simular Tag")
        btn_random.setFixedHeight(40)
        btn_random.clicked.connect(self.simulate_random_tag)
        input_row.addWidget(btn_random)

        card_layout.addLayout(input_row)

        layout.addWidget(self.terminal_card, alignment=Qt.AlignmentFlag.AlignHCenter)

        # Recent activities header
        lbl_recent = QLabel("Actividad Reciente (Últimos Fichajes)")
        lbl_recent.setStyleSheet("font-size: 14px; font-weight: bold; color: #e8ecf4; margin-top: 10px;")
        layout.addWidget(lbl_recent)

        # Scroll area for recent logs
        self.recent_container = QVBoxLayout()
        self.recent_container.setSpacing(8)
        layout.addLayout(self.recent_container)

        layout.addStretch()

        self.refresh_recent_logs()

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
            # Random unregistered tag
            bytes_rand = [f"{random.randint(0,255):02X}" for _ in range(4)]
            self.txt_uid.setText(":".join(bytes_rand))
        self.process_nfc_scan()

    def process_nfc_scan(self):
        raw_uid = self.txt_uid.text().strip().upper()
        if not raw_uid:
            self.set_terminal_state("error", "UID vacío", "Por favor ingrese o escanee un UID válido")
            return

        emp = self.db.get_employee_by_uid(raw_uid)

        if emp:
            open_entry = self.db.get_open_entry(emp["id"])
            if open_entry:
                # Clock OUT (Salida)
                closed_entry = self.db.clock_out(open_entry["id"])
                calc = calculate_entry_durations(closed_entry)
                msg = f"SALIDA registrada: {emp['name']} ({emp['company']})"
                sub = f"Tiempo neto: {calc['net_str']} | Pausa mediodía: {calc['lunch_break_minutes']}m"
                if calc['morning_break_enabled']:
                    sub += " | Pausa 9:00: 30m"
                self.set_terminal_state("success", "👋 Salida Registrada", f"{emp['name']} — {calc['net_str']}")
            else:
                # Clock IN (Entrada)
                new_entry = self.db.clock_in(emp["id"])
                self.set_terminal_state("success", "✅ Entrada Registrada", f"Bienvenido/a {emp['name']} ({emp['company']})")

            self.txt_uid.clear()
            self.refresh_recent_logs()
            self.entry_updated.emit()
        else:
            # Unknown tag -> Offer quick registration
            self.set_terminal_state("error", "❓ Tarjeta no registrada", f"UID: {raw_uid}")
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

        # Reset back to ready after 3.5 seconds
        QTimer.singleShot(3500, self.reset_terminal_state)

    def reset_terminal_state(self):
        self.lbl_ring.setText("📶")
        self.lbl_ring.setStyleSheet("background-color: #1f2535; border: 3px solid #3d7fff;")
        self.lbl_status.setText("Listo para escanear")
        self.lbl_hint.setText("Mantenga el identificador NFC frente al dispositivo")
        self.txt_uid.setFocus()

    def refresh_recent_logs(self):
        # Clear existing widgets
        while self.recent_container.count():
            item = self.recent_container.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        entries = self.db.get_entries(limit=5)
        if not entries:
            lbl_empty = QLabel("No hay registros recientes hoy.")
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

            # Avatar circle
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

            # Direction Badge
            is_active = (e.get("clock_out") is None)
            if is_active:
                badge = QLabel("🟢 ENTRADA")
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
                badge = QLabel("🔴 SALIDA")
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

            # Time
            dt_str = e.get("clock_out") if not is_active else e.get("clock_in")
            calc = calculate_entry_durations(e)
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
            "Nueva Tarjeta NFC Detectada",
            f"El UID {uid} no pertenece a ningún trabajador registrado.\n¿Desea registrarlo como nuevo trabajador ahora?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.show_new_employee_dialog(uid)

    def show_new_employee_dialog(self, uid: str):
        dialog = QDialog(self)
        dialog.setWindowTitle("Registrar Nuevo Trabajador")
        dialog.setFixedWidth(440)

        form = QFormLayout(dialog)
        form.setSpacing(12)

        txt_uid = QLineEdit(uid)
        txt_uid.setReadOnly(True)
        form.addRow("UID NFC:", txt_uid)

        txt_name = QLineEdit()
        txt_name.setPlaceholderText("Nombre y apellidos (Obligatorio)")
        form.addRow("Nombre *:", txt_name)

        txt_company = QLineEdit()
        txt_company.setPlaceholderText("Empresa o Departamento (Obligatorio)")
        form.addRow("Empresa *:", txt_company)

        txt_email = QLineEdit()
        txt_email.setPlaceholderText("correo@empresa.com")
        form.addRow("E-Mail:", txt_email)

        spin_lunch = QSpinBox()
        spin_lunch.setRange(0, 180)
        spin_lunch.setValue(60)  # Default 1 hour
        spin_lunch.setSuffix(" min")
        form.addRow("Pausa Mediodía Def.:", spin_lunch)

        chk_morning = QCheckBox("Habilitar pausa de las 9:00 (Fija 30 min)")
        chk_morning.setChecked(False)
        form.addRow("Pausa 9:00:", chk_morning)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(dialog.reject)
        btn_save = QPushButton("Guardar y Fichar")
        btn_save.setProperty("class", "primary")

        def save_and_clock_in():
            name = txt_name.text().strip()
            company = txt_company.text().strip()
            if not name or not company:
                QMessageBox.warning(dialog, "Campos obligatorios", "Nombre y Empresa son campos obligatorios.")
                return
            new_id = self.db.add_employee(
                uid=uid,
                name=name,
                company=company,
                email=txt_email.text().strip(),
                lunch_break=spin_lunch.value(),
                morning_break=1 if chk_morning.isChecked() else 0
            )
            # Automatically clock in
            self.db.clock_in(new_id)
            dialog.accept()
            self.set_terminal_state("success", "✅ Trabajador Registrado y Fichado", f"Bienvenido/a {name}")
            self.refresh_recent_logs()
            self.entry_updated.emit()

        btn_save.clicked.connect(save_and_clock_in)
        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        form.addRow(btn_box)

        dialog.exec()
