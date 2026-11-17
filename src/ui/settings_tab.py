"""
Settings Tab (Configuración / Einstellungen) for ZeitTrack / Nudge.
Handles system configuration, company details, paths, and demo data tools.
"""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QComboBox, QFileDialog, QMessageBox, QCheckBox
)
from PyQt6.QtCore import Qt

from src.database import Database

class SettingsTab(QWidget):
    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(20)

        # Header
        lbl_title = QLabel("⚙️ Configuración del Sistema (Einstellungen)")
        lbl_title.setObjectName("pageTitle")
        lbl_sub = QLabel("Ajustes generales, nombre de empresa para reportes y almacenamiento de archivos.")
        lbl_sub.setObjectName("pageSubtitle")
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_sub)

        # Settings Card
        card = QFrame()
        card.setProperty("class", "card")
        card.setMaximumWidth(680)
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(24, 20, 24, 20)
        c_layout.setSpacing(16)

        # Company Name
        v_comp = QVBoxLayout()
        lbl_c = QLabel("Nombre de la Empresa (para encabezado de Reportes PDF):")
        lbl_c.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        self.txt_company = QLineEdit(self.db.get_setting("company_name", "ZeitTrack Systems"))
        v_comp.addWidget(lbl_c)
        v_comp.addWidget(self.txt_company)
        c_layout.addLayout(v_comp)

        # Manual Reports Folder
        v_folder_man = QVBoxLayout()
        lbl_fm = QLabel("Carpeta para Reportes Manuales PDF:")
        lbl_fm.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        h_fm = QHBoxLayout()
        self.txt_rep_folder = QLineEdit(self.db.get_setting("reports_folder"))
        btn_browse_man = QPushButton("📁 Examinar...")
        btn_browse_man.clicked.connect(self.browse_manual_folder)
        h_fm.addWidget(self.txt_rep_folder)
        h_fm.addWidget(btn_browse_man)
        v_folder_man.addWidget(lbl_fm)
        v_folder_man.addLayout(h_fm)
        c_layout.addLayout(v_folder_man)

        # Automatic Weekly Reports Folder
        v_folder_auto = QVBoxLayout()
        lbl_fa = QLabel("Carpeta para Reportes Semanales Automáticos (PDF por persona y semana):")
        lbl_fa.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        h_fa = QHBoxLayout()
        self.txt_auto_folder = QLineEdit(self.db.get_setting("auto_reports_folder"))
        btn_browse_auto = QPushButton("📁 Examinar...")
        btn_browse_auto.clicked.connect(self.browse_auto_folder)
        h_fa.addWidget(self.txt_auto_folder)
        h_fa.addWidget(btn_browse_auto)
        v_folder_auto.addWidget(lbl_fa)
        v_folder_auto.addLayout(h_fa)
        c_layout.addLayout(v_folder_auto)

        # Language
        v_lang = QVBoxLayout()
        lbl_l = QLabel("Idioma de la Aplicación:")
        lbl_l.setStyleSheet("font-weight: 600; color: #8b95ab; font-size: 12px;")
        self.combo_lang = QComboBox()
        self.combo_lang.addItem("Español", "es")
        self.combo_lang.addItem("Deutsch", "de")
        self.combo_lang.addItem("English", "en")
        current_lang = self.db.get_setting("language", "es")
        idx = self.combo_lang.findData(current_lang)
        if idx >= 0:
            self.combo_lang.setCurrentIndex(idx)
        v_lang.addWidget(lbl_l)
        v_lang.addWidget(self.combo_lang)
        c_layout.addLayout(v_lang)

        # Auto Weekly Reports Generation Toggle
        self.chk_auto_weekly = QCheckBox("Habilitar módulo de generación automática de reportes semanales")
        self.chk_auto_weekly.setChecked(self.db.get_setting("auto_weekly_reports", "1") == "1")
        c_layout.addWidget(self.chk_auto_weekly)

        # Save Button
        btn_save = QPushButton("💾 Guardar Ajustes")
        btn_save.setProperty("class", "primary")
        btn_save.setFixedHeight(36)
        btn_save.clicked.connect(self.save_settings)
        c_layout.addWidget(btn_save)

        layout.addWidget(card)

        # Utilities card
        util_card = QFrame()
        util_card.setProperty("class", "card")
        util_card.setMaximumWidth(680)
        u_layout = QVBoxLayout(util_card)
        u_layout.setContentsMargins(20, 16, 20, 16)
        u_layout.setSpacing(12)

        lbl_util_title = QLabel("🛠️ Herramientas y Datos de Prueba")
        lbl_util_title.setStyleSheet("font-weight: bold; color: #e8ecf4; font-size: 13.5px;")
        u_layout.addWidget(lbl_util_title)

        h_util = QHBoxLayout()
        btn_seed = QPushButton("🌱 Cargar Datos de Prueba (Demo)")
        btn_seed.clicked.connect(self.seed_demo)
        h_util.addWidget(btn_seed)

        btn_db_loc = QPushButton("📁 Abrir Carpeta de Base de Datos")
        btn_db_loc.clicked.connect(self.open_db_folder)
        h_util.addWidget(btn_db_loc)
        h_util.addStretch()

        u_layout.addLayout(h_util)
        layout.addWidget(util_card)

        layout.addStretch()

    def browse_manual_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta para reportes manuales", self.txt_rep_folder.text())
        if folder:
            self.txt_rep_folder.setText(folder)

    def browse_auto_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta para reportes automáticos", self.txt_auto_folder.text())
        if folder:
            self.txt_auto_folder.setText(folder)

    def save_settings(self):
        self.db.set_setting("company_name", self.txt_company.text().strip())
        self.db.set_setting("reports_folder", self.txt_rep_folder.text().strip())
        self.db.set_setting("auto_reports_folder", self.txt_auto_folder.text().strip())
        self.db.set_setting("language", self.combo_lang.currentData())
        self.db.set_setting("auto_weekly_reports", "1" if self.chk_auto_weekly.isChecked() else "0")

        QMessageBox.information(self, "Ajustes Guardados", "Los ajustes del sistema se han guardado correctamente.")

    def seed_demo(self):
        reply = QMessageBox.question(
            self, "Cargar Datos Demo",
            "¿Desea cargar los trabajadores y fichajes de ejemplo?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.seed_demo_data()
            QMessageBox.information(self, "Datos Cargados", "Datos de prueba cargados con éxito.")

    def open_db_folder(self):
        db_dir = os.path.dirname(self.db.db_path)
        os.makedirs(db_dir, exist_ok=True)
        os.startfile(db_dir)
