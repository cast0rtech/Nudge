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
from src.i18n import tr

class LogTab(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.init_ui()
        self.retranslate_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Header
        top_box = QHBoxLayout()
        v_title = QVBoxLayout()
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("pageTitle")
        self.lbl_sub = QLabel()
        self.lbl_sub.setObjectName("pageSubtitle")
        v_title.addWidget(self.lbl_title)
        v_title.addWidget(self.lbl_sub)
        top_box.addLayout(v_title)

        top_box.addStretch()

        self.btn_manual = QPushButton()
        self.btn_manual.setProperty("class", "primary")
        self.btn_manual.clicked.connect(self.add_manual_entry_dialog)
        top_box.addWidget(self.btn_manual)

        layout.addLayout(top_box)

        # KPI Stat Cards Row
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)

        self.card_in = self.create_stat_card("", "0")
        self.card_present = self.create_stat_card("", "0")
        self.card_hours = self.create_stat_card("", "0.0h")

        cards_layout.addWidget(self.card_in)
        cards_layout.addWidget(self.card_present)
        cards_layout.addWidget(self.card_hours)
        layout.addLayout(cards_layout)

        # Filter bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(10)

        self.txt_search = QLineEdit()
        self.txt_search.textChanged.connect(self.refresh_table)
        filter_bar.addWidget(self.txt_search)

        self.btn_refresh = QPushButton()
        self.btn_refresh.clicked.connect(self.refresh_table)
        filter_bar.addWidget(self.btn_refresh)

        layout.addLayout(filter_bar)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table)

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
        card.title_label = lbl_t
        card.value_label = lbl_v
        return card

    def retranslate_ui(self):
        self.lbl_title.setText(tr("log_title"))
        self.lbl_sub.setText(tr("log_sub"))
        self.btn_manual.setText(tr("log_btn_manual"))
        self.card_in.title_label.setText(tr("log_kpi_in"))
        self.card_present.title_label.setText(tr("log_kpi_present"))
        self.card_hours.title_label.setText(tr("log_kpi_hours"))
        self.txt_search.setPlaceholderText(tr("log_search_placeholder"))
        self.btn_refresh.setText(tr("btn_refresh"))
        self.table.setHorizontalHeaderLabels([
            tr("col_employee"), tr("col_company"), tr("col_in"), tr("col_out"),
            tr("col_lunch"), tr("col_morning"), tr("col_total_pause"), tr("col_net"),
            tr("col_status"), tr("col_actions")
        ])
        self.refresh_table()

    def refresh_table(self):
        entries = self.db.get_entries()
        search = self.txt_search.text().strip().lower()

        today_str = date.today().isoformat()
        today_in_count = 0
        present_count = 0
        today_net_minutes = 0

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

        self.card_in.value_label.setText(str(today_in_count))
        self.card_present.value_label.setText(str(present_count))
        self.card_hours.value_label.setText(format_minutes_hhmm(today_net_minutes))

        self.table.setRowCount(len(filtered))

        for row_idx, e in enumerate(filtered):
            calc = calculate_entry_durations(e)
            dt_in = calc["dt_in"]
            dt_out = calc["dt_out"]

            in_str = dt_in.strftime("%d/%m/%Y %H:%M") if dt_in else "—"
            out_str = dt_out.strftime("%d/%m/%Y %H:%M") if dt_out else tr("status_in_progress")

            lunch_str = f"{calc['lunch_break_minutes']} min"
            morning_str = "30 min" if calc["morning_break_enabled"] else tr("pause_no")
            total_pause_str = f"{calc['total_break_minutes']} min"
            net_str = calc["net_str"]
            status_str = tr("status_complete") if dt_out else tr("status_active")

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

            for col_idx, item in enumerate(items):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col_idx >= 2 else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                if col_idx == 7:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                    item.setForeground(Qt.GlobalColor.white)
                self.table.setItem(row_idx, col_idx, item)

            action_widget = QWidget()
            h_btn = QHBoxLayout(action_widget)
            h_btn.setContentsMargins(4, 2, 4, 2)
            h_btn.setSpacing(6)

            btn_edit = QPushButton(tr("btn_edit"))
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
        dialog.setWindowTitle(tr("log_dlg_edit_title", name=entry.get("employee_name")))
        dialog.setFixedWidth(460)

        form = QFormLayout(dialog)
        form.setSpacing(14)

        lbl_emp = QLabel(f"<b>{entry.get('employee_name')}</b> ({entry.get('employee_company')})")
        form.addRow(f"{tr('col_employee')}:", lbl_emp)

        dt_in_edit = QDateTimeEdit()
        dt_in_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        dt_in = parse_iso_datetime(entry.get("clock_in"))
        if dt_in:
            dt_in_edit.setDateTime(QDateTime(dt_in))
        form.addRow(tr("log_lbl_in"), dt_in_edit)

        chk_has_out = QCheckBox(tr("log_has_out"))
        dt_out = parse_iso_datetime(entry.get("clock_out"))
        chk_has_out.setChecked(dt_out is not None)

        dt_out_edit = QDateTimeEdit()
        dt_out_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        dt_out_edit.setDateTime(QDateTime(dt_out if dt_out else datetime.now()))
        dt_out_edit.setEnabled(dt_out is not None)

        chk_has_out.toggled.connect(dt_out_edit.setEnabled)
        form.addRow("", chk_has_out)
        form.addRow(tr("log_lbl_out"), dt_out_edit)

        spin_lunch = QSpinBox()
        spin_lunch.setRange(0, 240)
        spin_lunch.setValue(entry.get("lunch_break_minutes", 60))
        spin_lunch.setSuffix(" min")
        form.addRow(tr("log_lbl_lunch"), spin_lunch)

        chk_morning = QCheckBox(tr("log_chk_morning"))
        chk_morning.setChecked(bool(entry.get("morning_break_enabled", 0)))
        form.addRow(tr("log_lbl_morning"), chk_morning)

        txt_notes = QLineEdit(entry.get("notes") or "")
        form.addRow(tr("log_lbl_notes"), txt_notes)

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton(tr("btn_cancel"))
        btn_cancel.clicked.connect(dialog.reject)
        btn_save = QPushButton(tr("btn_save_changes"))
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
            QMessageBox.information(self, tr("log_no_emp_title"), tr("log_no_emp_msg"))
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(tr("log_dlg_new_title"))
        dialog.setFixedWidth(460)

        form = QFormLayout(dialog)
        form.setSpacing(14)

        combo_emp = QComboBox()
        for e in emps:
            combo_emp.addItem(f"{e['name']} ({e['company']})", e["id"])
        form.addRow(f"{tr('col_employee')} *:", combo_emp)

        dt_in_edit = QDateTimeEdit(QDateTime.currentDateTime().addSecs(-8 * 3600))
        dt_in_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        form.addRow(tr("log_lbl_in"), dt_in_edit)

        dt_out_edit = QDateTimeEdit(QDateTime.currentDateTime())
        dt_out_edit.setDisplayFormat("dd/MM/yyyy HH:mm:ss")
        form.addRow(tr("log_lbl_out"), dt_out_edit)

        spin_lunch = QSpinBox()
        spin_lunch.setRange(0, 240)
        spin_lunch.setValue(60)
        spin_lunch.setSuffix(" min")
        form.addRow(tr("log_lbl_lunch"), spin_lunch)

        chk_morning = QCheckBox(tr("log_chk_morning"))
        chk_morning.setChecked(False)
        form.addRow(tr("log_lbl_morning"), chk_morning)

        def on_emp_change():
            emp_id = combo_emp.currentData()
            emp = self.db.get_employee_by_id(emp_id)
            if emp:
                spin_lunch.setValue(emp.get("default_lunch_break_minutes", 60))
                chk_morning.setChecked(bool(emp.get("default_morning_break", 0)))

        combo_emp.currentIndexChanged.connect(on_emp_change)
        on_emp_change()

        btn_box = QHBoxLayout()
        btn_cancel = QPushButton(tr("btn_cancel"))
        btn_cancel.clicked.connect(dialog.reject)
        btn_save = QPushButton(tr("btn_create_entry"))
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
            tr("log_del_title"),
            tr("log_del_msg"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_entry(entry_id)
            self.refresh_table()
            self.data_changed.emit()
