# MO2 Separator Generator

A Mod Organizer 2 plugin for building categorized, color-graded separators for your mod list. Plan your categories and subcategories, pick a gradient, and generate the separators straight into your current profile.

## Features
- Create categories and subcategories, and reorder them before generating.
- Color category separators with a gradient between two colors.
- Choose a category header style and text casing for categories and subcategories.
- Generate separators directly into the current profile, in the right spot in your mod list.
- Re-generate after editing your list: new separators are inserted where they belong, and existing ones are renamed to match.
- Import the separators already in your profile, including ones you made by hand.
- Save and open separator lists as JSON, including files from version 1.
- Load example lists for Skyrim SE, Fallout 4 and Cyberpunk 2077.

## Installation
1. Download the [latest release](https://github.com/Furglitch/modorganizer2-separator-generator/releases/latest)
2. Extract it into your MO2 `plugins` folder, so you have `plugins/modorganizer2-separator-plugin/`
3. Restart MO2, and enable "Separator Generator" in the Plugins settings if it isn't already enabled.
4. Find it under Tools → Separator Generator

## How to Use
1. Open the plugin from the Tools menu
2. Build your list:
   - Choose **Category**, or **Subcategory of** and pick its category, then type a name and click **Add**.
   - Select a separator to move it up or down, or remove it.
   - Right-click a separator to convert a category into a subcategory, or the other way around.
   - Or start from **File → Import from Mod List**, **File → Open...**, or one of the **Examples**.
3. Pick the start and end colors for the category gradient.
4. Click **Generate Separators**. You'll see what will be created and renamed before anything changes; **Show Details...** lists every step.

### How generating works
- Separators are added to the **current profile**. New ones go directly above the next separator in your list that already exists, so mods stay under the separators they were under. If nothing after it exists yet, it goes to the bottom of the list.
- Existing separators are matched by name, so generating the same list again does nothing. Separators that match but have a different number, header or casing are renamed to match your list and settings. Renaming a separator doesn't move the mods under it.
- Subcategories are numbered across the whole list (`1. DLC`, `2. Creation Club`, ...). The numbers keep subcategories with the same name apart, since MO2 needs every separator name to be unique.
- Nothing is ever deleted. Separators you remove from your list, or that the plugin doesn't recognise, are left alone.
- If a separator would need a name another mod already has, it's skipped, and you'll be told which ones.

> **Note:** All profiles in an instance share the same mods folder, so renaming a separator renames it in every profile.

### Importing
**File → Import from Mod List** reads the separators in the current profile into the editor:
- Separators named like `12. Name` become subcategories of the nearest category above them.
- Every other separator becomes a category. Plugin headers are removed, and so is decoration like `== Graphics ==` on separators made by hand or with other tools.
- The gradient starts at the first category's color and ends at the last.

## Settings
Settings are in MO2's settings, under **Plugins → Separator Generator**, or in the plugin itself under **File → Settings...**, which shows a preview.
- **Category header:** the text around category names (None, Simple, Bracket, Framed, DoubleLine, Waved)
- **Category casing** and **Subcategory casing:** Unchanged, Capitalize, UPPER or lower. Capitalize only changes the first letter of each word, so names like "DLC" stay as they are.

## Upgrading from Version 1
- Version 1 lists open directly with **File → Open...**. Saving writes the new format, which version 1 can't read.
- Version 1 generated files for you to copy into your instance, replacing its mod order. Version 2 works on the current profile directly, and never deletes anything.

## Logging
The plugin logs to MO2's log, with lines starting with `[SepGen]`. You can find it in MO2's `logs` folder (`mo_interface.log`). Please include it when reporting an issue.

## Development
The plugin lives in `src/`, which is packaged as the `modorganizer2-separator-plugin` folder.

```bash
uv sync                  # Python 3.12, with mobase-stubs and PyQt6 for editor support
uvx pre-commit install   # ruff, formatting and conventional commit checks
```

To try a change, link or copy `src/` into your MO2 `plugins` folder as `modorganizer2-separator-plugin` and restart MO2.

## Contributing
Contributions, critiques, and bug reports are welcome! If you have any suggestions or improvements, please create a pull request or open an issue.

## License
This project is licensed under the [GNU General Public License v3.0](LICENSE).
