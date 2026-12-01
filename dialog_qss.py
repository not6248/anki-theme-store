# QSS / style helpers for Theme Store (verbatim move from dialog.py, 4b-2).
# No behavior change. Imported and re-exported by dialog.py.

from __future__ import annotations

from aqt.qt import QColor

SUPPORT_BUTTON_STYLE = "QPushButton { color: palette(link); border: none; }"
SUPPORT_ICON_PX = 16
# Standard system buttons: no custom colors, follow the Anki/app palette
# (covers Add, Apply, Set image, Edit and all other action buttons).
PRIMARY_BUTTON_STYLE = ""
# Native Anki buttons: no custom background, follow the app palette.
SECONDARY_BUTTON_STYLE = ""
# Sidebar nav: identical box metrics for active/idle so selecting a section
# never changes the button size. Only the background differs; no left accent
# bar and no separator lines.
#
# Every interactive pseudo-state is pinned to the same box metrics. Qt style
# sheets cascade by specificity, so Anki's application-wide rules would
# otherwise beat our plain `QPushButton { ... }` rule in that state:
# - `QPushButton:pressed:hover { background: ... }` flashes another bg,
# - `QPushButton:focus { border: 2px solid ...; margin: 0px; }` (vs the
#   always-on `QPushButton { margin: 1px; }`) grows a frame around the
#   clicked button and nudges its content until focus moves elsewhere.
# Explicit same-metrics rules neutralize all of that. `margin: 1px` is part
# of the pinned box so focus can never flip it to 0px.
_NAV_BOX = (
    "font-weight: 600; border: none; border-radius: 6px; "
    "text-align: left; padding: 8px 10px 8px 10px; margin: 1px;"
)
_NAV_STATES = ["", ":hover", ":pressed", ":focus", ":default", ":checked"]


def _nav_style(active: bool) -> str:
    if active:
        base = (
            "background: palette(highlight); color: palette(highlighted-text); "
        )
    else:
        base = "background: transparent; color: palette(window-text); "
    return "".join(
        f"QPushButton{state} {{ {base}{_NAV_BOX} }}" for state in _NAV_STATES
    )


NAV_ACTIVE_STYLE = _nav_style(True)
NAV_IDLE_STYLE = _nav_style(False)
# Borders and elevated cards follow Anki's own theme colors (resolved live
# on every call so a day/night switch is picked up on reopen; falls back to
# Qt palette tokens when Anki's theme manager is unavailable, e.g. in tests).
def _theme_manager():
    """Anki's theme manager, or None when unavailable (e.g. unit tests)."""
    try:
        from aqt.theme import theme_manager

        return theme_manager
    except (ImportError, AttributeError, RuntimeError):
        return None


def _anki_color_var(token_name: str, fallback: str) -> str:
    manager = _theme_manager()
    if manager is None:
        return fallback
    try:
        from _aqt import colors as anki_colors

        return manager.var(getattr(anki_colors, token_name))
    except (AttributeError, RuntimeError, KeyError, ValueError):
        return fallback


def _subtle_border() -> str:
    return _anki_color_var("BORDER_SUBTLE", "palette(mid)")


def _elevated_bg() -> str:
    """Anki's container background for the current theme."""
    return _anki_color_var("CANVAS_ELEVATED", "transparent")


def _dot_on_color(selected: bool) -> str:
    """Dot color for the enabled/has-content state.

    Plain white — readable on the selected (blue) button in both themes
    and on dark window backgrounds. In light mode the window itself is
    near-white, so unselected rows fall back to the system highlight blue
    to stay visible. Falls back to blue when Anki's theme is unknown.
    """
    if selected:
        return "#ffffff"
    manager = _theme_manager()
    try:
        night = bool(manager.night_mode) if manager is not None else False
    except (AttributeError, RuntimeError):
        night = False
    return "#ffffff" if night else "palette(highlight)"


# Section cards copy Anki's own containers (deck-browser .fancy table):
# elevated background, 1px subtle border, 12px container radius.
def _card_style() -> str:
    return (
        "QWidget#sectionCard { background: %s; border: 1px solid %s; "
        "border-radius: 12px; }" % (_elevated_bg(), _subtle_border())
    )


