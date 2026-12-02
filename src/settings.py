from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from . import __meta__, var
from .debug import qDebug


class separatorSettings(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Separator Generator - Settings")
        self.setMinimumWidth(450)

        layout = QVBoxLayout()

        # Naming options
        naming_group = QGroupBox("Separator Names")
        naming_form = QFormLayout()

        self.header_dropdown = QComboBox()
        self.header_dropdown.addItems(list(var.HEADERS))
        self.header_dropdown.setCurrentText(var.header)
        self.header_dropdown.currentTextChanged.connect(self.updatePreview)
        naming_form.addRow("Category header:", self.header_dropdown)

        self.cat_casing_dropdown = QComboBox()
        self.cat_casing_dropdown.addItems(var.CASINGS)
        self.cat_casing_dropdown.setCurrentText(var.categoryCasing)
        self.cat_casing_dropdown.currentTextChanged.connect(self.updatePreview)
        naming_form.addRow("Category casing:", self.cat_casing_dropdown)

        self.sub_casing_dropdown = QComboBox()
        self.sub_casing_dropdown.addItems(var.CASINGS)
        self.sub_casing_dropdown.setCurrentText(var.subcategoryCasing)
        self.sub_casing_dropdown.currentTextChanged.connect(self.updatePreview)
        naming_form.addRow("Subcategory casing:", self.sub_casing_dropdown)

        naming_group.setLayout(naming_form)
        layout.addWidget(naming_group)

        # Preview, read-only text boxes so the long headers can scroll
        preview_group = QGroupBox("Preview")
        preview_layout = QVBoxLayout()
        mono_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)

        self.cat_preview = QLineEdit()
        self.cat_preview.setReadOnly(True)
        self.cat_preview.setFont(mono_font)
        preview_layout.addWidget(self.cat_preview)

        self.sub_preview = QLineEdit()
        self.sub_preview.setReadOnly(True)
        self.sub_preview.setFont(mono_font)
        preview_layout.addWidget(self.sub_preview)

        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)

        # Save / Cancel
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)
        self.updatePreview()

    def updatePreview(self, *args):
        self.cat_preview.setText(
            var.formatCategory(
                "Official Content",
                self.header_dropdown.currentText(),
                self.cat_casing_dropdown.currentText(),
            )
        )
        self.cat_preview.setCursorPosition(0)
        self.sub_preview.setText(
            var.formatSubcategory(
                "Creation Club", 1, self.sub_casing_dropdown.currentText()
            )
        )

    def save(self):
        plugin_instance = getattr(__meta__, "_plugin", None)
        if not plugin_instance or not hasattr(plugin_instance, "_organizer"):
            QMessageBox.critical(self, "Error", "Failed to access Mod Organizer")
            qDebug("[SepGen] Failed to get plugin instance")
            return

        var.saveSettings(
            plugin_instance._organizer,
            plugin_instance.name(),
            self.header_dropdown.currentText(),
            self.cat_casing_dropdown.currentText(),
            self.sub_casing_dropdown.currentText(),
        )
        self.accept()
