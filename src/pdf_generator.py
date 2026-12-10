"""
PDF Generation module for ZeitTrack / Nudge.
Uses ReportLab to generate clean, professional PDFs for:
1. Manual Reports (custom date range from day X to day Y)
2. Automatic Weekly Reports (saved per person and per week in organized folders)
"""

import os
from datetime import datetime, date
from typing import List, Dict, Any, Optional

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

from src.calculations import calculate_entry_durations, format_minutes_hhmm, parse_iso_datetime
from src.i18n import tr, get_weekdays_short

class PDFReportGenerator:
    def __init__(self, company_name: str = "ZeitTrack Systems"):
        self.company_name = company_name
        self.styles = getSampleStyleSheet()
        self._init_custom_styles()

    def _init_custom_styles(self):
        primary_color = colors.HexColor("#1e293b")
        accent_color = colors.HexColor("#2563eb")
        text_dark = colors.HexColor("#0f172a")

        self.styles.add(ParagraphStyle(
            name="ReportTitle",
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=primary_color,
            alignment=TA_LEFT
        ))
        self.styles.add(ParagraphStyle(
            name="ReportSubtitle",
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#64748b"),
            alignment=TA_LEFT
        ))
        self.styles.add(ParagraphStyle(
            name="CompanyHeader",
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=17,
            textColor=accent_color,
            alignment=TA_RIGHT
        ))
        self.styles.add(ParagraphStyle(
            name="MetaText",
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#475569"),
            alignment=TA_RIGHT
        ))
        self.styles.add(ParagraphStyle(
            name="SectionHeading",
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=primary_color,
            spaceBefore=10,
            spaceAfter=6
        ))
        self.styles.add(ParagraphStyle(
            name="CardValue",
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=accent_color,
            alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            name="CardLabel",
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#64748b"),
            alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            name="TableHeader",
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.white,
            alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            name="TableCell",
            fontName="Helvetica",
            fontSize=8,
            leading=10.5,
            textColor=text_dark,
            alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            name="TableCellBold",
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10.5,
            textColor=text_dark,
            alignment=TA_CENTER
        ))
        self.styles.add(ParagraphStyle(
            name="FooterNote",
            fontName="Helvetica-Oblique",
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#94a3b8"),
            alignment=TA_RIGHT
        ))

    def generate_employee_report(
        self,
        output_filepath: str,
        employee: Dict[str, Any],
        entries: List[Dict[str, Any]],
        report_title: str,
        period_str: str,
        is_weekly: bool = False
    ) -> str:
        """
        Generates a PDF report for a single employee over a set of entries.
        """
        os.makedirs(os.path.dirname(os.path.abspath(output_filepath)), exist_ok=True)
        doc = SimpleDocTemplate(
            output_filepath,
            pagesize=A4,
            leftMargin=15 * mm,
            rightMargin=15 * mm,
            topMargin=15 * mm,
            bottomMargin=15 * mm
        )

        story = []

        # ── 1. Top Header ──
        header_table_data = [
            [
                Paragraph(f"<b>{report_title}</b>", self.styles["ReportTitle"]),
                Paragraph(f"<b>{self.company_name}</b>", self.styles["CompanyHeader"])
            ],
            [
                Paragraph(f"{tr('pdf_period')} <b>{period_str}</b>", self.styles["ReportSubtitle"]),
                Paragraph(f"{tr('pdf_generated')} {datetime.now().strftime('%d/%m/%Y %H:%M')}", self.styles["MetaText"])
            ]
        ]
        t_header = Table(header_table_data, colWidths=[105 * mm, 75 * mm])
        t_header.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 2),
            ('TOPPADDING', (0,0), (-1,-1), 2),
            ('LEFTPADDING', (0,0), (-1,-1), 0),
            ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(t_header)
        story.append(Spacer(1, 8 * mm))

        # ── 2. Employee Details Card ──
        emp_name = employee.get("name", "—")
        emp_company = employee.get("company", "—")
        emp_email = employee.get("email", "—") or "—"
        emp_uid = employee.get("uid", "—")
        def_lunch = employee.get("default_lunch_break_minutes", 60)
        def_morning = tr("pdf_enabled_30") if employee.get("default_morning_break") else tr("pdf_disabled")

        emp_info_data = [
            [
                Paragraph(f"<b>{tr('pdf_employee')}</b>", self.styles["TableCellBold"]),
                Paragraph(emp_name, self.styles["TableCell"]),
                Paragraph(f"<b>{tr('pdf_company')}</b>", self.styles["TableCellBold"]),
                Paragraph(emp_company, self.styles["TableCell"])
            ],
            [
                Paragraph("<b>NFC UID:</b>", self.styles["TableCellBold"]),
                Paragraph(emp_uid, self.styles["TableCell"]),
                Paragraph(f"<b>{tr('pdf_email')}</b>", self.styles["TableCellBold"]),
                Paragraph(emp_email, self.styles["TableCell"])
            ],
            [
                Paragraph(f"<b>{tr('pdf_def_lunch')}</b>", self.styles["TableCellBold"]),
                Paragraph(f"{def_lunch} min", self.styles["TableCell"]),
                Paragraph(f"<b>{tr('pdf_def_morning')}</b>", self.styles["TableCellBold"]),
                Paragraph(def_morning, self.styles["TableCell"])
            ]
        ]
        t_emp = Table(emp_info_data, colWidths=[38 * mm, 52 * mm, 38 * mm, 52 * mm])
        t_emp.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8fafc")),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(t_emp)
        story.append(Spacer(1, 6 * mm))

        # ── 3. Calculations & Aggregations ──
        total_gross_min = 0
        total_net_min = 0
        total_lunch_min = 0
        total_morning_min = 0
        days_set = set()

        table_rows = [
            [
                Paragraph(f"<b>{tr('col_date')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('col_day')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('col_in')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('col_out')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('col_lunch')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('col_morning')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('pdf_col_gross')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('pdf_col_net')}</b>", self.styles["TableHeader"]),
                Paragraph(f"<b>{tr('col_status')}</b>", self.styles["TableHeader"]),
            ]
        ]

        weekday_names = get_weekdays_short()

        # Sort chronologically
        sorted_entries = sorted(entries, key=lambda x: x.get("clock_in", ""))

        for e in sorted_entries:
            calc = calculate_entry_durations(e)
            dt_in = calc["dt_in"]
            dt_out = calc["dt_out"]

            if dt_in:
                date_str = dt_in.strftime("%d/%m/%Y")
                day_name = weekday_names[dt_in.weekday()]
                time_in_str = dt_in.strftime("%H:%M")
                days_set.add(dt_in.date())
            else:
                date_str, day_name, time_in_str = "—", "—", "—"

            time_out_str = dt_out.strftime("%H:%M") if dt_out else tr("status_in_progress")
            lunch_str = f"{calc['lunch_break_minutes']}m"
            morning_str = "30m" if calc["morning_break_enabled"] else "0m"
            gross_str = calc["gross_str"]
            net_str = format_minutes_hhmm(calc["net_minutes"])
            status_str = tr("status_complete") if dt_out else tr("status_active")

            total_gross_min += calc["gross_minutes"]
            total_net_min += calc["net_minutes"]
            total_lunch_min += calc["lunch_break_minutes"]
            total_morning_min += calc["morning_break_minutes"]

            table_rows.append([
                Paragraph(date_str, self.styles["TableCell"]),
                Paragraph(day_name, self.styles["TableCellBold"]),
                Paragraph(time_in_str, self.styles["TableCell"]),
                Paragraph(time_out_str, self.styles["TableCell"]),
                Paragraph(lunch_str, self.styles["TableCell"]),
                Paragraph(morning_str, self.styles["TableCell"]),
                Paragraph(gross_str, self.styles["TableCell"]),
                Paragraph(f"<b>{net_str}</b>", self.styles["TableCellBold"]),
                Paragraph(status_str, self.styles["TableCell"])
            ])

        total_pausas_min = total_lunch_min + total_morning_min

        # ── 4. Summary KPI Cards ──
        kpi_data = [
            [
                Paragraph(format_minutes_hhmm(total_net_min), self.styles["CardValue"]),
                Paragraph(format_minutes_hhmm(total_gross_min), self.styles["CardValue"]),
                Paragraph(format_minutes_hhmm(total_pausas_min), self.styles["CardValue"]),
                Paragraph(str(len(days_set)), self.styles["CardValue"]),
                Paragraph(str(len(entries)), self.styles["CardValue"])
            ],
            [
                Paragraph(tr("rep_kpi_net"), self.styles["CardLabel"]),
                Paragraph(tr("rep_kpi_gross"), self.styles["CardLabel"]),
                Paragraph(tr("rep_kpi_pause"), self.styles["CardLabel"]),
                Paragraph(tr("rep_kpi_days"), self.styles["CardLabel"]),
                Paragraph(tr("rep_kpi_count"), self.styles["CardLabel"])
            ]
        ]
        t_kpi = Table(kpi_data, colWidths=[36 * mm, 36 * mm, 36 * mm, 36 * mm, 36 * mm])
        t_kpi.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f1f5f9")),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#cbd5e1")),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('TOPPADDING', (0,0), (-1,0), 6),
            ('BOTTOMPADDING', (0,1), (-1,1), 6),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ]))
        story.append(t_kpi)
        story.append(Spacer(1, 6 * mm))

        # ── 5. Detailed Table ──
        story.append(Paragraph(f"<b>{tr('pdf_section_details')}</b>", self.styles["SectionHeading"]))
        
        # Col widths summing to 180mm
        col_widths = [22 * mm, 14 * mm, 18 * mm, 18 * mm, 22 * mm, 20 * mm, 20 * mm, 24 * mm, 22 * mm]
        t_details = Table(table_rows, colWidths=col_widths, repeatRows=1)
        
        t_details_style = [
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1e293b")),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e2e8f0")),
            ('TOPPADDING', (0,0), (-1,-1), 4),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ]
        # Alternating row colors
        for i in range(1, len(table_rows)):
            bg = colors.HexColor("#ffffff") if i % 2 != 0 else colors.HexColor("#f8fafc")
            t_details_style.append(('BACKGROUND', (0, i), (-1, i), bg))

        t_details.setStyle(TableStyle(t_details_style))
        story.append(t_details)
        story.append(Spacer(1, 10 * mm))

        # ── 6. Signature & Validation Block ──
        sig_data = [
            [
                Paragraph(f"{tr('pdf_sig_emp')} ____________________________", self.styles["TableCellBold"]),
                Paragraph(f"{tr('pdf_sig_mgr')} ____________________________", self.styles["TableCellBold"])
            ]
        ]
        t_sig = Table(sig_data, colWidths=[90 * mm, 90 * mm])
        t_sig.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('TOPPADDING', (0,0), (-1,-1), 12),
        ]))
        story.append(KeepTogether([
            t_sig,
            Spacer(1, 6 * mm),
            HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1")),
            Spacer(1, 2 * mm),
            Paragraph(
                tr("pdf_footer"),
                self.styles["FooterNote"]
            )
        ]))

        doc.build(story)
        return output_filepath

    def generate_all_weekly_reports(
        self,
        target_week_date: date,
        employees: List[Dict[str, Any]],
        get_entries_fn,
        output_base_dir: str
    ) -> List[Dict[str, Any]]:
        """
        Automatic generation: creates and saves a PDF per person for the specified week.
        Folder structure: output_base_dir/Semana_XX_YYYY/[Nombre_Empleado]_Semana_XX.pdf
        """
        iso_year, iso_week, iso_day = target_week_date.isocalendar()
        from datetime import timedelta
        monday = target_week_date - timedelta(days=iso_day - 1)
        sunday = monday + timedelta(days=6)

        week_folder = os.path.join(output_base_dir, f"Semana_{iso_week:02d}_{iso_year}")
        os.makedirs(week_folder, exist_ok=True)

        start_str = monday.strftime("%Y-%m-%d")
        end_str = sunday.strftime("%Y-%m-%d")
        period_str = tr("pdf_week_period", week=iso_week, monday=monday.strftime("%d/%m/%Y"), sunday=sunday.strftime("%d/%m/%Y"))

        generated = []
        for emp in employees:
            entries = get_entries_fn(employee_id=emp["id"], start_date=start_str, end_date=end_str)
            if not entries:
                continue

            safe_name = "".join(c for c in emp["name"] if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
            filename = f"{safe_name}_KW_{iso_week:02d}_{iso_year}.pdf"
            filepath = os.path.join(week_folder, filename)

            self.generate_employee_report(
                output_filepath=filepath,
                employee=emp,
                entries=entries,
                report_title=tr("pdf_weekly_title", week=iso_week),
                period_str=period_str,
                is_weekly=True
            )
            generated.append({
                "employee_name": emp["name"],
                "company": emp["company"],
                "week": iso_week,
                "year": iso_year,
                "entries_count": len(entries),
                "filepath": filepath
            })

        return generated
