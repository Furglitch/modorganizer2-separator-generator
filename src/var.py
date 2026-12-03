import json
import re
from pathlib import Path

from .debug import qDebug

DEFAULT_START = "#000000"
DEFAULT_END = "#ffffff"
EXAMPLES_PATH = Path(__file__).parent / "examples"
FILE_VERSION = 2
DEFAULT_HEADER = "Bracket"
DEFAULT_CASING = "Unchanged"
CASINGS = ["Unchanged", "Capitalize", "UPPER", "lower"]

# Characters Windows doesn't allow in folder names
INVALID_CHARS = '<>:"/\\|?*'

# Text placed around category names
HEADERS = {
    "None": ("", ""),
    "Simple": (
        "---------- ",
        " -------------------------------------------------------------------------------------",
    ),
    "Bracket": (
        "-------- [ ",
        " ] -----------------------------------------------------------------------------------",
    ),
    "Framed": (
        "+------+ [ ",
        " ] +---------------------------------------------------------------------------------+",
    ),
    "DoubleLine": (
        "======== [ ",
        " ] ===================================================================================",
    ),
    "Waved": (
        "~~~~~~~~ [ ",
        " ] ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
    ),
}

categories = []
startColor = DEFAULT_START
endColor = DEFAULT_END
saved = True

# Settings, loaded from MO2's plugin settings by loadSettings()
header = DEFAULT_HEADER
categoryCasing = DEFAULT_CASING
subcategoryCasing = DEFAULT_CASING


def resetSeparators():
    global startColor, endColor, saved
    categories.clear()
    startColor = DEFAULT_START
    endColor = DEFAULT_END
    saved = True
    qDebug("[SepGen] Separator list cleared")


def cleanName(name):
    if not isinstance(name, str):
        raise ValueError("Name is missing or isn't text.")
    name = name.strip()
    if not name:
        raise ValueError("Name can't be empty.")
    invalid = [char for char in INVALID_CHARS if char in name]
    if invalid:
        raise ValueError(f"Name can't contain: {' '.join(invalid)}")
    if name.endswith("."):
        raise ValueError("Name can't end with a period.")
    return name


def findCategory(name):
    for index, category in enumerate(categories):
        if category["name"] == name:
            return index
    return None


# Positions are (category index, subcategory index), with None for a category itself
def addCategory(name):
    global saved
    name = cleanName(name)
    if findCategory(name) is not None:
        raise ValueError(f'Category "{name}" already exists.')
    categories.append({"name": name, "sub": []})
    saved = False
    qDebug(f"[SepGen] Category added: {name}")
    return (len(categories) - 1, None)


def addSubcategory(cat_index, name):
    global saved
    name = cleanName(name)
    category = categories[cat_index]
    if name in category["sub"]:
        raise ValueError(f'"{name}" already exists under "{category["name"]}".')
    category["sub"].append(name)
    saved = False
    qDebug(f"[SepGen] Subcategory added: {name} in {category['name']}")
    return (cat_index, len(category["sub"]) - 1)


def removeSeparator(position):
    global saved
    cat_index, sub_index = position
    if sub_index is None:
        removed = categories.pop(cat_index)
        qDebug(f"[SepGen] Category removed: {removed['name']}")
    else:
        removed = categories[cat_index]["sub"].pop(sub_index)
        qDebug(f"[SepGen] Subcategory removed: {removed}")
    saved = False


def moveSeparator(position, offset):
    """Move within the same level. Returns the new position (unchanged at an edge)."""
    global saved
    cat_index, sub_index = position
    if sub_index is None:
        items, index = categories, cat_index
    else:
        items, index = categories[cat_index]["sub"], sub_index

    target = index + offset
    if target < 0 or target >= len(items):
        return position
    items.insert(target, items.pop(index))
    saved = False

    if sub_index is None:
        return (target, None)
    return (cat_index, target)


# Converting keeps the separators in the same mod list order
def convertToSubcategory(cat_index):
    """Make a category a subcategory of the one above it, bringing its subcategories along"""
    global saved
    if cat_index == 0:
        raise ValueError("The first category has no category above it to go under.")
    category = categories[cat_index]
    parent = categories[cat_index - 1]
    moving = [category["name"], *category["sub"]]
    clashes = [
        name for name in moving if name in parent["sub"] or moving.count(name) > 1
    ]
    if clashes:
        raise ValueError(
            f'"{parent["name"]}" would have more than one: {", ".join(dict.fromkeys(clashes))}'
        )

    position = (cat_index - 1, len(parent["sub"]))
    parent["sub"].extend(moving)
    categories.pop(cat_index)
    saved = False
    qDebug(
        f"[SepGen] Category converted to subcategory: {category['name']} in {parent['name']}"
    )
    return position


