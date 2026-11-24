# Simple Theme — entry point.
# Anki loads this file first. It only wires modules together:
# web exports -> CSS hook -> menu. All logic lives in sibling modules.

from aqt import gui_hooks, mw

from . import menu as menu_module
from . import styling
from .const import ADDON, WEB_EXPORTS_PATTERN

# Let Anki serve images in themes/ via /_addons/simple_theme/themes/<file>
mw.addonManager.setWebExports(ADDON, WEB_EXPORTS_PATTERN)

gui_hooks.webview_will_set_content.append(styling.inject_css)

menu_module.build_action()
