# Tools-menu entry — a single action that opens the settings window.
# No submenu: clicking Tools > Simple Theme goes straight to the dialog.

from aqt import mw
from aqt.qt import QAction

from . import actions


def build_action() -> QAction:
    action = QAction("Simple Theme...", mw)
    action.triggered.connect(actions.open_settings_window)
    mw.form.menuTools.addAction(action)
    return action
