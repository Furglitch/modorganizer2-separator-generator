from pathlib import Path

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QColor

from . import var
from .debug import qDebug


def readExisting(organizer):
    categories = {}
    subcategories = {}
    category = None
    for name in organizer.modList().allModsByProfilePriority():
        if not name.endswith("_separator"):
            continue
        text = name.removesuffix("_separator")
        match = var.SUBCATEGORY_PATTERN.fullmatch(text)
        if not match:
            category = var.parseCategory(text)[0].casefold()
            categories.setdefault(category, name)
        elif category is not None:
            key = (category, match.group(1).casefold())
            subcategories.setdefault(key, []).append(name)
    return categories, subcategories


def planSeparators(organizer):
    """
    Work out what generating will do, without changing anything.
    Returns a dict with:
      rename: [(old name, new name)] for separators whose number, header or casing changed
      create: [(name, color, anchor)] where anchor is the existing separator to go above,
              or None for the bottom of the list
      skipped: names that can't be used because another mod already has them
    """
    modlist = organizer.modList()
    existing = {name.casefold() for name in modlist.allMods()}
    existing_cats, existing_subs = readExisting(organizer)

    # Match each separator in the list to one that already exists, and rename any
    # whose number, header or casing doesn't match the current settings
    entries = []  # (name, color, existing name or None)
    renames = []
    for name, color, cat_name, sub_text in var.getSeparators():
        if sub_text is None:
            old = existing_cats.get(cat_name.casefold())
            if old is None and name.casefold() in existing:
                old = name
        else:
            key = (cat_name.casefold(), sub_text.casefold())
            candidates = existing_subs.get(key, [])
            old = candidates.pop(0) if candidates else None
        if old and old != name:
            renames.append((old, name))
        entries.append((name, color, old))
    # Names still in use once the renames are done
    taken = existing - {old.casefold() for old, new in renames}

    # A rename can't take a name that something else is keeping
    while True:
        blocked = [(old, new) for old, new in renames if new.casefold() in taken]
        if not blocked:
            break
        for old, new in blocked:
            qDebug(f"[SepGen] Can't rename {old}, {new} is already in use")
            renames.remove((old, new))
            taken.add(old.casefold())
    renamed = {new for old, new in renames}
    taken |= {new.casefold() for new in renamed}

    # Name each separator will have afterwards, None if it still needs creating
    skipped = []
    final_names = []
    for name, color, old in entries:
        if old is None and name.casefold() in taken:
            skipped.append(name)  # Another mod has the name
            final_names.append(name)
        elif old is None:
            final_names.append(None)
        elif old == name or name in renamed:
            final_names.append(name)
        else:
            skipped.append(name)  # Rename was blocked, it keeps its old name
            final_names.append(old)

    # New separators go above the next separator that will already exist
    create = []
    for index, ((name, color, old), final) in enumerate(zip(entries, final_names)):
        if final is not None:
            continue
        anchor = next((n for n in final_names[index + 1 :] if n is not None), None)
        create.append((name, color, anchor))

    qDebug(
        f"[SepGen] Plan: rename {len(renames)}, create {len(create)}, skip {len(skipped)}"
    )
    return {"rename": renames, "create": create, "skipped": skipped}


def renameSeparators(organizer, renames):
    """Rename separators, in an order that never needs a name that's still in use"""
    modlist = organizer.modList()
    original = {new: old for old, new in renames}  # For reporting past temporary names
    in_use = {name.casefold() for name in modlist.allMods()}
    pending = list(renames)
    renamed = []
    failed = []

    while pending:
        ready = [(old, new) for old, new in pending if new.casefold() not in in_use]
        if not ready:
            # Separators swapping names, move one out of the way first
            ready = [pending[0]]
            old, new = pending[0]
            temp = f"{old.removesuffix('_separator')} (renaming)_separator"
            if renameMod(modlist, old, temp):
                in_use.discard(old.casefold())
                in_use.add(temp.casefold())
                pending[0] = (temp, new)
                continue

        for old, new in ready:
            pending.remove((old, new))
            if renameMod(modlist, old, new):
                in_use.discard(old.casefold())
                in_use.add(new.casefold())
                renamed.append((original[new], new))
            else:
                failed.append(new)

    return renamed, failed


def renameMod(modlist, old, new):
    mod = modlist.getMod(old)
    if mod is None:
        qDebug(f"[SepGen] Can't rename {old}, it's not in the mod list")
        return False
    modlist.renameMod(mod, new)
    if modlist.getMod(new) is None:
        qDebug(f"[SepGen] Failed to rename {old} to {new}")
        return False
    qDebug(f"[SepGen] Renamed: {old} -> {new}")
    return True


def createSeparators(organizer, create):
    """Create separator folders in the mods folder"""
    mods_path = Path(organizer.modsPath())
    created = []
    failed = []
    for name, color, anchor in create:
        mod_path = mods_path / name
        try:
            mod_path.mkdir()
            if color:
                # Same format MO2 uses when you pick a separator color yourself
                meta = QSettings(str(mod_path / "meta.ini"), QSettings.Format.IniFormat)
                meta.setValue("color", QColor(color))
                meta.sync()
                if meta.status() != QSettings.Status.NoError:
                    raise OSError(f"Couldn't write {mod_path / 'meta.ini'}")
            created.append((name, anchor))
            qDebug(f"[SepGen] Created: {name}")
        except OSError as e:
            qDebug(f"[SepGen] Failed to create {name}: {e}")
            failed.append(name)
    return created, failed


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


def orderSeparators(organizer, created):
    """
    Move new separators into place, given (name, anchor) pairs in list order.
    Each goes directly above its anchor, or to the bottom of the list without one.
    Everything below moves down one, so mods stay under their separators.
    """
    modlist = organizer.modList()
    installed = set(modlist.allMods())
    missing = [name for name, anchor in created if name not in installed]
    for name in missing:
        qDebug(f"[SepGen] Not in mod list after refresh: {name}")

    for name, anchor in created:
        if name in missing:
            continue
        current = modlist.priority(name)
        if anchor in installed:
            target = modlist.priority(anchor)
            # Moving down, everything in between moves up one, so stop one short
            if current < target:
                target -= 1
        else:
            # Each move pushes the previous separators up one, keeping them in order
            target = modlist.priority(modlist.allModsByProfilePriority()[-1])
        modlist.setPriority(name, target)

    return missing
