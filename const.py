# Shared constants for the Theme Store add-on.
# Keep only values here — no Anki imports, no side effects.

from pathlib import Path

ADDON = "theme_store"
ADDON_DIR = Path(__file__).parent

# v0.2+ layout: one folder per theme (Theme Store model).
# User data lives under user_files/ — Anki wipes everything else in the
# add-on folder on update (only user_files/ and meta.json survive).
USER_FILES_DIR = ADDON_DIR / "user_files"
LIBRARY_DIR = USER_FILES_DIR / "library"

# URL prefix (after /_addons/<addon>/) matching LIBRARY_DIR above.
LIBRARY_URL_PREFIX = "user_files/library"

# Legacy v0.1 layout: loose images directly in themes/ (migrated on startup).
LEGACY_THEME_DIR = ADDON_DIR / "themes"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg")

# Longest stored theme name (display/confirmations are shortened further).
MAX_NAME_LEN = 60

# Warn-only threshold for Set Background (NOTES #10): keep original,
# no resize/webp — just notify when a single image is this big.
LARGE_IMAGE_WARN_BYTES = 15 * 1024 * 1024

# Background fit choices in the Images tab. "fill" stretches the image to
# the full page (CSS background-size has no "fill" — it maps to 100% 100%).
BACKGROUND_FITS = ("cover", "contain", "fill")
FIT_CSS_SIZE = {"cover": "cover", "contain": "contain", "fill": "100% 100%"}

# "Show on" switch for the whole theme: every page, or the main view only.
BACKGROUND_AREAS = ("all", "main")

# Background areas, in UI order. Each area may carry its own image plus
# its own effects (opacity/blur/fit); unset values inherit from "main",
# so adding a new area is one line here + one slot + one UI section.
AREA_MAIN = "main"
AREA_TOOLBAR = "toolbar"
AREA_TOOLBAR_BOTTOM = "toolbar_bottom"
BACKGROUND_AREAS_ALL = (AREA_MAIN, AREA_TOOLBAR, AREA_TOOLBAR_BOTTOM)
# Area -> asset slot that stores its own image ("" = no per-area image).
AREA_SLOTS = {
    AREA_MAIN: "background",
    AREA_TOOLBAR: "toolbar",
    AREA_TOOLBAR_BOTTOM: "toolbar_bottom",
}
# Toolbar areas: only shown when the theme's "Show on" is "all".
TOOLBAR_AREAS = (AREA_TOOLBAR, AREA_TOOLBAR_BOTTOM)
# Per-area effect keys and their defaults (all inherit from "main").
AREA_SETTING_DEFAULTS = {"opacity": 1.0, "blur": 0, "fit": "cover"}
# Effect key -> legacy top-level settings key used by the main area.
AREA_LEGACY_KEYS = {"opacity": "opacity", "blur": "blur", "fit": "background_fit"}

# Blur slider range for the background image (px, integers).
BLUR_MIN_PX = 0
BLUR_MAX_PX = 20

# Regex handed to setWebExports so Anki serves installed theme files.
WEB_EXPORTS_PATTERN = r"user_files/library/.*"

# About dialog (NOTES #5): links shown there.
REPO_URL = "https://github.com/not6248/anki-theme-store"
SUPPORT_URL = "https://ko-fi.com/A8T22BBACQ"

# Bundled artwork (shipped with the add-on, not user data).
ICONS_DIR = ADDON_DIR / "icons"
KOFI_SYMBOL = ICONS_DIR / "kofi_symbol.png"
