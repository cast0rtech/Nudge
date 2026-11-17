"""
Employees Tab (Mitarbeiter / Gestión de Trabajadores) for ZeitTrack / Nudge.
Allows adding, editing, and managing employee NFC UIDs and default break settings.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog, QFormLayout,
    QSpinBox, QCheckBox, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal

from src.database import Database

class EmployeesTab(QWidget):
    employees_changed = pyqtSignal()

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Header
        top_box = QHBoxLayout()
        v_title = QVBoxLayout()
        lbl_title = QLabel("👥 Gestión de Trabajadores (Mitarbeiter)")
        lbl_title.setObjectName("pageTitle")
        lbl_sub = QLabel("Configuración de tarjetas NFC, pausas habituales de mediodía y pausa de las 9:00.")
        lbl_sub.setObjectName("pageSubtitle")
        v_title.addWidget(lbl_title)
        v_title.addWidget(lbl_sub)
        top_box.addLayout(v_title)

        top_box.addStretch()

        btn_new = QPushButton("➕ Nuevo Trabajador")
        btn_new.setProperty("class", "primary")
        btn_new.clicked.connect(lambda: self.open_employee_dialog(None))
        top_box.addWidget(btn_new)

        layout.addLayout(top_box)

        # Filter bar
        filter_bar = QHBoxLayout()
        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Buscar trabajador por nombre, empresa o UID...")
        self.txt_search.textChanged.connect(self.refresh_table)
        filter_bar.addWidget(self.txt_search)

        btn_refresh = QPushButton("🔄 Actualizar")
        btn_refresh.clicked.connect(self.refresh_table)
        filter_bar.addWidget(btn_refresh)
        layout.addLayout(filter_bar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Trabajador", "Empresa", "NFC UID", "Pausa Mediodía Def.", "Pausa 9:00 Def.", "Estado Actual", "Acciones"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table)

        self.refresh_table()

    def refresh_table(self):
        employees = self.db.get_employees()
        search = self.txt_search.text().strip().lower()

        filtered = []
        for emp in employees:
            name = emp["name"].lower()
            company = emp["company"].lower()
            uid = emp["uid"].lower()
            if search and (search not in name and search not in company and search not in uid):
                continue
            filtered.append(emp)

        self.table.setRowCount(len(filtered))

        for row_idx, emp in enumerate(filtered):
            # Check if currently present
            open_entry = self.db.get_open_entry(emp["id"])
            is_present = (open_entry is not None)

            status_str = "🟢 Presente" if is_present else "⚪ Ausente"
            lunch_str = f"{emp.get('default_lunch_break_minutes', 60)} min"
            morning_str = "✅ Activa (30m)" if emp.get("default_morning_break") else "❌ Desactivada"

            items = [
                QTableWidgetItem(f"{emp['name']}\n{emp.get('email') or ''}"),
                QTableWidgetItem(emp["company"]),
                QTableWidgetItem(emp["uid"]),
                QTableWidgetItem(lunch_str),
                QTableWidgetItem(morning_str),
                QTableWidgetItem(status_str),
            ]

            for col_idx, item in enumerate(items):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col_idx in (2, 3, 4, 5) else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row_idx, col_idx, item)

            # Action buttons
            action_widget = QWidget()
            h_btn = QHBoxLayout(action_widget)
            h_btn.setContentsMargins(4, 2, 4, 2)
            h_btn.setSpacing(6)

            btn_edit = QPushButton("✏️ Editar")
            btn_edit.setFixedHeight(26)
            btn_edit.clicked.connect(lambda _, eid=emp["id"]: self.open_employee_dialog(eid))

            btn_del = QPushButton("🗑️")
            btn_del.setProperty("class", "danger")
            btn_del.setFixedSize(28, 26)
            btn_del.clicked.connect(lambda _, eid=emp["id"]: self.delete_employee(eid))

            h_btn.addWidget(btn_edit)
            h_btn.addWidget(btn_del)
            h_btn.addStretch()

            self.table.setCellWidget(row_idx, 6, action_widget)

        self.table.resizeColumnsToContents()

    def open_employee_dialog(self, employee_id=None):
        is_edit = (employee_id is not None)
        emp = self.db.get_employee_by_id(employee_id) if is_edit else None

        dialog = QDialog(self)
        dialog.setWindowTitle("Editar Trabajador" if is_edit else "Nuevo Trabajador")
        dialog.setFixedWidth(460)

        form = QFormLayout(dialog)
        form.setSpacing(14)

        # UID with generator button
        uid_layout = QHBoxLayout()
        txt_uid = QLineEdit(emp["uid"] if emp else "")
        txt_uid.setPlaceholderText("Ej. A1:B2:C3:D4 o pase tarjeta...")
        uid_layout.addWidget(txt_uid)

        btn_rand_uid = QPushButton("🎲 Generar UID")
        def gen_rand():
            import random
            bytes_rand = [f"{random.randint(0,255):02X}" for _ in range(4)]
            txt_uid.setText(":".join(bytes_rand))
        btn_rand_uid.clicked.connect(gen_rand)
        uid_layout.addWidget(btn_rand_uid)
        form.addRow("NFC UID *:", uid_layout)

        txt_name = QLineEdit(emp["name"] if emp else "")
        txt_name.setPlaceholderText("Nombre completo")
        form.addRow("Nombre *:", txt_name)

        txt_company = QLineEdit(emp["company"] if emp else "")
        txt_company.setPlaceholderText("Empresa o Departamento")
        form.addRow("Empresa *:", txt_company)

        txt_email = QLineEdit(emp["email"] if emp and emp["email"] else "")
        txt_email.setPlaceholderText("correo@empresa.com")
        form.addRow("E-Mail:", txt_email)

        # Lunch break configuration
        spin_lunch = QSpinBox()
        spin_lunch.setRange(0, 180)
        spin_lunch.setValue(emp["default_lunch_break_minutes"] if emp else 60)
        spin_lunch.setSuffix(" min (Defecto: 60 min)")
        form.addRow("Pausa Mediodía habitual:", spin_lunch)

        # 9:00 break toggle (fixed 30 min)
        chk_morning = QCheckBox("Habilitar pausa de las 9:00 (Fija 30 min)")
        chk_morning.setChecked(bool(emp["default_morning_break"]) if emp else False)
        form.addRow("Pausa de las 9:00:", chk_morning)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(dialog.reject)
        btn_save = QPushButton("Guardar")
        btn_save.setProperty("class", "primary")

        def save():
            uid_val = txt_uid.text().strip().upper()
            name_val = txt_name.text().strip()
            comp_val = txt_company.text().strip()
            if not uid_val or not name_val or not comp_val:
                QMessageBox.warning(dialog, "Campos obligatorios", "UID, Nombre y Empresa son campos obligatorios.")
                return

            # Check if UID is already taken by another employee
            existing = self.db.get_employee_by_uid(uid_val)
            if existing and (not is_edit or existing["id"] != employee_id):
                QMessageBox.warning(dialog, "UID Duplicado", f"La tarjeta NFC {uid_val} ya está asignada a {existing['name']}.")
                return

            if is_edit:
                self.db.update_employee(
                    emp_id=employee_id,
                    uid=uid_val,
                    name=name_val,
                    company=comp_val,
                    email=txt_email.text().strip(),
                    lunch_break=spin_lunch.value(),
                    morning_break=1 if chk_morning.isChecked() else 0
                )
            else:
                self.db.add_employee(
                    uid=uid_val,
                    name=name_val,
                    company=comp_val,
                    email=txt_email.text().strip(),
                    lunch_break=spin_lunch.value(),
                    morning_break=1 if chk_morning.isChecked() else 0
                )

            dialog.accept()
            self.refresh_table()
            self.employees_changed.emit()

        btn_save.clicked.connect(save)
        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        form.addRow(btn_box)

        dialog.exec()

    def delete_employee(self, employee_id: int):
        emp = self.db.get_employee_by_id(employee_id)
        if not emp:
            return
        reply = QMessageBox.question(
            self,
            "Eliminar Trabajador",
            f"¿Está seguro de eliminar a '{emp['name']}' ({emp['company']})?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_employee(employee_id)
            self.refresh_table()
            self.employees_changed.emit()
