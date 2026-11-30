# Silica Glass for Anki

An Anki add-on that brings a native macOS Liquid Glass aesthetic to Anki, inspired by [dqhieu/Silica](https://github.com/dqhieu/Silica).

![Silica Glass for Anki Hero](assets/hero.jpg)

## Screenshots

| Light & Dark Mode | Reviewer |
| :---: | :---: |
| ![Light Mode and Dark Mode](assets/light-dark.jpg) | ![Reviewer](assets/reviewer.jpg) |

## Features

- **Behind-window translucency:** Uses macOS `NSVisualEffectView` and CoreGraphics window blur for soft, frosted window backdrops.
- **Floating Liquid Glass surfaces:** Uses macOS 26+ `NSGlassEffectView` behind Anki's main workspace (`DeckBrowser`, `Overview`, `Reviewer`) as well as secondary windows (`Browse`, `Add Cards`, `Stats`, `Preferences`, `Deck Options`, `Card Layout`, and `Previewer`), with concentric rounded corners and inset spacing. Falls back to CSS `backdrop-filter` frosted glass on older macOS or non-macOS systems.
- **Native macOS typography and controls:** Uses Apple's `.AppleSystemUIFont` / `SF Pro` system font, unified titlebar spacing, centered pill navigation, floating action pills, and transparent item views.
- **Live settings dialog:** Adjust glass surface mode (`Regular`, `Clear`, `Frosted`), window material, blur level (`0%` to `100%`), accent color, corner radius, inset, and light/dark card opacity in real time via **Tools -> Liquid Glass Settings...**.

## Requirements

- Anki `2.1.50`+ (tested on Qt6 / macOS Anki)
- macOS for native `NSVisualEffectView` / `NSGlassEffectView` translucency (macOS 26 Tahoe+ for native Liquid Glass)

## Installation

### Option 1: Install `.ankiaddon`

```bash
python3 scripts/package_addon.py
open dist/silica_glass_for_anki.ankiaddon
```

Restart Anki after installation.

### Option 2: Symlink into `addons21` (for development)

```bash
git clone https://github.com/<your-username>/glass-for-anki.git
cd glass-for-anki
ln -s "$PWD" "$HOME/Library/Application Support/Anki2/addons21/glass_for_anki"
```

Restart Anki to load the add-on.

## Development & Tests

Run the unit tests using Anki's bundled Python runtime:

```bash
PYTHONPATH=/Applications/Anki.app/Contents/Resources/app_packages \
  /Applications/Anki.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
  -m unittest discover -s tests -v
```

## Sharing on AnkiWeb or Directly

Follow [Anki's sharing guidelines](https://docs.ankiweb.net/addons/sharing):

1. Build a clean `.ankiaddon` archive (no `__pycache__`, no `.pyc`, no top-level wrapper folder):
   ```bash
   python3 scripts/package_addon.py
   ```
2. **Direct sharing:** Share `dist/silica_glass_for_anki.ankiaddon` directly. It includes `manifest.json` (`package`, `name`, `mod`, `human_version`, `min_point_version`, `max_point_version`, `conflicts`) at the root of the archive.
3. **AnkiWeb upload:** Upload `dist/silica_glass_for_anki.ankiaddon` at <https://ankiweb.net/shared/addons>.

## License

[MIT](LICENSE)
