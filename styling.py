# CSS generation + injection. All background styling lives here —
# pages, night mode tweaks, reviewer vs. browser differences go here later.

from urllib.parse import quote

from . import library
from .const import ADDON, FIT_CSS_SIZE, LIBRARY_URL_PREFIX


def _addon_file_url(theme_id: str, rel: str) -> str:
    """Public /_addons URL for one file inside an installed theme."""
    prefix = LIBRARY_URL_PREFIX
    return f"/_addons/{ADDON}/{prefix}/{quote(theme_id)}/{quote(rel)}"


# Top/bottom toolbar webviews render their own copy of the background,
# which looks like detached bands (cover is computed per webview).
# "main" area themes skip these so only the content view shows the image.
# Detected by webview class (when Anki passes it) and by the toolbar
# stylesheets (ground truth from Anki's own toolbar.draw calls).
_TOOLBAR_CONTEXTS = frozenset({"aqt.toolbar.Toolbar", "aqt.toolbar.BottomBar"})
_TOOLBAR_CSS = frozenset({"toolbar.css", "toolbar-bottom.css"})


def _is_toolbar_context(context) -> bool:
    cls = type(context)
    return f"{cls.__module__}.{cls.__name__}" in _TOOLBAR_CONTEXTS


def _is_toolbar_page(web_content, context) -> bool:
    if _is_toolbar_context(context):
        return True
    try:
        css = getattr(web_content, "css", None) or []
        names = {str(path).split("/")[-1] for path in css}
    except Exception:
        return False
    return not _TOOLBAR_CSS.isdisjoint(names)


def build_css(theme=None, context=None) -> str:
    if theme is None:
        theme = library.get_active()
    if theme is None or not theme.background_rel:
        return ""
    if not theme.background_enabled:
        return ""
    if theme.background_areas == "main" and _is_toolbar_context(context):
        return ""

    url = _addon_file_url(theme.id, theme.background_rel)
    size = FIT_CSS_SIZE.get(theme.background_fit, "cover")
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
        opacity: {theme.opacity};
        filter: blur({theme.blur}px);
        z-index: -99;
        pointer-events: none;
    }}
    """


def _stock_names(web_content) -> set[str]:
    """Basenames (without ext) of the stock stylesheets a page loads."""
    names = set()
    for css in getattr(web_content, "css", []):
        base = str(css).split("/")[-1]
        if base.endswith(".css"):
            names.add(base[: -len(".css")])
    return names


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


def build_gear_css() -> str:
    """CSS overriding the deck-list gear icon (.gears), or '' when none.

    Anki inverts .gears in night mode (filter: invert), which would flip
    a custom icon's colors too — so reset the filter to show the file as-is.
    """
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
    for url in css_urls(theme, web_content):
        web_content.css.append(url)
    if theme.background_areas == "main" and _is_toolbar_page(
        web_content, context
    ):
        return
    css = build_css(theme, context)
    if css:
        web_content.head += f"<style>{css}</style>"
    gear_css = build_gear_css()
    if gear_css:
        web_content.head += f"<style>{gear_css}</style>"
