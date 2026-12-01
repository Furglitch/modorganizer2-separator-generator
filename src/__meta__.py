import mobase  # type: ignore
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QMessageBox

PLUGIN_VERSION = mobase.VersionInfo(2, 0, 0, mobase.ReleaseType.PRE_ALPHA)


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
        QMessageBox.information(
            getattr(self, "_parent", None),
            self.displayName(),
            f"Loaded. Mods path: {self._organizer.modsPath()}",
        )

    def settings(self):
        return [mobase.PluginSetting("enabled", "Enable", True)]
