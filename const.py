# Shared constants for the Theme Store add-on.
# Keep only values here — no Anki imports, no side effects.

from pathlib import Path

ADDON = "theme_store"
ADDON_DIR = Path(__file__).parent

# v0.2+ layout: one folder per theme (Theme Store model).
LIBRARY_DIR = ADDON_DIR / "library"

# Legacy v0.1 layout: loose images directly in themes/ (migrated on startup).
LEGACY_THEME_DIR = ADDON_DIR / "themes"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg")

# Longest stored theme name (display/confirmations are shortened further).
MAX_NAME_LEN = 60

# Warn-only threshold for Set Background (NOTES #10): keep original,
# no resize/webp — just notify when a single image is this big.
LARGE_IMAGE_WARN_BYTES = 15 * 1024 * 1024

# Regex handed to setWebExports so Anki serves installed theme files.
WEB_EXPORTS_PATTERN = r"library/.*"
