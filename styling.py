# CSS generation + injection. All background styling lives here —
# pages, night mode tweaks, reviewer vs. browser differences go here later.
#
# Areas (NOTES): every page belongs to one area ("main", "toolbar",
# "toolbar_bottom"). An area can carry its own image and its own effects;
# anything unset inherits from "main" (library.Theme.area_* does that).

from urllib.parse import quote

from . import library
from .const import (
    ADDON,
    AREA_MAIN,
    AREA_TOOLBAR,
    AREA_TOOLBAR_BOTTOM,
    FIT_CSS_SIZE,
    LIBRARY_URL_PREFIX,
)


def _addon_file_url(theme_id: str, rel: str) -> str:
    """Public /_addons URL for one file inside an installed theme."""
    prefix = LIBRARY_URL_PREFIX
    quoted_rel = "/".join(quote(part, safe="") for part in rel.split("/"))
    return f"/_addons/{ADDON}/{prefix}/{quote(str(theme_id), safe='')}/{quoted_rel}"


# Top/bottom toolbar webviews render their own copy of the background,
# which looks like detached bands (cover is computed per webview).
# Detected by webview class (real names from a live Anki session) and by
# the toolbar stylesheets (ground truth from Anki's own toolbar.draw calls).
_TOOLBAR_CONTEXTS = {
    "aqt.toolbar.Toolbar": AREA_TOOLBAR,
    "aqt.toolbar.TopToolbar": AREA_TOOLBAR,
    "aqt.toolbar.BottomBar": AREA_TOOLBAR_BOTTOM,
    "aqt.deckbrowser.DeckBrowserBottomBar": AREA_TOOLBAR_BOTTOM,
}
_TOOLBAR_CSS = {
    "toolbar.css": AREA_TOOLBAR,
    "toolbar-bottom.css": AREA_TOOLBAR_BOTTOM,
}


def _css_basenames(web_content) -> list[str]:
    """Basenames of the stylesheets attached to `web_content`."""
    try:
        items = getattr(web_content, "css", None) or []
        return [str(path).split("/")[-1] for path in items]
    except (AttributeError, TypeError):
        return []


def page_area(web_content, context) -> str:
    """Which background area this webview belongs to (default "main")."""
    cls = type(context)
    area = _TOOLBAR_CONTEXTS.get(f"{cls.__module__}.{cls.__name__}")
    if area:
        return area
    for base in _css_basenames(web_content):
        area = _TOOLBAR_CSS.get(base)
        if area:
            return area
    return AREA_MAIN


def area_image_rel(theme, area: str) -> str:
    """Image used for an area.

    An area's own image always wins (and works even with "Show on =
    main"). Without one, toolbars inherit the main background only when
    the theme shows it everywhere; with "main" they stay plain.
    """
    if area != AREA_MAIN:
        rel = theme.area_rel(area)
        if rel and theme.area_enabled(area):
            return rel
        if theme.background_areas == "main":
            return ""
    if not theme.background_enabled:
        return ""
    return theme.background_rel


def build_css(theme=None, area: str = AREA_MAIN) -> str:
    if theme is None:
        theme = library.get_active()
    if theme is None:
        return ""
    rel = area_image_rel(theme, area)
    if not rel:
        return ""

    url = _addon_file_url(theme.id, rel)
    size = FIT_CSS_SIZE.get(theme.area_fit(area), "cover")
    return f"""
    body::before {{
        content: "";
        position: fixed;
        top: 0; left: 0; bottom: 0; right: 0;
        background-image: url("{url}");
        background-size: {size};
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
        opacity: {theme.area_opacity(area)};
        filter: blur({theme.area_blur(area)}px);
        z-index: -99;
        pointer-events: none;
    }}
    """


def _stock_names(web_content) -> set[str]:
    """Basenames (without ext) of the stock stylesheets a page loads."""
    return {
        base[: -len(".css")]
        for base in _css_basenames(web_content)
        if base.endswith(".css")
    }


def css_urls(theme, web_content) -> list[str]:
    """Theme CSS files matching the stock stylesheets of this page."""
    if not library.css_enabled(theme):
        return []
    page = _stock_names(web_content)
    urls = []
    for name in library.css_files(theme):
        if name[: -len(".css")] in page:
            urls.append(_addon_file_url(theme.id, f"css/{name}"))
    return urls


def gear_url(theme) -> str:
    """Public URL for a theme's custom gear icon, or '' when none."""
    if theme is None or not theme.gear_rel:
        return ""
    if theme.gear_path is None:
        return ""
    return _addon_file_url(theme.id, theme.gear_rel)


def build_gear_css(theme=None) -> str:
    """CSS overriding the deck-list gear icon (.gears), or '' when none.

    Anki inverts .gears in night mode (filter: invert), which would flip
    a custom icon's colors too — so reset the filter to show the file as-is.
    """
    if theme is None:
        theme = library.get_active()
    if theme is None or not theme.gear_enabled:
        return ""
    url = gear_url(theme)
    if not url:
        return ""
    return f"""
    img.gears {{
        content: url("{url}") !important;
        filter: none !important;
        opacity: 1 !important;
    }}
    """


def inject_css(web_content, context) -> None:
    theme = library.get_active()
    if theme is None:
        return
    # Classify the page BEFORE appending theme CSS: a user stylesheet
    # named toolbar.css must not make a main page look like a toolbar.
    area = page_area(web_content, context)
    for url in css_urls(theme, web_content):
        web_content.css.append(url)
    css = build_css(theme, area)
    if css:
        web_content.head += f"<style>{css}</style>"
    gear_css = build_gear_css(theme)
    if gear_css:
        web_content.head += f"<style>{gear_css}</style>"
