# User-facing actions triggered from the menu / settings window.
# Thin glue: update state (library/config) -> redraw -> notify.

from pathlib import Path

from aqt import mw
from aqt.qt import QFileDialog
from aqt.utils import askUser, openFolder, showInfo

from . import config_store, library
from .utils import clamp_opacity


def redraw() -> None:
    """Redraw the current view right after a theme change."""
    mw.moveToState("deckBrowser")
    try:
        mw.toolbar.draw()
    except Exception:
        pass


def apply_theme(theme_id: str) -> None:
    theme = library.get_theme(theme_id)
    if theme is None:
        return
    library.set_active_id(theme_id)
    redraw()
    showInfo(f"Theme applied: {theme.name}", parent=mw)


def set_theme(theme_id: str) -> None:
    """Switch theme silently (no popup) — used for live preview."""
    library.set_active_id(theme_id)
    redraw()


def set_opacity(value: float) -> None:
    """Set the active theme's background opacity (clamped to 0.0–1.0)."""
    theme = library.get_active()
    if theme is None:
        return
    theme.settings["opacity"] = clamp_opacity(value)
    library.save_theme(theme)
    redraw()


def restore_default() -> None:
    library.set_active_id("")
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
    theme = library.create_theme_from_image(
        Path(path), opacity=config_store.get_cfg().get("opacity", 1.0)
    )
    apply_theme(theme.id)


def delete_theme(theme_id: str) -> bool:
    """Delete a theme package after confirmation. Returns True if deleted."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return False
    if not askUser(f"Delete theme '{theme.name}'?", parent=mw):
        return False
    if not library.delete_theme(theme_id):
        showInfo(f"Could not delete {theme.name}", parent=mw)
        return False
    redraw()
    return True


def open_settings_window():
    """Open the standalone settings window (lazy import: dialog uses us)."""
    from . import dialog as _dialog

    return _dialog.show_settings()


def open_theme_folder() -> None:
    openFolder(str(library.LIBRARY_DIR))
