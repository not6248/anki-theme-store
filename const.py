# Shared constants for the Simple Theme add-on.
# Keep only values here — no Anki imports, no side effects.

from pathlib import Path

ADDON = "simple_theme"
ADDON_DIR = Path(__file__).parent
THEME_DIR = ADDON_DIR / "themes"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg")

# Regex handed to setWebExports so Anki serves theme images.
WEB_EXPORTS_PATTERN = r"themes/.*"
