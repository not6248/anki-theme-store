# CSS generation + injection. All background styling lives here —
# pages, night mode tweaks, reviewer vs. browser differences go here later.

from urllib.parse import quote

from . import library
from .const import ADDON


def build_css() -> str:
    theme = library.get_active()
    if theme is None or not theme.background_rel:
        return ""

    url = f"/_addons/{ADDON}/library/{quote(theme.id)}/{quote(theme.background_rel)}"
    return f"""
    body::before {{
        content: "";
        position: fixed;
        top: 0; left: 0; bottom: 0; right: 0;
        background-image: url("{url}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
        opacity: {theme.opacity};
        z-index: -99;
        pointer-events: none;
    }}
    """


def inject_css(web_content, context) -> None:
    css = build_css()
    if css:
        web_content.head += f"<style>{css}</style>"