def convertToCategory(position):
    """Make a subcategory a category, taking the subcategories below it along"""
    global saved
    cat_index, sub_index = position
    parent = categories[cat_index]
    name = parent["sub"][sub_index]
    if findCategory(name) is not None:
        raise ValueError(f'Category "{name}" already exists.')

    following = parent["sub"][sub_index + 1 :]
    del parent["sub"][sub_index:]
    categories.insert(cat_index + 1, {"name": name, "sub": following})
    saved = False
    qDebug(f"[SepGen] Subcategory converted to category: {name}")
    return (cat_index + 1, None)


# Gradient processing
def hexRGB(color):
    color = color.lstrip("#")
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


def rgbHex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def getGradient():
    """One color per category, from startColor to endColor"""
    steps = len(categories)
    if steps == 0:
        return []
    if steps == 1:
        return [startColor]

    start = hexRGB(startColor)
    end = hexRGB(endColor)
    gradient = []
    for i in range(steps):
        t = i / (steps - 1)
        gradient.append(
            rgbHex(tuple(round(s + (e - s) * t) for s, e in zip(start, end)))
        )
    return gradient


def getSeparators():
    """
    Separators in list order, as (mod folder name, color, category name, subcategory text).
    Subcategories have no color, categories have no subcategory text.
    The category name and subcategory text are used to match existing separators.
    """
    separators = []
    sub_number = 0
    for category, color in zip(categories, getGradient()):
        separators.append(
            (
                f"{formatCategory(category['name'])}_separator",
                color,
                category["name"],
                None,
            )
        )
        for sub in category["sub"]:
            sub_number += 1
            separators.append(
                (
                    f"{formatSubcategory(sub, sub_number)}_separator",
                    None,
                    category["name"],
                    applyCasing(sub, subcategoryCasing),
                )
            )
    return separators


def formatCategory(name, header_name=None, casing=None):
    """Category separator name, using the current settings unless overridden"""
    start, end = HEADERS[header_name or header]
    return f"{start}{applyCasing(name, casing or categoryCasing)}{end}"


def formatSubcategory(name, number, casing=None):
    """Subcategory separator name, using the current settings unless overridden"""
    return f"{number}. {applyCasing(name, casing or subcategoryCasing)}"


def applyCasing(text, casing):
    if casing == "Capitalize":
        # Only the first letter of each word, so acronyms like "DLC" survive
        return " ".join(word[:1].upper() + word[1:] for word in text.split(" "))
    if casing == "UPPER":
        return text.upper()
    if casing == "lower":
        return text.lower()
    return text


# Settings
def loadSettings(organizer, plugin_name):
    """Read settings from MO2, falling back to defaults for anything invalid"""
    global header, categoryCasing, subcategoryCasing
    value = organizer.pluginSetting(plugin_name, "header")
    header = value if value in HEADERS else DEFAULT_HEADER
    value = organizer.pluginSetting(plugin_name, "category_casing")
    categoryCasing = value if value in CASINGS else DEFAULT_CASING
    value = organizer.pluginSetting(plugin_name, "subcategory_casing")
    subcategoryCasing = value if value in CASINGS else DEFAULT_CASING
    qDebug(
        f"[SepGen] Settings loaded: header {header}, category casing {categoryCasing}, subcategory casing {subcategoryCasing}"
    )


def saveSettings(organizer, plugin_name, header_name, cat_casing, sub_casing):
    organizer.setPluginSetting(plugin_name, "header", header_name)
    organizer.setPluginSetting(plugin_name, "category_casing", cat_casing)
    organizer.setPluginSetting(plugin_name, "subcategory_casing", sub_casing)
    loadSettings(organizer, plugin_name)


def setColor(which, color):
    global startColor, endColor, saved
    if which == "start":
        startColor = color
    else:
        endColor = color
    saved = False
    qDebug(f"[SepGen] Gradient {which} color set: {color}")


