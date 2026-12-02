import mobase  # type: ignore
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMainWindow

from . import var
from .editor import separatorEditor

VERSION = "2.0.0-rc1"
PLUGIN_VERSION = mobase.VersionInfo(VERSION)

DOCS_URL = "https://docs.furglitch.com/modorganizer2-separator-generator"
NEXUS_URL = "https://www.nexusmods.com/site/mods/1131"
GITHUB_URL = "https://github.com/Furglitch/modorganizer2-separator-generator"
LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"


class SeparatorGeneratorTool(mobase.IPluginTool):
    _organizer: mobase.IOrganizer

    def __init__(self):
        super().__init__()
        self._organizer = None

    def init(self, organizer: mobase.IOrganizer):
        self._organizer = organizer
        try:
            import sys

            sys.modules[__name__]._plugin = self
        except Exception:
            pass
        self._organizer.onUserInterfaceInitialized(
            self.onUserInterfaceInitializedCallback
        )
        return True

    def name(self) -> str:
        return "Separator Generator"

    def displayName(self):
        return "Separator Generator"

    def author(self) -> str:
        return "Furglitch"

    def description(self) -> str:
        return "Generates categorized, color-graded separators in the current instance"

    def version(self) -> mobase.VersionInfo:
        return PLUGIN_VERSION

    def isActive(self) -> bool:
        return self._organizer.pluginSetting(self.name(), "enabled")

    def icon(self):
        return QIcon()

    def tooltip(self):
        return "Add category separators to the current profile"

    def setParentWidget(self, widget):
        self._parent = widget

    def display(self) -> None:
        if not hasattr(self, "_editor") or self._editor is None:
            self._editor = separatorEditor(getattr(self, "_parent", None))
        # Pick up changes made in MO2's own settings page
        var.loadSettings(self._organizer, self.name())
        self._editor.exec()

    def settings(self):
        return [
            mobase.PluginSetting("enabled", "Enable", True),
            mobase.PluginSetting(
                "header",
                f"Category header style ({', '.join(var.HEADERS)})",
                var.DEFAULT_HEADER,
            ),
            mobase.PluginSetting(
                "category_casing",
                f"Category name casing ({', '.join(var.CASINGS)})",
                var.DEFAULT_CASING,
            ),
            mobase.PluginSetting(
                "subcategory_casing",
                f"Subcategory name casing ({', '.join(var.CASINGS)})",
                var.DEFAULT_CASING,
            ),
        ]

    def onUserInterfaceInitializedCallback(self, main_window: "QMainWindow"):
        self._editor = separatorEditor(main_window)
