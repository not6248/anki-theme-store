# Theme Store — entry point.
# Anki loads this file first. It only wires modules together:
# migrate legacy data -> web exports -> CSS hook -> menu.

from aqt import gui_hooks, mw

from . import library
from . import menu as menu_module
from . import styling
from .const import ADDON, WEB_EXPORTS_PATTERN

library.ensure_migrated()

# Let Anki serve installed theme files via /_addons/theme_store/user_files/library/...
mw.addonManager.setWebExports(ADDON, WEB_EXPORTS_PATTERN)

gui_hooks.webview_will_set_content.append(styling.inject_css)

menu_module.build_action()
