from pathlib import Path

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QColor

from . import var
from .debug import qDebug


def createSeparators(organizer):
    """Create separator folders in the mods folder, skipping any that already exist"""
    mods_path = Path(organizer.modsPath())
    existing = {name.casefold() for name in organizer.modList().allMods()}

    created = []
    skipped = []
    failed = []
    for name, color in var.getSeparators():
        mod_path = mods_path / name
        if name.casefold() in existing or mod_path.exists():
            qDebug(f"[SepGen] Already exists, skipping: {name}")
            skipped.append(name)
            continue

        try:
            mod_path.mkdir()
            if color:
                # Same format MO2 uses when you pick a separator color yourself
                meta = QSettings(str(mod_path / "meta.ini"), QSettings.Format.IniFormat)
                meta.setValue("color", QColor(color))
                meta.sync()
                if meta.status() != QSettings.Status.NoError:
                    raise OSError(f"Couldn't write {mod_path / 'meta.ini'}")
            created.append(name)
            qDebug(f"[SepGen] Created: {name}")
        except OSError as e:
            qDebug(f"[SepGen] Failed to create {name}: {e}")
            failed.append(name)

    return created, skipped, failed


def readColor(meta_path):
    """Separator color from a meta.ini, or None if it has none"""
    if not meta_path.exists():
        return None
    value = QSettings(str(meta_path), QSettings.Format.IniFormat).value("color")
    color = value if isinstance(value, QColor) else QColor(str(value or ""))
    return color.name() if color.isValid() else None


def readSeparators(organizer):
    """Separators in the current profile, as (name without _separator, color) in list order"""
    mods_path = Path(organizer.modsPath())
    separators = []
    for name in organizer.modList().allModsByProfilePriority():
        if not name.endswith("_separator"):
            continue
        separators.append(
            (name.removesuffix("_separator"), readColor(mods_path / name / "meta.ini"))
        )
    qDebug(f"[SepGen] Found {len(separators)} separators in the mod list")
    return separators


def orderSeparators(organizer, names):
    """Move separators to the bottom of the mod list, in the given order"""
    modlist = organizer.modList()
    installed = set(modlist.allMods())
    missing = [name for name in names if name not in installed]
    for name in missing:
        qDebug(f"[SepGen] Not in mod list after refresh: {name}")

    mods = modlist.allModsByProfilePriority()
    last = modlist.priority(mods[-1])
    for name in names:
        if name in missing:
            continue
        # Each move pushes the previous separators up one, keeping them in order
        modlist.setPriority(name, last)

    return missing
