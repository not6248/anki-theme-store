# UI constants for the Theme Store settings window (verbatim move from dialog.py).
# No Anki imports, no logic — single source for sizes/pages/debounce (4b).

TITLE = "Theme Store Settings"
DEFAULT_LABEL = "Default (no background)"
_AREA_LABELS = {"main": "Main area only", "all": "All areas"}
PREVIEW_W, PREVIEW_H = 88, 88
THUMB_SIZE = 112
GEAR_PREVIEW_SIZE = 88
TOOLBAR_PREVIEW_W, TOOLBAR_PREVIEW_H = 88, 88
CARD_W, CARD_H = 124, 154
SIDE_W = 240
NAV_W = 176
# Indicator lane in front of every library thumbnail (0 in card grid mode).
INDICATOR_W = 0
PILL_W = 4
PILL_H = 24
PILL_RADIUS = 2
STATUS_ICON_W = INDICATOR_W + THUMB_SIZE
PAGE_LIBRARY = 0
PAGE_DETAIL = 1
DETAIL_BG = 0
DETAIL_TOP_TOOLBAR = 1
DETAIL_BOTTOM_TOOLBAR = 2
DETAIL_GEAR = 3
DETAIL_CSS = 4
# Fixed About box width (height follows the content, like TextInputDialog).
ABOUT_WIDTH = 360
# One spacing scale for the whole window: outer padding and gaps.
PAD = 12
GAP = 8
# Sidebar preview frame fills the button width (sidebar is SIDE_W wide with
# a PAD left margin, buttons stretch the remaining width).
LIBRARY_PREVIEW_SIZE = SIDE_W - PAD
BUTTON_H = 30
WINDOW_W = 800
WINDOW_H = 560
# Max width of the theme name in the detail header; longer names are elided.
NAME_MAX_W = 240
# Wait this long after the last opacity change before saving + redrawing.
OPACITY_DEBOUNCE_MS = 250
