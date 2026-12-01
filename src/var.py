from .debug import qDebug

DEFAULT_START = "#000000"
DEFAULT_END = "#ffffff"

# Each category is {"name": str, "sub": [str, ...]}, in display order
categories = []
startColor = DEFAULT_START
endColor = DEFAULT_END


def resetSeparators():
    global startColor, endColor
    categories.clear()
    startColor = DEFAULT_START
    endColor = DEFAULT_END
    qDebug("[SepGen] Separator list cleared")


def cleanName(name):
    name = name.strip()
    if not name:
        raise ValueError("Name can't be empty.")
    return name


def findCategory(name):
    for index, category in enumerate(categories):
        if category["name"] == name:
            return index
    return None


# Positions are (category index, subcategory index), with None for a category itself
def addCategory(name):
    name = cleanName(name)
    if findCategory(name) is not None:
        raise ValueError(f'Category "{name}" already exists.')
    categories.append({"name": name, "sub": []})
    qDebug(f"[SepGen] Category added: {name}")
    return (len(categories) - 1, None)


def addSubcategory(cat_index, name):
    name = cleanName(name)
    category = categories[cat_index]
    if name in category["sub"]:
        raise ValueError(f'"{name}" already exists under "{category["name"]}".')
    category["sub"].append(name)
    qDebug(f"[SepGen] Subcategory added: {name} in {category['name']}")
    return (cat_index, len(category["sub"]) - 1)


def removeSeparator(position):
    cat_index, sub_index = position
    if sub_index is None:
        removed = categories.pop(cat_index)
        qDebug(f"[SepGen] Category removed: {removed['name']}")
    else:
        removed = categories[cat_index]["sub"].pop(sub_index)
        qDebug(f"[SepGen] Subcategory removed: {removed}")


def moveSeparator(position, offset):
    """Move within the same level. Returns the new position (unchanged at an edge)."""
    cat_index, sub_index = position
    if sub_index is None:
        items, index = categories, cat_index
    else:
        items, index = categories[cat_index]["sub"], sub_index

    target = index + offset
    if target < 0 or target >= len(items):
        return position
    items.insert(target, items.pop(index))

    if sub_index is None:
        return (target, None)
    return (cat_index, target)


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
