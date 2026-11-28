# Backward-compat shim (4b-4). Real code lives in dialog_* submodules.
# dialog.py only re-exports; no logic here.

from __future__ import annotations

from .dialog_consts import (
    ABOUT_WIDTH as ABOUT_WIDTH,
    BUTTON_H as BUTTON_H,
    CARD_H as CARD_H,
    CARD_W as CARD_W,
    DETAIL_BG as DETAIL_BG,
    DETAIL_BOTTOM_TOOLBAR as DETAIL_BOTTOM_TOOLBAR,
    DETAIL_CSS as DETAIL_CSS,
    DETAIL_GEAR as DETAIL_GEAR,
    DETAIL_TOP_TOOLBAR as DETAIL_TOP_TOOLBAR,
    GAP as GAP,
    GEAR_PREVIEW_SIZE as GEAR_PREVIEW_SIZE,
    INDICATOR_W as INDICATOR_W,
    LIBRARY_PREVIEW_SIZE as LIBRARY_PREVIEW_SIZE,
    NAME_MAX_W as NAME_MAX_W,
    NAV_W as NAV_W,
    OPACITY_DEBOUNCE_MS as OPACITY_DEBOUNCE_MS,
    PAD as PAD,
    PAGE_DETAIL as PAGE_DETAIL,
    PAGE_LIBRARY as PAGE_LIBRARY,
    PILL_H as PILL_H,
    PILL_RADIUS as PILL_RADIUS,
    PILL_W as PILL_W,
    PREVIEW_H as PREVIEW_H,
    PREVIEW_W as PREVIEW_W,
    SIDE_W as SIDE_W,
    STATUS_ICON_W as STATUS_ICON_W,
    THUMB_SIZE as THUMB_SIZE,
    TITLE as TITLE,
    TOOLBAR_PREVIEW_H as TOOLBAR_PREVIEW_H,
    TOOLBAR_PREVIEW_W as TOOLBAR_PREVIEW_W,
    WINDOW_H as WINDOW_H,
    WINDOW_W as WINDOW_W,
    _AREA_LABELS as _AREA_LABELS,
    DEFAULT_LABEL as DEFAULT_LABEL,
)
from .dialog_main import SettingsDialog as SettingsDialog
from .dialog_main import _SLOT_CLEAR_ACTIONS as _SLOT_CLEAR_ACTIONS
from .dialog_main import _SLOT_SET_ACTIONS as _SLOT_SET_ACTIONS
from .dialog_main import show_settings as show_settings
from .dialog_widgets import AboutDialog as AboutDialog
from .dialog_widgets import CssEditorDialog as CssEditorDialog
from .dialog_widgets import JumpSlider as JumpSlider
from .dialog_widgets import TextInputDialog as TextInputDialog
from .dialog_widgets import _coffee_icon as _coffee_icon
from .dialog_widgets import _preview_image as _preview_image
from .dialog_widgets import _preview_text as _preview_text
from .dialog_widgets import _render_slot_preview as _render_slot_preview
from .dialog_widgets import _rounded_pixmap as _rounded_pixmap
from .dialog_widgets import _set_elided_text as _set_elided_text
from .dialog_widgets import _square_thumb as _square_thumb
from .dialog_widgets import _status_thumb as _status_thumb
from .dialog_widgets import _support_button as _support_button
from .dialog_widgets import _support_icon as _support_icon

__all__ = [
    "AboutDialog",
    "CssEditorDialog",
    "JumpSlider",
    "SettingsDialog",
    "TextInputDialog",
    "show_settings",
    "TITLE",
    "DEFAULT_LABEL",
]
