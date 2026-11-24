# User-facing actions triggered from the menu.
# Thin glue: update state (config/files) -> redraw -> notify.

from pathlib import Path

from aqt import mw
from aqt.qt import QFileDialog
from aqt.utils import openFolder, showInfo

from . import config_store, themes


def redraw() -> None:
    """Redraw the current view right after a theme change."""
    mw.moveToState("deckBrowser")
    try:
        mw.toolbar.draw()
    except Exception:
        pass


def apply_theme(name: str) -> None:
    config_store.set_cfg(theme=name)
    redraw()
    showInfo(f"Theme applied: {Path(name).stem}", parent=mw)


def restore_default() -> None:
    config_store.set_cfg(theme="")
    redraw()
    showInfo("Restored default (no background)", parent=mw)


def add_theme_image() -> None:
    path, _ = QFileDialog.getOpenFileName(
        mw,
        "Select a theme image",
        str(Path.home()),
        "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.svg)",
    )
    if not path:
        return
    dest = themes.import_image(Path(path))
    apply_theme(dest.name)


def open_theme_folder() -> None:
    openFolder(str(themes.ensure_dir()))
