# CSS generation + injection. All background styling lives here —
# pages, night mode tweaks, reviewer vs. browser differences go here later.

from urllib.parse import quote

from . import config_store, themes
from .const import ADDON
from .utils import clamp_opacity


def build_css() -> str:
    name = themes.current_theme()
    if not name:
        return ""

    opacity = clamp_opacity(config_store.get_cfg().get("opacity", 1.0))
    url = f"/_addons/{ADDON}/themes/{quote(name)}"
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
        opacity: {opacity};
        z-index: -99;
        pointer-events: none;
    }}
    """


def inject_css(web_content, context) -> None:
    css = build_css()
    if css:
        web_content.head += f"<style>{css}</style>"
