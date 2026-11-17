"""
Log Tab (Stempellog / Registro de Presencia) for ZeitTrack / Nudge.
Displays daily entries, stats, and allows manual editing of pauses and times.
"""

from datetime import datetime, date
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QDialog,
    QFormLayout, QSpinBox, QCheckBox, QDateTimeEdit, QMessageBox, QComboBox
)
from PyQt6.QtCore import Qt, QDateTime, pyqtSignal

from src.database import Database
from src.calculations import calculate_entry_durations, format_minutes_hhmm, parse_iso_datetime

class LogTab(QWidget):
    data_changed = pyqtSignal()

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
        lbl_title = QLabel("📋 Registro de Presencia (Stempellog)")
        lbl_title.setObjectName("pageTitle")
        lbl_sub = QLabel("Historial de entradas y salidas con cálculo automático de pausas.")
        lbl_sub.setObjectName("pageSubtitle")
        v_title.addWidget(lbl_title)
        v_title.addWidget(lbl_sub)
        top_box.addLayout(v_title)

        top_box.addStretch()

        btn_manual = QPushButton("➕ Fichaje Manual")
        btn_manual.setProperty("class", "primary")
        btn_manual.clicked.connect(self.add_manual_entry_dialog)
        top_box.addWidget(btn_manual)

        layout.addLayout(top_box)

        # KPI Stat Cards Row
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)

        self.card_in = self.create_stat_card("HOY REGISTRADOS", "0")
        self.card_present = self.create_stat_card("ACTUALMENTE PRESENTES", "0")
        self.card_hours = self.create_stat_card("HORAS NETAS HOY", "0.0h")

        cards_layout.addWidget(self.card_in)
        cards_layout.addWidget(self.card_present)
        cards_layout.addWidget(self.card_hours)
        layout.addLayout(cards_layout)

        # Filter bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍 Buscar por trabajador o empresa...")
        self.txt_search.textChanged.connect(self.refresh_table)
        filter_bar.addWidget(self.txt_search)

        btn_refresh = QPushButton("🔄 Actualizar")
        btn_refresh.clicked.connect(self.refresh_table)
        filter_bar.addWidget(btn_refresh)

        layout.addLayout(filter_bar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels([
            "Trabajador", "Empresa", "Entrada", "Salida",
            "Pausa Mediodía", "Pausa 9:00", "Total Pausa", "Horas Netas", "Estado", "Acciones"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table)

        self.refresh_table()

    def create_stat_card(self, title: str, initial_value: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "statCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(4)

        lbl_t = QLabel(title)
        lbl_t.setProperty("class", "statTitle")
        lbl_v = QLabel(initial_value)
        lbl_v.setProperty("class", "statNumber")

        v.addWidget(lbl_t)
        v.addWidget(lbl_v)
        card.value_label = lbl_v
        return card

    def refresh_table(self):
        entries = self.db.get_entries()
        search = self.txt_search.text().strip().lower()

        today_str = date.today().isoformat()
        today_in_count = 0
        present_count = 0
        today_net_minutes = 0

        # Filter entries
        filtered = []
        for e in entries:
            dt_in = parse_iso_datetime(e.get("clock_in"))
            is_today = dt_in and dt_in.date().isoformat() == today_str

            if is_today:
                today_in_count += 1
                if e.get("clock_out") is None:
                    present_count += 1
                calc_today = calculate_entry_durations(e)
                today_net_minutes += calc_today["net_minutes"]

            name = e.get("employee_name", "").lower()
            company = e.get("employee_company", "").lower()
            if search and (search not in name and search not in company):
                continue
            filtered.append(e)

        # Update KPI cards
        self.card_in.value_label.setText(str(today_in_count))
        self.card_present.value_label.setText(str(present_count))
        self.card_hours.value_label.setText(format_minutes_hhmm(today_net_minutes))

        self.table.setRowCount(len(filtered))

        for row_idx, e in enumerate(filtered):
            calc = calculate_entry_durations(e)
            dt_in = calc["dt_in"]
            dt_out = calc["dt_out"]

            in_str = dt_in.strftime("%d/%m/%Y %H:%M") if dt_in else "—"
            out_str = dt_out.strftime("%d/%m/%Y %H:%M") if dt_out else "⏳ En curso"

            lunch_str = f"{calc['lunch_break_minutes']} min"
            morning_str = "30 min" if calc["morning_break_enabled"] else "No (0m)"
            total_pause_str = f"{calc['total_break_minutes']} min"
            net_str = calc["net_str"]
            status_str = "✓ Completo" if dt_out else "⏳ Presente"

            items = [
                QTableWidgetItem(e.get("employee_name", "")),
                QTableWidgetItem(e.get("employee_company", "")),
                QTableWidgetItem(in_str),
                QTableWidgetItem(out_str),
                QTableWidgetItem(lunch_str),
                QTableWidgetItem(morning_str),
                QTableWidgetItem(total_pause_str),
                QTableWidgetItem(net_str),
                QTableWidgetItem(status_str),
            ]

            # Formatting
            for col_idx, item in enumerate(items):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col_idx >= 2 else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                if col_idx == 7:  # Net hours bold
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    item.setForeground(Qt.GlobalColor.white)
                self.table.setItem(row_idx, col_idx, item)

            # Action button widget
            action_widget = QWidget()
            h_btn = QHBoxLayout(action_widget)
            h_btn.setContentsMargins(4, 2, 4, 2)
            h_btn.setSpacing(6)

            btn_edit = QPushButton("✏️ Editar")
            btn_edit.setFixedHeight(26)
            btn_edit.clicked.connect(lambda _, eid=e["id"]: self.edit_entry_dialog(eid))

            btn_del = QPushButton("🗑️")
            btn_del.setProperty("class", "danger")
            btn_del.setFixedSize(28, 26)
            btn_del.clicked.connect(lambda _, eid=e["id"]: self.delete_entry_dialog(eid))

            h_btn.addWidget(btn_edit)
            h_btn.addWidget(btn_del)
            h_btn.addStretch()

            self.table.setCellWidget(row_idx, 9, action_widget)

        self.table.resizeColumnsToContents()

    def edit_entry_dialog(self, entry_id: int):
        entry = self.db.get_entry_by_id(entry_id)
        if not entry:
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Editar Fichaje — {entry.get('employee_name')}")
        dialog.setFixedWidth(460)

        form = QFormLayout(dialog)
        form.setSpacing(14)

        lbl_emp = QLabel(f"<b>{entry.get('employee_name')}</b> ({entry.get('employee_company')})")
        form.addRow("Trabajador:", lbl_emp)

        # Entrada
        dt_in_edit = QDateTimeEdit()
        dt_in_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        dt_in = parse_iso_datetime(entry.get("clock_in"))
        if dt_in:
            dt_in_edit.setDateTime(QDateTime(dt_in))
        form.addRow("Hora Entrada *:", dt_in_edit)

        # Salida
        chk_has_out = QCheckBox("Fichaje cerrado (tiene salida)")
        dt_out = parse_iso_datetime(entry.get("clock_out"))
        chk_has_out.setChecked(dt_out is not None)

        dt_out_edit = QDateTimeEdit()
        dt_out_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        dt_out_edit.setDateTime(QDateTime(dt_out if dt_out else datetime.now()))
        dt_out_edit.setEnabled(dt_out is not None)

        chk_has_out.toggled.connect(dt_out_edit.setEnabled)
        form.addRow("", chk_has_out)
        form.addRow("Hora Salida:", dt_out_edit)

        # Pausa mediodía (editable per person / per day, default 60)
        spin_lunch = QSpinBox()
        spin_lunch.setRange(0, 240)
        spin_lunch.setValue(entry.get("lunch_break_minutes", 60))
        spin_lunch.setSuffix(" min")
        form.addRow("Pausa Mediodía:", spin_lunch)

        # Pausa 9:00 (fija 30 min, toggleable)
        chk_morning = QCheckBox("Habilitar pausa de las 9:00 (Fija 30 minutos)")
        chk_morning.setChecked(bool(entry.get("morning_break_enabled", 0)))
        form.addRow("Pausa 9:00:", chk_morning)

        # Notes
        txt_notes = QLineEdit(entry.get("notes") or "")
        form.addRow("Notas:", txt_notes)

        # Buttons
        btn_box = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(dialog.reject)
        btn_save = QPushButton("Guardar Cambios")
        btn_save.setProperty("class", "primary")

        def save():
            in_iso = dt_in_edit.dateTime().toPyDateTime().isoformat()
            out_iso = dt_out_edit.dateTime().toPyDateTime().isoformat() if chk_has_out.isChecked() else None
            lunch_val = spin_lunch.value()
            morning_val = 1 if chk_morning.isChecked() else 0

            self.db.update_entry(
                entry_id=entry_id,
                clock_in=in_iso,
                clock_out=out_iso,
                lunch_break_minutes=lunch_val,
                morning_break_enabled=morning_val,
                notes=txt_notes.text().strip()
            )
            dialog.accept()
            self.refresh_table()
            self.data_changed.emit()

        btn_save.clicked.connect(save)
        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        form.addRow(btn_box)

        dialog.exec()

    def add_manual_entry_dialog(self):
        emps = self.db.get_employees()
        if not emps:
            QMessageBox.information(self, "Sin trabajadores", "Primero debe registrar al menos un trabajador.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Nuevo Fichaje Manual")
        dialog.setFixedWidth(460)

        form = QFormLayout(dialog)
        form.setSpacing(14)

        combo_emp = QComboBox()
        for e in emps:
            combo_emp.addItem(f"{e['name']} ({e['company']})", e["id"])
        form.addRow("Trabajador *:", combo_emp)

        dt_in_edit = QDateTimeEdit(QDateTime.currentDateTime().addSecs(-8 * 3600))
        dt_in_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        form.addRow("Hora Entrada *:", dt_in_edit)

        dt_out_edit = QDateTimeEdit(QDateTime.currentDateTime())
        dt_out_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        form.addRow("Hora Salida:", dt_out_edit)

        spin_lunch = QSpinBox()
        spin_lunch.setRange(0, 240)
        spin_lunch.setValue(60)
        spin_lunch.setSuffix(" min")
        form.addRow("Pausa Mediodía:", spin_lunch)

        chk_morning = QCheckBox("Habilitar pausa de las 9:00 (Fija 30 min)")
        chk_morning.setChecked(False)
        form.addRow("Pausa 9:00:", chk_morning)

        # Update defaults when employee selection changes
        def on_emp_change():
            emp_id = combo_emp.currentData()
            emp = self.db.get_employee_by_id(emp_id)
            if emp:
                spin_lunch.setValue(emp.get("default_lunch_break_minutes", 60))
                chk_morning.setChecked(bool(emp.get("default_morning_break", 0)))

        combo_emp.currentIndexChanged.connect(on_emp_change)
        on_emp_change()

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(dialog.reject)
        btn_save = QPushButton("Crear Fichaje")
        btn_save.setProperty("class", "primary")

        def save():
            emp_id = combo_emp.currentData()
            in_iso = dt_in_edit.dateTime().toPyDateTime().isoformat()
            out_iso = dt_out_edit.dateTime().toPyDateTime().isoformat()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO time_entries (employee_id, clock_in, clock_out, lunch_break_minutes, morning_break_enabled, notes, created_at)
                    VALUES (?, ?, ?, ?, ?, '', ?)
                """, (emp_id, in_iso, out_iso, spin_lunch.value(), 1 if chk_morning.isChecked() else 0, in_iso))
                conn.commit()

            dialog.accept()
            self.refresh_table()
            self.data_changed.emit()

        btn_save.clicked.connect(save)
        btn_box.addStretch()
        btn_box.addWidget(btn_cancel)
        btn_box.addWidget(btn_save)
        form.addRow(btn_box)

        dialog.exec()

    def delete_entry_dialog(self, entry_id: int):
        reply = QMessageBox.question(
            self,
            "Eliminar Fichaje",
            "¿Está seguro de eliminar este registro de presencia?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_entry(entry_id)
            self.refresh_table()
            self.data_changed.emit()
