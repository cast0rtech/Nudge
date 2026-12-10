"""
Settings Tab (Configuración / Einstellungen) for ZeitTrack / Nudge.
Handles system configuration, NFC reader diagnostics, company details, paths, and demo data tools.
"""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QComboBox, QFileDialog, QMessageBox, QCheckBox, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal

from src.database import Database
from src.i18n import tr, set_language
from src.nfc_reader import check_reader_connection

class SettingsTab(QWidget):
    language_changed = pyqtSignal(str)
    reader_changed = pyqtSignal(str)

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.init_ui()
        self.retranslate_ui()
        self.refresh_nfc_readers()

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        # Header
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("pageTitle")
        self.lbl_sub = QLabel()
        self.lbl_sub.setObjectName("pageSubtitle")
        layout.addWidget(self.lbl_title)
        layout.addWidget(self.lbl_sub)

        # ── Card 1: General Settings ──
        card = QFrame()
        card.setProperty("class", "card")
        card.setMaximumWidth(680)
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(24, 20, 24, 20)
        c_layout.setSpacing(14)

        v_comp = QVBoxLayout()
        self.lbl_c = QLabel()
        self.lbl_c.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        self.txt_company = QLineEdit(self.db.get_setting("company_name", "ZeitTrack Systems"))
        v_comp.addWidget(self.lbl_c)
        v_comp.addWidget(self.txt_company)
        c_layout.addLayout(v_comp)

        v_folder_man = QVBoxLayout()
        self.lbl_fm = QLabel()
        self.lbl_fm.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        h_fm = QHBoxLayout()
        self.txt_rep_folder = QLineEdit(self.db.get_setting("reports_folder"))
        self.btn_browse_man = QPushButton()
        self.btn_browse_man.clicked.connect(self.browse_manual_folder)
        h_fm.addWidget(self.txt_rep_folder)
        h_fm.addWidget(self.btn_browse_man)
        v_folder_man.addWidget(self.lbl_fm)
        v_folder_man.addLayout(h_fm)
        c_layout.addLayout(v_folder_man)

        v_folder_auto = QVBoxLayout()
        self.lbl_fa = QLabel()
        self.lbl_fa.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        h_fa = QHBoxLayout()
        self.txt_auto_folder = QLineEdit(self.db.get_setting("auto_reports_folder"))
        self.btn_browse_auto = QPushButton()
        self.btn_browse_auto.clicked.connect(self.browse_auto_folder)
        h_fa.addWidget(self.txt_auto_folder)
        h_fa.addWidget(self.btn_browse_auto)
        v_folder_auto.addWidget(self.lbl_fa)
        v_folder_auto.addLayout(h_fa)
        c_layout.addLayout(v_folder_auto)

        v_lang = QVBoxLayout()
        self.lbl_l = QLabel()
        self.lbl_l.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        self.combo_lang = QComboBox()
        self.combo_lang.addItem("Deutsch", "de")
        self.combo_lang.addItem("Español", "es")
        self.combo_lang.addItem("English", "en")
        current_lang = self.db.get_setting("language", "de")
        idx = self.combo_lang.findData(current_lang)
        if idx >= 0:
            self.combo_lang.setCurrentIndex(idx)
        v_lang.addWidget(self.lbl_l)
        v_lang.addWidget(self.combo_lang)
        c_layout.addLayout(v_lang)

        self.chk_auto_weekly = QCheckBox()
        self.chk_auto_weekly.setChecked(self.db.get_setting("auto_weekly_reports", "1") == "1")
        c_layout.addWidget(self.chk_auto_weekly)

        self.btn_save = QPushButton()
        self.btn_save.setProperty("class", "primary")
        self.btn_save.setFixedHeight(36)
        self.btn_save.clicked.connect(self.save_settings)
        c_layout.addWidget(self.btn_save)

        layout.addWidget(card)

        # ── Card 2: NFC Hardware Reader Diagnostics ──
        nfc_card = QFrame()
        nfc_card.setProperty("class", "card")
        nfc_card.setMaximumWidth(680)
        n_layout = QVBoxLayout(nfc_card)
        n_layout.setContentsMargins(20, 16, 20, 16)
        n_layout.setSpacing(12)

        self.lbl_nfc_title = QLabel()
        self.lbl_nfc_title.setStyleSheet("font-weight: bold; color: #e8ecf4; font-size: 13.5px;")
        n_layout.addWidget(self.lbl_nfc_title)

        self.lbl_nfc_status = QLabel()
        self.lbl_nfc_status.setWordWrap(True)
        n_layout.addWidget(self.lbl_nfc_status)

        v_reader = QVBoxLayout()
        self.lbl_reader_select = QLabel()
        self.lbl_reader_select.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        h_reader = QHBoxLayout()
        self.combo_reader = QComboBox()
        self.btn_check_nfc = QPushButton()
        self.btn_check_nfc.clicked.connect(self.refresh_nfc_readers)
        h_reader.addWidget(self.combo_reader, stretch=1)
        h_reader.addWidget(self.btn_check_nfc)
        v_reader.addWidget(self.lbl_reader_select)
        v_reader.addLayout(h_reader)
        n_layout.addLayout(v_reader)

        layout.addWidget(nfc_card)

        # ── Card 3: Utilities ──
        util_card = QFrame()
        util_card.setProperty("class", "card")
        util_card.setMaximumWidth(680)
        u_layout = QVBoxLayout(util_card)
        u_layout.setContentsMargins(20, 16, 20, 16)
        u_layout.setSpacing(12)

        self.lbl_util_title = QLabel()
        self.lbl_util_title.setStyleSheet("font-weight: bold; color: #e8ecf4; font-size: 13.5px;")
        u_layout.addWidget(self.lbl_util_title)

        h_util = QHBoxLayout()
        self.btn_seed = QPushButton()
        self.btn_seed.clicked.connect(self.seed_demo)
        h_util.addWidget(self.btn_seed)

        self.btn_db_loc = QPushButton()
        self.btn_db_loc.clicked.connect(self.open_db_folder)
        h_util.addWidget(self.btn_db_loc)
        h_util.addStretch()

        u_layout.addLayout(h_util)
        layout.addWidget(util_card)

        layout.addStretch()

        scroll.setWidget(container)
        outer.addWidget(scroll)

    def retranslate_ui(self):
        self.lbl_title.setText(tr("set_title"))
        self.lbl_sub.setText(tr("set_sub"))
        self.lbl_c.setText(tr("set_lbl_company"))
        self.lbl_fm.setText(tr("set_lbl_man_folder"))
        self.lbl_fa.setText(tr("set_lbl_auto_folder"))
        self.btn_browse_man.setText(tr("set_btn_browse"))
        self.btn_browse_auto.setText(tr("set_btn_browse"))
        self.lbl_l.setText(tr("set_lbl_lang"))
        self.chk_auto_weekly.setText(tr("set_chk_auto_weekly"))
        self.btn_save.setText(tr("set_btn_save"))

        self.lbl_nfc_title.setText(tr("set_nfc_title"))
        self.lbl_reader_select.setText(tr("set_nfc_lbl_reader"))
        self.btn_check_nfc.setText(tr("set_nfc_btn_check"))

        self.lbl_util_title.setText(tr("set_tools_title"))
        self.btn_seed.setText(tr("set_btn_seed"))
        self.btn_db_loc.setText(tr("set_btn_db"))

        self.refresh_nfc_readers()

    def refresh_nfc_readers(self):
        saved_reader = self.db.get_setting("nfc_reader", "")
        info = check_reader_connection(saved_reader)

        self.combo_reader.clear()
        self.combo_reader.addItem(tr("set_nfc_auto"), "")
        for r in info.get("readers", []):
            self.combo_reader.addItem(r, r)

        idx = self.combo_reader.findData(saved_reader)
        if idx >= 0:
            self.combo_reader.setCurrentIndex(idx)

        if info.get("available"):
            self.lbl_nfc_status.setText(
                tr("set_nfc_status_ok", reader=info["selected_reader"], count=len(info["readers"]))
            )
            self.lbl_nfc_status.setStyleSheet("color: #4ade80; font-weight: 600; font-size: 12.5px;")
        else:
            self.lbl_nfc_status.setText(
                tr("set_nfc_status_none", error=info.get("error") or "—")
            )
            self.lbl_nfc_status.setStyleSheet("color: #ef4444; font-weight: 600; font-size: 12.5px;")

    def browse_manual_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr("rep_select_folder"), self.txt_rep_folder.text())
        if folder:
            self.txt_rep_folder.setText(folder)

    def browse_auto_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr("rep_select_folder"), self.txt_auto_folder.text())
        if folder:
            self.txt_auto_folder.setText(folder)

    def save_settings(self):
        new_lang = self.combo_lang.currentData()
        new_reader = self.combo_reader.currentData() or ""

        self.db.set_setting("company_name", self.txt_company.text().strip())
        self.db.set_setting("reports_folder", self.txt_rep_folder.text().strip())
        self.db.set_setting("auto_reports_folder", self.txt_auto_folder.text().strip())
        self.db.set_setting("language", new_lang)
        self.db.set_setting("auto_weekly_reports", "1" if self.chk_auto_weekly.isChecked() else "0")
        self.db.set_setting("nfc_reader", new_reader)

        set_language(new_lang)
        self.language_changed.emit(new_lang)
        self.reader_changed.emit(new_reader)

        QMessageBox.information(self, tr("set_saved_title"), tr("set_saved_msg"))

    def seed_demo(self):
        reply = QMessageBox.question(
            self, tr("set_seed_title"),
            tr("set_seed_msg"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.seed_demo_data()
            QMessageBox.information(self, tr("set_seed_title"), tr("set_seed_done"))

    def open_db_folder(self):
        db_dir = os.path.dirname(self.db.db_path)
        os.makedirs(db_dir, exist_ok=True)
        os.startfile(db_dir)
