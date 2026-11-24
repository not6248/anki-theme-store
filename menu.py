# Tools-menu construction. Rebuilt on every open so the theme
# list always matches the files on disk.

from aqt import mw
from aqt.qt import QAction, QMenu

from . import actions, themes


def build_menu() -> QMenu:
    menu = mw.form.menuTools.addMenu("Simple Theme")
    menu.aboutToShow.connect(lambda: _rebuild(menu))
    return menu


def _rebuild(menu) -> None:
    menu.clear()

    act_add = QAction("Add theme image...", menu)
    act_add.triggered.connect(actions.add_theme_image)
    menu.addAction(act_add)

    menu.addSeparator()

    files = themes.theme_files()
    if not files:
        empty = QAction("(no themes yet)", menu)
        empty.setEnabled(False)
        menu.addAction(empty)

    active = themes.current_theme()
    for f in files:
        act = QAction(f.stem, menu)
        act.setCheckable(True)
        act.setChecked(f.name == active)
        act.triggered.connect(lambda _=False, n=f.name: actions.apply_theme(n))
        menu.addAction(act)

    menu.addSeparator()

    act_restore = QAction("Restore default", menu)
    act_restore.setEnabled(bool(active))
    act_restore.triggered.connect(actions.restore_default)
    menu.addAction(act_restore)

    act_folder = QAction("Open theme folder", menu)
    act_folder.triggered.connect(actions.open_theme_folder)
    menu.addAction(act_folder)
