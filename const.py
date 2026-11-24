# Shared constants for the Simple Theme add-on.
# Keep only values here — no Anki imports, no side effects.

from pathlib import Path

ADDON = "simple_theme"
ADDON_DIR = Path(__file__).parent

# v0.2+ layout: one folder per theme (Theme Store model).
LIBRARY_DIR = ADDON_DIR / "library"

# Legacy v0.1 layout: loose images directly in themes/ (migrated on startup).
LEGACY_THEME_DIR = ADDON_DIR / "themes"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg")

# Regex handed to setWebExports so Anki serves installed theme files.
WEB_EXPORTS_PATTERN = r"library/.*"