def saveSeparators(path):
    global saved
    data = {
        "version": FILE_VERSION,
        "gradient": {"startColor": startColor, "endColor": endColor},
        "categories": [
            {"name": category["name"], "sub": list(category["sub"])}
            for category in categories
        ],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    saved = True
    qDebug(f"[SepGen] Saved to {path}")


def readCategories(data):
    """(name, [sub, ...]) pairs from either file version, unvalidated"""
    version = data.get("version", 1)  # Original MO2SG files have no version

    if version == 1:  # Original MO2SG files
        if not isinstance(data.get("categories"), dict):
            raise ValueError("Not a separator list (no categories found).")
        # {"Category": {"id": ..., "sub": {"Subcategory": {"id": ...}}}}
        return [
            (name, list(details.get("sub", {})) if isinstance(details, dict) else [])
            for name, details in data["categories"].items()
        ]

    if version == 2:
        if not isinstance(data.get("categories"), list):
            raise ValueError("Not a separator list (no categories found).")
        # [{"name": "Category", "sub": ["Subcategory"]}]
        pairs = []
        for category in data["categories"]:
            if not isinstance(category, dict) or not isinstance(
                category.get("sub", []), list
            ):
                raise ValueError(f"Invalid category entry: {category}")
            pairs.append((category.get("name"), category.get("sub", [])))
        return pairs

    raise ValueError(
        f"This file is version {version}, which needs a newer version of the plugin."
    )


def loadSeparators(path):
    """Replace the current list with a saved one. Nothing changes if the file is invalid."""
    global startColor, endColor, saved
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Not a separator list (no categories found).")

    loaded = []
    for cat_name, subs in readCategories(data):
        for name in [cat_name, *subs]:
            try:
                cleanName(name)
            except ValueError as e:
                raise ValueError(f'Invalid name "{name}": {e}')
        cat_name = cleanName(cat_name)
        subs = [cleanName(sub) for sub in subs]

        if any(category["name"] == cat_name for category in loaded):
            raise ValueError(f'Category "{cat_name}" is listed more than once.')
        for sub in subs:
            if subs.count(sub) > 1:
                raise ValueError(
                    f'"{sub}" is listed more than once under "{cat_name}".'
                )
        loaded.append({"name": cat_name, "sub": subs})

    gradient = data.get("gradient", {})
    if not isinstance(gradient, dict):
        gradient = {}
    start = gradient.get("startColor", DEFAULT_START)
    end = gradient.get("endColor", DEFAULT_END)

    for color in (start, end):
        if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError(f"Invalid gradient color: {color}")

    categories[:] = loaded
    startColor = start.lower()
    endColor = end.lower()
    saved = True
    qDebug(f"[SepGen] Loaded {len(categories)} categories from {path}")


# Importing from the mod list
SUBCATEGORY_PATTERN = re.compile(r"\d+\. (.+)")
# Stripped from category names that don't match any header
DECORATION = " -=~+[]()_"


def parseCategory(name):
    """Category name and the header it uses (None if it doesn't match one)"""
    for header_name, (start, end) in HEADERS.items():
        if header_name == "None":
            continue
        if (
            len(name) > len(start) + len(end)
            and name.startswith(start)
            and name.endswith(end)
        ):
            return name[len(start) : len(name) - len(end)], header_name
    stripped = name.strip(DECORATION)
    if stripped == name:
        return name, "None"
    return stripped or name, None


def importSeparators(separators):
    """
    Replace the current list with separators from the mod list.
    separators is (name without _separator, color or None) pairs in mod list order.
    Returns (skipped names, set of headers used by the categories)
    """
    global startColor, endColor, saved
    loaded = []
    current = None  # Category that following subcategories belong to
    colors = []
    headers_used = set()
    skipped = []

    for folder_name, color in separators:
        match = SUBCATEGORY_PATTERN.fullmatch(folder_name)
        try:
            if match:
                if current is None:
                    raise ValueError("Subcategory before any category")
                sub = cleanName(match.group(1))
                if sub in current["sub"]:
                    raise ValueError(f'Already under "{current["name"]}"')
                current["sub"].append(sub)
                continue

            name, header_name = parseCategory(folder_name)
            name = cleanName(name)
        except ValueError as e:
            qDebug(f"[SepGen] Import skipped {folder_name}: {e}")
            skipped.append(folder_name)
            continue

        headers_used.add(header_name)
        if color:
            colors.append(color)
        # A category listed twice keeps its first spot, later subcategories join it
        current = next(
            (category for category in loaded if category["name"] == name), None
        )
        if current is None:
            current = {"name": name, "sub": []}
            loaded.append(current)

    categories[:] = loaded
    if colors:
        startColor = colors[0].lower()
        endColor = colors[-1].lower()
    else:
        startColor = DEFAULT_START
        endColor = DEFAULT_END
    saved = True
    qDebug(f"[SepGen] Imported {len(categories)} categories, skipped {len(skipped)}")
    return skipped, headers_used


def listExamples():
    """Example names and paths, sorted by name"""
    if not EXAMPLES_PATH.exists():
        qDebug("[SepGen] Examples folder does not exist")
        return []
    return [(path.stem, path) for path in sorted(EXAMPLES_PATH.glob("*.json"))]
