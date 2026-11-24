# User-facing actions triggered from the menu / settings window.
# Thin glue: update state (library/config) -> redraw -> notify.

from pathlib import Path

from aqt import mw
from aqt.qt import QFileDialog
from aqt.utils import askUser, getText, openFolder, showInfo

from . import bundle as bundle_mod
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


def rename_theme(theme_id: str):
    """Rename a theme (display name only) after asking for the new name."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return None
    name, ok = getText(parent=mw, prompt="Theme name:", default=theme.name,
                       title="Rename Theme")
    if not ok:
        return None
    renamed = library.rename_theme(theme_id, name)
    if renamed is None:
        showInfo("Name cannot be empty", parent=mw)
        return None
    redraw()
    return renamed


def open_settings_window():
    """Open the standalone settings window (lazy import: dialog uses us)."""
    from . import dialog as _dialog

    return _dialog.show_settings()


def export_theme_file(theme_id: str):
    """Export one installed theme to a .atheme bundle (asks where)."""
    theme = library.get_theme(theme_id)
    if theme is None:
        showInfo("Select a theme first", parent=mw)
        return None
    path, _ = QFileDialog.getSaveFileName(
        mw,
        "Export theme",
        str(Path.home() / f"{theme.id}{bundle_mod.BUNDLE_EXT}"),
        f"Theme Store (*{bundle_mod.BUNDLE_EXT})",
    )
    if not path:
        return None
    try:
        dest = bundle_mod.export_theme(theme_id, Path(path))
    except bundle_mod.BundleError as exc:
        showInfo(f"Export failed: {exc}", parent=mw)
        return None
    showInfo(f"Exported theme '{theme.name}'", parent=mw)
    return dest


def import_theme_file():
    """Import a .atheme bundle (asks which file), then show a summary."""
    path, _ = QFileDialog.getOpenFileName(
        mw,
        "Import theme",
        str(Path.home()),
        f"Theme Store (*{bundle_mod.BUNDLE_EXT})",
    )
    if not path:
        return None
    try:
        report = bundle_mod.import_bundle(Path(path))
    except bundle_mod.BundleError as exc:
        showInfo(f"Import failed: {exc}", parent=mw)
        return None
    if report.imported:
        # Activate the first imported theme so the user sees it right away.
        set_theme(report.imported[0])
    showInfo(_format_report(report), parent=mw)
    return report


def _format_report(report) -> str:
    lines = []
    for theme_id in report.imported:
        theme = library.get_theme(theme_id)
        lines.append(f"Installed: {theme.name if theme else theme_id}")
    for label, reason in report.skipped:
        lines.append(f"Skipped {label}: {reason}")
    for item in report.ignored:
        lines.append(f"Not used by this version (kept): {item}")
    for warning in report.warnings:
        lines.append(f"Note: {warning}")
    return "\n".join(lines) or "Nothing to import"


def open_theme_folder() -> None:
    library.LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    openFolder(str(library.LIBRARY_DIR))
