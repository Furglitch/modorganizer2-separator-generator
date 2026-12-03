from pathlib import Path

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QDesktopServices, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QMenu,
    QMenuBar,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from . import __meta__, generate, var
from .settings import separatorSettings
from .debug import qDebug

POSITION_ROLE = Qt.ItemDataRole.UserRole


def swatch(color):
    pixmap = QPixmap(16, 16)
    pixmap.fill(QColor(color))
    return QIcon(pixmap)


def plural(count, singular, multiple=None):
    return f"{count} {singular if count == 1 else multiple or singular + 's'}"


class separatorEditor(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Separator Generator")
        self.setMinimumWidth(600)
        self.setMinimumHeight(450)

        layout = QVBoxLayout()

        # Menu bar
        menu_bar = QMenuBar()
        file_menu = QMenu("&File", menu_bar)
        file_menu.addAction("&New", self.newList)
        file_menu.addAction("&Open...", self.openList)
        file_menu.addAction("&Save...", self.saveList)
        file_menu.addSeparator()
        file_menu.addAction("&Import from Mod List", self.importList)
        file_menu.addSeparator()
        file_menu.addAction("Se&ttings...", self.openSettings)
        file_menu.addSeparator()
        file_menu.addAction("&Close", self.close)
        menu_bar.addMenu(file_menu)
        view_menu = QMenu("&View", menu_bar)
        view_menu.addAction("&Expand All", lambda: self.tree.expandAll())
        view_menu.addAction("&Collapse All", lambda: self.tree.collapseAll())
        menu_bar.addMenu(view_menu)
        examples_menu = QMenu("&Examples", menu_bar)
        for example_name, example_path in var.listExamples():
            examples_menu.addAction(
                example_name, lambda path=example_path: self.openList(path)
            )
        examples_menu.setEnabled(not examples_menu.isEmpty())
        menu_bar.addMenu(examples_menu)
        about_menu = QMenu("&About", menu_bar)
        about_menu.addAction("&Documentation", lambda: self.openLink(__meta__.DOCS_URL))
        about_menu.addAction("&Nexus Mods", lambda: self.openLink(__meta__.NEXUS_URL))
        about_menu.addAction("&GitHub", lambda: self.openLink(__meta__.GITHUB_URL))
        about_menu.addSeparator()
        about_menu.addAction("&About Separator Generator...", self.showAbout)
        menu_bar.addMenu(about_menu)
        layout.setMenuBar(menu_bar)

        self.last_dir = ""

        # Separator tree
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.currentItemChanged.connect(self.on_selection_changed)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.showContextMenu)
        layout.addWidget(self.tree)

        optionsBox = QHBoxLayout()

        # New separator
        new_group = QGroupBox("New Separator")
        new_form = QFormLayout()

        self.category_radio = QRadioButton("Category")
        self.category_radio.setChecked(True)
        new_form.addRow(self.category_radio)

        self.subcategory_radio = QRadioButton("Subcategory of")
        self.subcategory_radio.toggled.connect(self.on_type_changed)
        self.parent_dropdown = QComboBox()
        new_form.addRow(self.subcategory_radio, self.parent_dropdown)

        type_group = QButtonGroup(new_group)
        type_group.addButton(self.category_radio)
        type_group.addButton(self.subcategory_radio)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Separator name")
        self.name_input.returnPressed.connect(self.addSeparator)
        new_form.addRow("Name:", self.name_input)

        new_group.setLayout(new_form)
        optionsBox.addWidget(new_group)

        # Category gradient
        gradient_group = QGroupBox("Category Gradient")
        gradient_form = QFormLayout()

        self.start_btn = QPushButton()
        self.start_btn.clicked.connect(lambda: self.pickColor("start"))
        gradient_form.addRow("Start:", self.start_btn)

        self.end_btn = QPushButton()
        self.end_btn.clicked.connect(lambda: self.pickColor("end"))
        gradient_form.addRow("End:", self.end_btn)

        gradient_group.setLayout(gradient_form)
        optionsBox.addWidget(gradient_group)

        layout.addLayout(optionsBox)

        # Buttons
        buttonBox = QHBoxLayout()

        self.up_btn = QPushButton("Move Up")
        self.up_btn.clicked.connect(lambda: self.moveSeparator(-1))
        buttonBox.addWidget(self.up_btn)

        self.down_btn = QPushButton("Move Down")
        self.down_btn.clicked.connect(lambda: self.moveSeparator(1))
        buttonBox.addWidget(self.down_btn)

        self.remove_btn = QPushButton("Remove")
        self.remove_btn.clicked.connect(self.removeSeparator)
        buttonBox.addWidget(self.remove_btn)

        buttonBox.addStretch()

        self.add_btn = QPushButton("Add")
        self.add_btn.clicked.connect(self.addSeparator)
        buttonBox.addWidget(self.add_btn)

        self.generate_btn = QPushButton("Generate Separators")
        self.generate_btn.clicked.connect(self.generate)
        buttonBox.addWidget(self.generate_btn)

        # Stop Enter in the name field from also clicking a button
        for btn in (
            self.start_btn,
            self.end_btn,
            self.up_btn,
            self.down_btn,
            self.remove_btn,
            self.add_btn,
            self.generate_btn,
        ):
            btn.setAutoDefault(False)

        layout.addLayout(buttonBox)

        self.setLayout(layout)
        self.refreshTree()

    def refreshTree(self, select=None):
        """Rebuild the tree and controls from var, keeping expanded categories open"""
        expanded = set()
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            if item.isExpanded():
                expanded.add(item.text(0))
        if select is not None:
            expanded.add(var.categories[select[0]]["name"])

        # Tree
        self.tree.clear()
        selected_item = None
        for cat_index, (category, color) in enumerate(
            zip(var.categories, var.getGradient())
        ):
            cat_item = QTreeWidgetItem([category["name"]])
            cat_item.setData(0, POSITION_ROLE, (cat_index, None))
            cat_item.setIcon(0, swatch(color))
            for sub_index, sub in enumerate(category["sub"]):
                sub_item = QTreeWidgetItem(cat_item, [sub])
                sub_item.setData(0, POSITION_ROLE, (cat_index, sub_index))
                if select == (cat_index, sub_index):
                    selected_item = sub_item
            self.tree.addTopLevelItem(cat_item)
            cat_item.setExpanded(category["name"] in expanded)
            if select == (cat_index, None):
                selected_item = cat_item
        self.tree.setCurrentItem(selected_item)

        # Parent dropdown, keeping the current choice if it still exists
        chosen = self.parent_dropdown.currentText()
        self.parent_dropdown.clear()
        for cat_index, category in enumerate(var.categories):
            self.parent_dropdown.addItem(category["name"], cat_index)
        self.parent_dropdown.setCurrentText(chosen)

        # Disable subcategories if there are no categories
        if not var.categories:
            self.category_radio.setChecked(True)
        self.subcategory_radio.setEnabled(len(var.categories) > 0)
        self.on_type_changed()

        # Gradient buttons
        self.start_btn.setIcon(swatch(var.startColor))
        self.start_btn.setText(var.startColor)
        self.end_btn.setIcon(swatch(var.endColor))
        self.end_btn.setText(var.endColor)

        self.generate_btn.setEnabled(len(var.categories) > 0)
        self.on_selection_changed()

    def on_selection_changed(self, *args):
        position = self.getSelected()
        has_selection = position is not None
        self.up_btn.setEnabled(has_selection)
        self.down_btn.setEnabled(has_selection)
        self.remove_btn.setEnabled(has_selection)

        # Point the parent dropdown at the selected separator's category
        if has_selection:
            self.parent_dropdown.setCurrentIndex(position[0])

    def on_type_changed(self, *args):
        self.parent_dropdown.setEnabled(self.subcategory_radio.isChecked())

    def getSelected(self):
        item = self.tree.currentItem()
        if item is None:
            return None
        return item.data(0, POSITION_ROLE)

    def addSeparator(self):
        try:
            if self.category_radio.isChecked():
                position = var.addCategory(self.name_input.text())
            else:
                position = var.addSubcategory(
                    self.parent_dropdown.currentData(), self.name_input.text()
                )
        except ValueError as e:
            QMessageBox.warning(self, "Warning", str(e))
            return
        self.name_input.clear()
        self.refreshTree(position)

    def removeSeparator(self):
        position = self.getSelected()
        if position is None:
            return

        cat_index, sub_index = position
        category = var.categories[cat_index]
        if sub_index is None and category["sub"]:
            answer = QMessageBox.question(
                self,
                "Confirm",
                f'Remove "{category["name"]}" and its {len(category["sub"])} subcategories?',
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        var.removeSeparator(position)
        self.refreshTree()

    def moveSeparator(self, offset):
        position = self.getSelected()
        if position is None:
            return
        self.refreshTree(var.moveSeparator(position, offset))

    def showContextMenu(self, pos):
        item = self.tree.itemAt(pos)
        if item is None:
            return
        self.tree.setCurrentItem(item)
        cat_index, sub_index = item.data(0, POSITION_ROLE)

        menu = QMenu(self)
        if sub_index is None:
            action = menu.addAction("Convert to &Subcategory", self.convertSeparator)
            action.setEnabled(cat_index > 0)
        else:
            menu.addAction("Convert to &Category", self.convertSeparator)
        menu.exec(self.tree.viewport().mapToGlobal(pos))

    def convertSeparator(self):
        position = self.getSelected()
        if position is None:
            return
        try:
            if position[1] is None:
                position = var.convertToSubcategory(position[0])
            else:
                position = var.convertToCategory(position)
        except ValueError as e:
            QMessageBox.warning(self, "Warning", str(e))
            return
        self.refreshTree(position)

    def pickColor(self, which):
        current = var.startColor if which == "start" else var.endColor
        color = QColorDialog.getColor(QColor(current), self)
        if not color.isValid():
            return

        var.setColor(which, color.name())
        self.refreshTree(self.getSelected())

    def confirmDiscard(self):
        """Ask before throwing away unsaved changes. Returns True if it's okay to continue."""
        if var.saved or not var.categories:
            return True
        answer = QMessageBox.question(
            self,
            "Unsaved Changes",
            "You've changed your separator list but haven't saved it.\n\nDiscard your changes?",
        )
        return answer == QMessageBox.StandardButton.Yes

    def openLink(self, url):
        qDebug(f"[SepGen] Opening {url}")
        QDesktopServices.openUrl(QUrl(url))

    def showAbout(self):
        QMessageBox.about(
            self,
            "About Separator Generator",
            f"""
            <h3 style="margin:0">Separator Generator {__meta__.VERSION}</h3>
            <p>Builds categorized, color-graded separators for your Mod Organizer 2 mod list.</p>
            <p>by <i>Furglitch</i></p>
            <p>
                <a href="{__meta__.DOCS_URL}">Documentation</a> &middot;
                <a href="{__meta__.NEXUS_URL}">Nexus Mods</a> &middot;
                <a href="{__meta__.GITHUB_URL}">GitHub</a>
            </p>
            <p>Licensed under the <a href="{__meta__.LICENSE_URL}">GNU General Public License v3.0</a>.</p>
            """,
        )

    def openSettings(self):
        separatorSettings(self).exec()

    def newList(self):
        if not self.confirmDiscard():
            return
        var.resetSeparators()
        self.refreshTree()

    def openList(self, path=None):
        if not self.confirmDiscard():
            return
        if path is None:
            path, _ = QFileDialog.getOpenFileName(
                self, "Open Separator List", self.getStartDir(), "JSON (*.json)"
            )
            if not path:
                return
            self.last_dir = str(Path(path).parent)

        try:
            var.loadSeparators(path)
        except (OSError, ValueError) as e:
            QMessageBox.critical(
                self, "Error", f"Couldn't open {Path(path).name}:\n\n{e}"
            )
            qDebug(f"[SepGen] Failed to open {path}: {e}")
            return
        self.tree.clear()  # Loaded lists start collapsed
        self.refreshTree()

    def importList(self):
        plugin_instance = getattr(__meta__, "_plugin", None)
        if not plugin_instance or not hasattr(plugin_instance, "_organizer"):
            QMessageBox.critical(self, "Error", "Failed to access Mod Organizer")
            qDebug("[SepGen] Failed to get plugin instance")
            return
        if not self.confirmDiscard():
            return

        organizer = plugin_instance._organizer
        separators = generate.readSeparators(organizer)
        profile = organizer.profile().name()
        if not separators:
            QMessageBox.information(
                self, "Import", f'Profile "{profile}" has no separators to import.'
            )
            return

        skipped, headers_used = var.importSeparators(separators)
        self.tree.clear()  # Imported lists start collapsed
        self.refreshTree()

        count = sum(1 + len(category["sub"]) for category in var.categories)
        message = f'Imported {count} separators from profile "{profile}".'
        if skipped:
            message += (
                f"\n\nSkipped {len(skipped)} that couldn't be read:\n"
                + "\n".join(skipped)
            )
        # Generating with a different header would add a second set of categories
        other_headers = sorted(h for h in headers_used if h and h != var.header)
        if other_headers:
            message += (
                f"\n\nSome categories use the {' / '.join(other_headers)} header, but your "
                f"settings use {var.header}. Generating would add those categories again."
            ).replace("the None header", "no header")
        if skipped or other_headers:
            QMessageBox.warning(self, "Import", message)
        else:
            QMessageBox.information(self, "Import", message)

    def saveList(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Separator List", self.getStartDir(), "JSON (*.json)"
        )
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        self.last_dir = str(Path(path).parent)

        try:
            var.saveSeparators(path)
        except OSError as e:
            QMessageBox.critical(
                self, "Error", f"Couldn't save {Path(path).name}:\n\n{e}"
            )
            qDebug(f"[SepGen] Failed to save {path}: {e}")

    def getStartDir(self):
        """Last folder used, falling back to the MO2 instance folder"""
        if self.last_dir:
            return self.last_dir
        plugin_instance = getattr(__meta__, "_plugin", None)
        if plugin_instance and plugin_instance._organizer:
            return plugin_instance._organizer.basePath()
        return ""

    def generate(self):
        plugin_instance = getattr(__meta__, "_plugin", None)
        if not plugin_instance or not hasattr(plugin_instance, "_organizer"):
            QMessageBox.critical(self, "Error", "Failed to access Mod Organizer")
            qDebug("[SepGen] Failed to get plugin instance")
            return

        organizer = plugin_instance._organizer
        plan = generate.planSeparators(organizer)
        renames, create, skipped = plan["rename"], plan["create"], plan["skipped"]
        if not renames and not create:
            message = "All separators already exist, nothing to do."
            if skipped:
                message += self.describeSkipped(skipped)
            QMessageBox.information(self, "Generate Separators", message)
            return

        def shortName(name):
            return name.removesuffix("_separator")

        message = f'Profile "{organizer.profile().name()}":\n'
        if create:
            message += f"\nCreate {plural(len(create), 'new separator')}."
        if renames:
            message += f"\nRenumber {plural(len(renames), 'existing subcategory', 'existing subcategories')}."
        if skipped:
            message += self.describeSkipped(skipped)
        message += "\n\nContinue?"

        details = []
        for name, color, anchor in create:
            place = f"above {shortName(anchor)}" if anchor else "at the bottom"
            details.append(f"Create {shortName(name)} {place}")
        for old, new in renames:
            details.append(f"Rename {shortName(old)} to {shortName(new)}")

        box = QMessageBox(
            QMessageBox.Icon.Question, "Generate Separators", message, parent=self
        )
        box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        box.setDetailedText("\n".join(details))
        if box.exec() != QMessageBox.StandardButton.Yes:
            return

        # Renames first, so new separators can take the names they free up
        renamed, failed = generate.renameSeparators(organizer, renames)
        created, create_failed = generate.createSeparators(organizer, create)
        failed += create_failed
        qDebug(
            f"[SepGen] Created {len(created)}, renamed {len(renamed)}, failed {len(failed)}"
        )
        if not created:
            self.showResult(created, renamed, failed)
            return

        # MO2 only sees the new folders after a refresh, which finishes asynchronously
        organizer.onNextRefresh(
            lambda: self.on_refreshed(organizer, created, renamed, failed), False
        )
        organizer.refresh()

    def describeSkipped(self, skipped):
        return (
            f"\n\n{len(skipped)} can't be used because another mod already has the name:\n"
            + "\n".join(name.removesuffix("_separator") for name in skipped)
        )

    def on_refreshed(self, organizer, created, renamed, failed):
        missing = generate.orderSeparators(organizer, created)
        created = [name for name, anchor in created if name not in missing]
        self.showResult(created, renamed, failed + missing)

    def showResult(self, created, renamed, failed):
        message = f"Created {plural(len(created), 'separator')}."
        if renamed:
            message += (
                f"\nRenumbered {plural(len(renamed), 'subcategory', 'subcategories')}."
            )
        if failed:
            message += f"\n\nFailed for {len(failed)}:\n" + "\n".join(
                name.removesuffix("_separator") for name in failed
            )
            QMessageBox.warning(self, "Generate Separators", message)
        else:
            QMessageBox.information(self, "Generate Separators", message)
