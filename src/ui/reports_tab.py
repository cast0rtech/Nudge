"""
Reports Tab (Manual Date-Range & Automatic Weekly Reports) for ZeitTrack / Nudge.
Implements:
1. Manual Reports: user defines date range (from day X to day Y), filters by employee/company, exports PDF.
2. Automatic Weekly Reports: batch-generates and saves individual PDFs per person and per week in organized folders.
"""

import os
from datetime import date
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QDateEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView, QFrame,
    QTabWidget, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QDate

from src.database import Database
from src.calculations import calculate_entry_durations, format_minutes_hhmm, get_week_bounds
from src.pdf_generator import PDFReportGenerator
from src.i18n import tr, get_weekdays_short

class ReportsTab(QWidget):
    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.pdf_generator = PDFReportGenerator(company_name=self.db.get_setting("company_name", "ZeitTrack Systems"))
        self.init_ui()
        self.retranslate_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("pageTitle")
        self.lbl_sub = QLabel()
        self.lbl_sub.setObjectName("pageSubtitle")
        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_sub)

        self.sub_tabs = QTabWidget()
        self.tab_manual = QWidget()
        self.tab_weekly = QWidget()

        self.sub_tabs.addTab(self.tab_manual, "")
        self.sub_tabs.addTab(self.tab_weekly, "")

        self.init_manual_tab()
        self.init_weekly_tab()

        layout.addWidget(self.sub_tabs)

    def init_manual_tab(self):
        layout = QVBoxLayout(self.tab_manual)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        filter_card = QFrame()
        filter_card.setProperty("class", "card")
        f_layout = QHBoxLayout(filter_card)
        f_layout.setContentsMargins(14, 12, 14, 12)
        f_layout.setSpacing(12)

        v_emp = QVBoxLayout()
        self.lbl_e = QLabel()
        self.lbl_e.setStyleSheet("font-size: 11px; font-weight: 600; color: #8b95ab;")
        self.combo_emp = QComboBox()
        v_emp.addWidget(self.lbl_e)
        v_emp.addWidget(self.combo_emp)
        f_layout.addLayout(v_emp)

        v_comp = QVBoxLayout()
        self.lbl_c = QLabel()
        self.lbl_c.setStyleSheet("font-size: 11px; font-weight: 600; color: #8b95ab;")
        self.combo_comp = QComboBox()
        v_comp.addWidget(self.lbl_c)
        v_comp.addWidget(self.combo_comp)
        f_layout.addLayout(v_comp)

        v_from = QVBoxLayout()
        self.lbl_f = QLabel()
        self.lbl_f.setStyleSheet("font-size: 11px; font-weight: 600; color: #8b95ab;")
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        today = date.today()
        first_of_month = date(today.year, today.month, 1)
        self.date_from.setDate(QDate(first_of_month.year, first_of_month.month, first_of_month.day))
        v_from.addWidget(self.lbl_f)
        v_from.addWidget(self.date_from)
        f_layout.addLayout(v_from)

        v_to = QVBoxLayout()
        self.lbl_t = QLabel()
        self.lbl_t.setStyleSheet("font-size: 11px; font-weight: 600; color: #8b95ab;")
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate(today.year, today.month, today.day))
        v_to.addWidget(self.lbl_t)
        v_to.addWidget(self.date_to)
        f_layout.addLayout(v_to)

        v_actions = QVBoxLayout()
        v_actions.addWidget(QLabel(""))
        h_btn = QHBoxLayout()

        self.btn_preview = QPushButton()
        self.btn_preview.setProperty("class", "primary")
        self.btn_preview.clicked.connect(self.generate_manual_preview)
        h_btn.addWidget(self.btn_preview)

        self.btn_pdf = QPushButton()
        self.btn_pdf.setProperty("class", "success")
        self.btn_pdf.clicked.connect(self.export_manual_pdf)
        h_btn.addWidget(self.btn_pdf)

        v_actions.addLayout(h_btn)
        f_layout.addLayout(v_actions)

        layout.addWidget(filter_card)

        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self.kpi_net = self.create_mini_kpi("", "0h 00m")
        self.kpi_gross = self.create_mini_kpi("", "0h 00m")
        self.kpi_pause = self.create_mini_kpi("", "0h 00m")
        self.kpi_days = self.create_mini_kpi("", "0")
        self.kpi_count = self.create_mini_kpi("", "0")
        kpi_row.addWidget(self.kpi_net)
        kpi_row.addWidget(self.kpi_gross)
        kpi_row.addWidget(self.kpi_pause)
        kpi_row.addWidget(self.kpi_days)
        kpi_row.addWidget(self.kpi_count)
        layout.addLayout(kpi_row)

        self.manual_table = QTableWidget()
        self.manual_table.setColumnCount(10)
        self.manual_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.manual_table.horizontalHeader().setStretchLastSection(True)
        self.manual_table.verticalHeader().setVisible(False)
        self.manual_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.manual_table.setAlternatingRowColors(True)
        layout.addWidget(self.manual_table)

    def create_mini_kpi(self, title: str, value: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "statCard")
        v = QVBoxLayout(card)
        v.setContentsMargins(10, 8, 10, 8)
        v.setSpacing(2)
        lbl_t = QLabel(title)
        lbl_t.setProperty("class", "statTitle")
        lbl_v = QLabel(value)
        lbl_v.setProperty("class", "statNumber")
        lbl_v.setStyleSheet("font-size: 18px;")
        v.addWidget(lbl_t)
        v.addWidget(lbl_v)
        card.title_label = lbl_t
        card.val_label = lbl_v
        return card

    def init_weekly_tab(self):
        layout = QVBoxLayout(self.tab_weekly)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        info_card = QFrame()
        info_card.setProperty("class", "card")
        i_layout = QVBoxLayout(info_card)
        i_layout.setContentsMargins(16, 14, 16, 14)
        i_layout.setSpacing(8)

        self.lbl_info_title = QLabel()
        self.lbl_info_title.setStyleSheet("font-size: 15px; font-weight: bold; color: #3d7fff;")
        self.lbl_info_desc = QLabel()
        self.lbl_info_desc.setStyleSheet("color: #8b95ab; font-size: 12.5px; line-height: 1.4;")
        self.lbl_info_desc.setWordWrap(True)
        i_layout.addWidget(self.lbl_info_title)
        i_layout.addWidget(self.lbl_info_desc)

        layout.addWidget(info_card)

        w_controls = QHBoxLayout()
        w_controls.setSpacing(14)

        v_wdate = QVBoxLayout()
        self.lbl_pick = QLabel()
        self.lbl_pick.setStyleSheet("font-size: 11px; font-weight: 600; color: #8b95ab;")
        self.date_weekly_picker = QDateEdit()
        self.date_weekly_picker.setCalendarPopup(True)
        today = date.today()
        self.date_weekly_picker.setDate(QDate(today.year, today.month, today.day))
        self.date_weekly_picker.dateChanged.connect(self.update_weekly_label)
        v_wdate.addWidget(self.lbl_pick)
        v_wdate.addWidget(self.date_weekly_picker)
        w_controls.addLayout(v_wdate)

        v_wlabel = QVBoxLayout()
        v_wlabel.addWidget(QLabel(""))
        self.lbl_week_details = QLabel()
        self.lbl_week_details.setStyleSheet("font-size: 13px; font-weight: bold; color: #e8ecf4;")
        v_wlabel.addWidget(self.lbl_week_details)
        w_controls.addLayout(v_wlabel)

        w_controls.addStretch()

        v_wgen = QVBoxLayout()
        v_wgen.addWidget(QLabel(""))
        self.btn_gen_weekly = QPushButton()
        self.btn_gen_weekly.setProperty("class", "primary")
        self.btn_gen_weekly.setFixedHeight(38)
        self.btn_gen_weekly.clicked.connect(self.run_automatic_weekly_reports)
        v_wgen.addWidget(self.btn_gen_weekly)
        w_controls.addLayout(v_wgen)

        v_wfolder = QVBoxLayout()
        v_wfolder.addWidget(QLabel(""))
        self.btn_open_folder = QPushButton()
        self.btn_open_folder.setFixedHeight(38)
        self.btn_open_folder.clicked.connect(self.open_auto_reports_folder)
        v_wfolder.addWidget(self.btn_open_folder)
        w_controls.addLayout(v_wfolder)

        layout.addLayout(w_controls)

        self.lbl_res = QLabel()
        self.lbl_res.setStyleSheet("font-size: 13px; font-weight: bold; color: #e8ecf4; margin-top: 10px;")
        layout.addWidget(self.lbl_res)

        self.weekly_table = QTableWidget()
        self.weekly_table.setColumnCount(6)
        self.weekly_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.weekly_table.horizontalHeader().setStretchLastSection(True)
        self.weekly_table.verticalHeader().setVisible(False)
        self.weekly_table.setAlternatingRowColors(True)
        layout.addWidget(self.weekly_table)

    def retranslate_ui(self):
        self.lbl_title.setText(tr("rep_title"))
        self.lbl_sub.setText(tr("rep_sub"))
        self.sub_tabs.setTabText(0, tr("rep_tab_manual"))
        self.sub_tabs.setTabText(1, tr("rep_tab_weekly"))

        self.lbl_e.setText(tr("rep_lbl_emp"))
        self.lbl_c.setText(tr("rep_lbl_comp"))
        self.lbl_f.setText(tr("rep_lbl_from"))
        self.lbl_t.setText(tr("rep_lbl_to"))
        self.btn_preview.setText(tr("rep_btn_preview"))
        self.btn_pdf.setText(tr("rep_btn_export"))

        self.kpi_net.title_label.setText(tr("rep_kpi_net"))
        self.kpi_gross.title_label.setText(tr("rep_kpi_gross"))
        self.kpi_pause.title_label.setText(tr("rep_kpi_pause"))
        self.kpi_days.title_label.setText(tr("rep_kpi_days"))
        self.kpi_count.title_label.setText(tr("rep_kpi_count"))

        self.manual_table.setHorizontalHeaderLabels([
            tr("col_date"), tr("col_day"), tr("col_employee"), tr("col_company"),
            tr("col_in"), tr("col_out"), tr("col_lunch"), tr("col_morning"),
            tr("col_total_pause"), tr("col_net")
        ])

        self.lbl_info_title.setText(tr("rep_weekly_info_title"))
        self.lbl_info_desc.setText(tr("rep_weekly_info_desc"))
        self.lbl_pick.setText(tr("rep_lbl_pick_week"))
        self.btn_gen_weekly.setText(tr("rep_btn_gen_weekly"))
        self.btn_open_folder.setText(tr("rep_btn_open_folder"))
        self.lbl_res.setText(tr("rep_weekly_hist"))
        self.weekly_table.setHorizontalHeaderLabels([
            tr("col_employee"), tr("col_company"), tr("col_week"),
            tr("col_entries"), tr("col_pdf_path"), tr("col_actions")
        ])

        self.refresh_dropdowns()
        self.update_weekly_label()
        self.generate_manual_preview()

    def update_weekly_label(self):
        qdate = self.date_weekly_picker.date()
        target_d = date(qdate.year(), qdate.month(), qdate.day())
        monday, sunday, iso_year, iso_week = get_week_bounds(target_d)
        self.lbl_week_details.setText(
            tr("rep_week_details", week=iso_week, year=iso_year, monday=monday.strftime("%d/%m/%Y"), sunday=sunday.strftime("%d/%m/%Y"))
        )

    def refresh_dropdowns(self):
        self.combo_emp.clear()
        self.combo_emp.addItem(tr("rep_all_emps"), None)
        employees = self.db.get_employees()
        for emp in employees:
            self.combo_emp.addItem(f"{emp['name']} ({emp['company']})", emp["id"])

        self.combo_comp.clear()
        self.combo_comp.addItem(tr("rep_all_comps"), None)
        companies = sorted(list(set(e["company"] for e in employees if e.get("company"))))
        for comp in companies:
            self.combo_comp.addItem(comp, comp)

    def get_manual_filtered_entries(self):
        emp_id = self.combo_emp.currentData()
        company = self.combo_comp.currentData()
        q_from = self.date_from.date()
        q_to = self.date_to.date()

        start_str = f"{q_from.year():04d}-{q_from.month():02d}-{q_from.day():02d}"
        end_str = f"{q_to.year():04d}-{q_to.month():02d}-{q_to.day():02d}"

        return self.db.get_entries(
            employee_id=emp_id,
            company=company,
            start_date=start_str,
            end_date=end_str
        )

    def generate_manual_preview(self):
        entries = self.get_manual_filtered_entries()

        total_net = 0
        total_gross = 0
        total_pause = 0
        days_set = set()

        self.manual_table.setRowCount(len(entries))
        weekday_names = get_weekdays_short()

        sorted_entries = sorted(entries, key=lambda x: x.get("clock_in", ""))

        for row_idx, e in enumerate(sorted_entries):
            calc = calculate_entry_durations(e)
            dt_in = calc["dt_in"]
            dt_out = calc["dt_out"]

            if dt_in:
                date_str = dt_in.strftime("%d/%m/%Y")
                day_str = weekday_names[dt_in.weekday()]
                in_str = dt_in.strftime("%H:%M")
                days_set.add(dt_in.date())
            else:
                date_str, day_str, in_str = "—", "—", "—"

            out_str = dt_out.strftime("%H:%M") if dt_out else tr("status_in_progress")
            lunch_str = f"{calc['lunch_break_minutes']} min"
            morning_str = "30 min" if calc["morning_break_enabled"] else tr("pause_no")
            total_pause_str = f"{calc['total_break_minutes']} min"
            net_str = calc["net_str"]

            total_net += calc["net_minutes"]
            total_gross += calc["gross_minutes"]
            total_pause += calc["total_break_minutes"]

            items = [
                QTableWidgetItem(date_str),
                QTableWidgetItem(day_str),
                QTableWidgetItem(e.get("employee_name", "")),
                QTableWidgetItem(e.get("employee_company", "")),
                QTableWidgetItem(in_str),
                QTableWidgetItem(out_str),
                QTableWidgetItem(lunch_str),
                QTableWidgetItem(morning_str),
                QTableWidgetItem(total_pause_str),
                QTableWidgetItem(net_str),
            ]

            for col_idx, item in enumerate(items):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col_idx not in (2, 3) else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                if col_idx == 9:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                self.manual_table.setItem(row_idx, col_idx, item)

        self.manual_table.resizeColumnsToContents()

        self.kpi_net.val_label.setText(format_minutes_hhmm(total_net))
        self.kpi_gross.val_label.setText(format_minutes_hhmm(total_gross))
        self.kpi_pause.val_label.setText(format_minutes_hhmm(total_pause))
        self.kpi_days.val_label.setText(str(len(days_set)))
        self.kpi_count.val_label.setText(str(len(entries)))

    def export_manual_pdf(self):
        self.pdf_generator.company_name = self.db.get_setting("company_name", "ZeitTrack Systems")
        entries = self.get_manual_filtered_entries()
        if not entries:
            QMessageBox.information(self, tr("rep_no_data_title"), tr("rep_no_data_msg"))
            return

        q_from = self.date_from.date()
        q_to = self.date_to.date()
        period_str = tr("pdf_manual_period", start=q_from.toString("dd/MM/yyyy"), end=q_to.toString("dd/MM/yyyy"))

        emp_id = self.combo_emp.currentData()
        if emp_id:
            emp = self.db.get_employee_by_id(emp_id)
            target_employees = [emp]
        else:
            all_emp_ids = sorted(list(set(e["employee_id"] for e in entries)))
            target_employees = [self.db.get_employee_by_id(eid) for eid in all_emp_ids]

        default_folder = self.db.get_setting("reports_folder")
        os.makedirs(default_folder, exist_ok=True)

        if len(target_employees) == 1:
            emp = target_employees[0]
            safe_name = "".join(c for c in emp["name"] if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
            default_filename = os.path.join(default_folder, f"Report_{safe_name}_{q_from.toString('yyyyMMdd')}_{q_to.toString('yyyyMMdd')}.pdf")

            save_path, _ = QFileDialog.getSaveFileName(self, tr("rep_save_dialog"), default_filename, "PDF Files (*.pdf)")
            if not save_path:
                return

            self.pdf_generator.generate_employee_report(
                output_filepath=save_path,
                employee=emp,
                entries=entries,
                report_title=tr("pdf_manual_title"),
                period_str=period_str
            )
            reply = QMessageBox.question(
                self, tr("rep_pdf_done_title"),
                tr("rep_pdf_done_msg", path=save_path),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                os.startfile(save_path)
        else:
            folder = QFileDialog.getExistingDirectory(self, tr("rep_select_folder"), default_folder)
            if not folder:
                return

            generated_files = []
            for emp in target_employees:
                emp_entries = [e for e in entries if e["employee_id"] == emp["id"]]
                if not emp_entries:
                    continue
                safe_name = "".join(c for c in emp["name"] if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
                filepath = os.path.join(folder, f"Report_{safe_name}_{q_from.toString('yyyyMMdd')}_{q_to.toString('yyyyMMdd')}.pdf")
                self.pdf_generator.generate_employee_report(
                    output_filepath=filepath,
                    employee=emp,
                    entries=emp_entries,
                    report_title=tr("pdf_manual_title"),
                    period_str=period_str
                )
                generated_files.append(filepath)

            reply = QMessageBox.question(
                self, tr("rep_pdfs_done_title"),
                tr("rep_pdfs_done_msg", count=len(generated_files), folder=folder),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                os.startfile(folder)

    def run_automatic_weekly_reports(self):
        self.pdf_generator.company_name = self.db.get_setting("company_name", "ZeitTrack Systems")
        qdate = self.date_weekly_picker.date()
        target_d = date(qdate.year(), qdate.month(), qdate.day())
        employees = self.db.get_employees()
        if not employees:
            QMessageBox.information(self, tr("log_no_emp_title"), tr("rep_no_emp_msg"))
            return

        base_dir = self.db.get_setting("auto_reports_folder")
        results = self.pdf_generator.generate_all_weekly_reports(
            target_week_date=target_d,
            employees=employees,
            get_entries_fn=self.db.get_entries,
            output_base_dir=base_dir
        )

        if not results:
            QMessageBox.information(self, tr("rep_no_data_title"), tr("rep_no_week_data"))
            return

        self.weekly_table.setRowCount(len(results))
        for row_idx, r in enumerate(results):
            items = [
                QTableWidgetItem(r["employee_name"]),
                QTableWidgetItem(r["company"]),
                QTableWidgetItem(f"{r['week']} ({r['year']})"),
                QTableWidgetItem(str(r["entries_count"])),
                QTableWidgetItem(r["filepath"]),
            ]
            for col_idx, item in enumerate(items):
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter if col_idx in (2, 3) else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
                self.weekly_table.setItem(row_idx, col_idx, item)

            btn_open = QPushButton(tr("rep_btn_open_pdf"))
            btn_open.setFixedHeight(26)
            btn_open.clicked.connect(lambda _, fp=r["filepath"]: os.startfile(fp))
            self.weekly_table.setCellWidget(row_idx, 5, btn_open)

        self.weekly_table.resizeColumnsToContents()

        reply = QMessageBox.question(
            self,
            tr("rep_weekly_done_title"),
            tr("rep_weekly_done_msg", count=len(results), folder=os.path.dirname(results[0]["filepath"])),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            os.startfile(os.path.dirname(results[0]["filepath"]))

    def open_auto_reports_folder(self):
        base_dir = self.db.get_setting("auto_reports_folder")
        os.makedirs(base_dir, exist_ok=True)
        os.startfile(base_dir)
