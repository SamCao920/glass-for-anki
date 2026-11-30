"""Package Silica Glass for Anki into a shareable .ankiaddon archive.

Follows https://docs.ankiweb.net/addons/sharing:
- Places add-on files directly at the root of the zip (no top-level folder).
- Excludes __pycache__, .pyc, tests, scripts, and OS metadata (.DS_Store).
- Validates manifest.json required fields before writing the archive.
"""

from __future__ import annotations

import json
import pathlib
import time
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
OUTPUT_FILE = DIST_DIR / "silica_glass_for_anki.ankiaddon"

INCLUDE_FILES = [
    "__init__.py",
    "config.json",
    "config.md",
    "manifest.json",
    "config.py",
    "macos_glass.py",
    "qt_theme.py",
    "settings_dialog.py",
    "web_hooks.py",
    "web/glass.css",
    "web/glass.js",
    "web/sveltekit_glass.css",
]


def _validate_manifest(manifest_path: pathlib.Path) -> None:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data.get("package"), str) or not data["package"].strip():
        raise ValueError("manifest.json must include a non-empty 'package' string")
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        raise ValueError("manifest.json must include a non-empty 'name' string")


def build_ankiaddon(
    output_path: pathlib.Path = OUTPUT_FILE,
    *,
    include_manifest: bool = True,
) -> pathlib.Path:
    """Build a .ankiaddon zip archive ready for AnkiWeb or direct sharing."""
    _validate_manifest(ROOT / "manifest.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    files = list(INCLUDE_FILES)
    if not include_manifest:
        files = [f for f in files if f != "manifest.json"]

    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in files:
            src = ROOT / rel
            if not src.is_file():
                raise FileNotFoundError(f"Missing required add-on file: {src}")
            if rel == "manifest.json":
                manifest = json.loads(src.read_text(encoding="utf-8"))
                manifest["mod"] = int(time.time())
                zf.writestr(rel, json.dumps(manifest, indent=4) + "\n")
            else:
                zf.write(src, arcname=rel)
    return output_path


if __name__ == "__main__":
    out = build_ankiaddon()
    print(f"Built {out} ({out.stat().st_size} bytes)")