def _apply_card_shadow(widget) -> None:
    """Soft drop shadow like Anki's container (0,2 blur, faint dark).

    Single-effect approximation of Anki's layered box-shadow; the dark
    tint stays subtle on both white and dark themes. No-op when Qt
    graphics effects are unavailable (e.g. unit-test fakes).
    """
    try:
        from aqt.qt import QGraphicsDropShadowEffect

        effect = QGraphicsDropShadowEffect(widget)
        effect.setBlurRadius(8)
        effect.setOffset(0, 1)
        effect.setColor(QColor(20, 20, 20, 30))
        widget.setGraphicsEffect(effect)
    except (ImportError, AttributeError, RuntimeError, TypeError):
        pass


def _preview_box_style() -> str:
    return (
        "QLabel { border: 1px dotted %s; "
        "border-radius: 8px; font-size: 11px; padding: 6px; }"
        % _subtle_border()
    )


def _preview_image_style() -> str:
    return (
        "QLabel { border: 1px dashed %s; "
        "border-radius: 8px; padding: 0px; }" % _subtle_border()
    )


def _library_preview_style() -> str:
    return (
        "QLabel { border: 1px solid %s; "
        "border-radius: 10px; font-size: 12px; padding: 0px; }"
        % _subtle_border()
    )


def _nav_separator_style() -> str:
    # Elevated 2.5px divider on the window background (lighter than the
    # window on both themes), resolved live from Anki's theme.
    return "QWidget { border-right: 2.5px solid %s; }" % _elevated_bg()


def _library_separator_style() -> str:
    # Same 2.5px divider as the detail nav, mirrored for the right sidebar.
    # Scoped to #librarySide: a bare `QWidget` selector would leak the
    # border into the buttons (their style is empty/native).
    return "QWidget#librarySide { border-left: 2.5px solid %s; }" % _elevated_bg()


def _divider_style() -> str:
    # Anki's header rule inside the card (deck-browser `th`: 1px subtle).
    return "QWidget { background: %s; }" % _subtle_border()


# Dialog chrome follows Anki: no forced window/text/input backgrounds.
# Selections and sliders use the system highlight color.
def _dialog_list_style() -> str:
    return """
QListWidget#themeGrid {
    background: transparent;
    border: none;
    outline: none;
}
QListWidget#themeGrid::item {
    border: 1px solid %s;
    border-radius: 8px;
    padding: 4px;
    background: transparent;
    /* Inter-card gap = 2 x margin = button GAP (grid stride == item width,
       so adjacent item rects abut and only the margins show as the gap). */
    margin: 4px;
}
QListWidget#themeGrid::item:selected {
    /* Same 1px width as normal (color-only change, nothing moves) with a
       native alternate-row tint instead of a heavy outline. */
    border: 1px solid palette(highlight);
    background: palette(alternate-base);
}
QListWidget#themeGrid::item:hover:!selected {
    border: 1px solid palette(highlight);
}
QListWidget#cssList::item {
    padding: 6px 8px;
    border-radius: 4px;
}
QListWidget#cssList::item:selected {
    background: palette(highlight);
    color: palette(highlighted-text);
}
""" % _subtle_border()


def _dialog_slider_style() -> str:
    return """
QSlider::groove:horizontal {
    height: 6px;
    background: palette(mid);
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: palette(highlight);
    border-radius: 3px;
}
QSlider::add-page:horizontal {
    background: palette(mid);
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: palette(highlight);
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}
"""


def _dialog_style() -> str:
    return _dialog_list_style() + _dialog_slider_style()


def _set_style(widget, qss: str) -> None:
    # Fakes lack setStyleSheet (AttributeError); deleted Qt objects raise RuntimeError.
    try:
        widget.setStyleSheet(qss)
    except (AttributeError, RuntimeError, TypeError):
        pass


def _set_object_name(widget, name: str) -> None:
    try:
        widget.setObjectName(name)
    except (AttributeError, RuntimeError, TypeError):
        pass


def _set_fixed_size(widget, w: int, h: int) -> None:
    try:
        widget.setFixedSize(w, h)
    except (AttributeError, RuntimeError, TypeError):
        pass
