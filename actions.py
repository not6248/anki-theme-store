# User-facing actions triggered from the menu / settings window.
# Thin glue: update state (library/config) -> redraw -> notify.

from pathlib import Path

from aqt import mw
from aqt.qt import QFileDialog
from aqt.utils import askUser, getText, openFolder, showInfo

from . import bundle as bundle_mod
from . import config_store, library
from .const import LARGE_IMAGE_WARN_BYTES, MAX_NAME_LEN
from .utils import clamp_opacity, shorten


_active_parent = None


def _ui_parent():
    """Parent for dialogs: the active Theme Store window when set, else mw."""
    return _active_parent or mw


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
    showInfo(f"Theme applied: {shorten(theme.name, MAX_NAME_LEN)}", parent=_ui_parent())


def set_theme(theme_id: str) -> None:
    """Switch theme silently (no popup) — used for live preview."""
    library.set_active_id(theme_id)
    redraw()


def set_opacity(theme_id: str, value: float) -> None:
    """Set a theme's background opacity. Redraws only if it is active."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return
    theme.settings["opacity"] = clamp_opacity(value)
    library.save_theme(theme)
    if library.get_active_id() == theme_id:
        redraw()


def set_css_enabled(theme_id: str, enabled: bool) -> None:
    """Turn a theme's custom CSS on/off (redraws so pages pick it up)."""
    if library.get_theme(theme_id) is None:
        return
    library.set_css_enabled(theme_id, enabled)
    redraw()


def delete_css_file(theme_id: str, filename: str) -> bool:
    """Delete a custom CSS file after confirmation. Returns True if deleted."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return False
    if not askUser(f"Delete custom CSS '{filename}'?", parent=_ui_parent()):
        return False
    if not library.remove_css_file(theme_id, filename):
        showInfo(f"Could not delete {filename} (file not found)", parent=_ui_parent())
        return False
    redraw()
    return True


def open_css_folder(theme_id: str) -> None:
    """Open the theme's css/ folder in the file manager."""
    folder = library.css_dir(theme_id)
    if folder is None:
        showInfo("Select a theme first", parent=_ui_parent())
        return
    openFolder(str(folder))


def reset_css_file(theme_id: str, filename: str) -> bool:
    """Reset one custom CSS file to the starter template, after confirmation."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return False
    if not askUser(f"Reset '{filename}' to the starter template?", parent=_ui_parent()):
        return False
    if not library.reset_css_file(theme_id, filename):
        showInfo(f"Could not reset {filename} (file not found)", parent=_ui_parent())
        return False
    redraw()
    return True


def restore_default() -> None:
    library.set_active_id("")
    redraw()
    showInfo("Restored default (no background)", parent=_ui_parent())


def add_theme():
    """Create a new (empty) theme after asking for its name.

    The theme is NOT activated — the user adds a background inside it
    and applies it explicitly with the Apply button.
    """
    name, ok = getText(
        "Theme name:", parent=_ui_parent(), default="My Theme", title="New Theme"
    )
    if not ok:
        return None
    name = (name or "").strip() or "Untitled Theme"
    return library.create_theme(
        name, opacity=config_store.get_cfg().get("opacity", 1.0)
    )


def set_theme_background(theme_id: str):
    """Pick an image file and set it as the theme's background."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return None
    path, _ = QFileDialog.getOpenFileName(
        _ui_parent(),
        "Select a background image",
        str(Path.home()),
        "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.svg)",
    )
    if not path:
        return None
    try:
        if Path(path).stat().st_size > LARGE_IMAGE_WARN_BYTES:
            size_mb = Path(path).stat().st_size / (1024 * 1024)
            showInfo(
                f"Large image ({size_mb:.1f} MB, over "
                f"{LARGE_IMAGE_WARN_BYTES // (1024 * 1024)} MB): "
                "kept as-is (no resize/convert). "
                "The theme file and exported .atheme will be large.",
                parent=_ui_parent(),
            )
    except OSError:
        pass
    updated = library.set_background(theme_id, Path(path))
    if updated is None:
        return None
    # Picking a new image means "use this" — re-enable the slot.
    library.set_image_enabled(theme_id, "background", True)
    if library.get_active_id() == theme_id:
        redraw()
    return library.get_theme(theme_id)


def set_theme_gear(theme_id: str):
    """Pick an image file and set it as the theme's deck-list gear icon."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return None
    path, _ = QFileDialog.getOpenFileName(
        _ui_parent(),
        "Select a gear icon",
        str(Path.home()),
        "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.svg)",
    )
    if not path:
        return None
    try:
        if Path(path).stat().st_size > LARGE_IMAGE_WARN_BYTES:
            size_mb = Path(path).stat().st_size / (1024 * 1024)
            showInfo(
                f"Large image ({size_mb:.1f} MB, over "
                f"{LARGE_IMAGE_WARN_BYTES // (1024 * 1024)} MB): "
                "kept as-is (no resize/convert). "
                "The theme file and exported .atheme will be large.",
                parent=_ui_parent(),
            )
    except OSError:
        pass
    updated = library.set_gear(theme_id, Path(path))
    if updated is None:
        return None
    # Picking a new image means "use this" — re-enable the slot.
    library.set_image_enabled(theme_id, "gear", True)
    if library.get_active_id() == theme_id:
        redraw()
    return library.get_theme(theme_id)


def clear_theme_gear(theme_id: str):
    """Remove a theme's custom gear icon (deck list uses the default)."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return None
    label = shorten(theme.name, MAX_NAME_LEN)
    if not askUser(f"Remove gear icon for '{label}'?", parent=_ui_parent()):
        return None
    updated = library.clear_gear(theme_id)
    if updated is None:
        return None
    if library.get_active_id() == theme_id:
        redraw()
    return updated


def clear_theme_background(theme_id: str):
    """Remove a theme's background image (pages use the default)."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return None
    label = shorten(theme.name, MAX_NAME_LEN)
    if not askUser(f"Remove background image for '{label}'?", parent=_ui_parent()):
        return None
    updated = library.clear_background(theme_id)
    if updated is None:
        return None
    if library.get_active_id() == theme_id:
        redraw()
    return updated


def set_image_enabled(theme_id: str, slot: str, enabled: bool) -> None:
    """Turn a theme's image slot on/off (redraws so pages pick it up)."""
    if library.get_theme(theme_id) is None:
        return
    library.set_image_enabled(theme_id, slot, enabled)
    redraw()


def delete_theme(theme_id: str) -> bool:
    """Delete a theme package after confirmation. Returns True if deleted."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return False
    label = shorten(theme.name, MAX_NAME_LEN)
    if not askUser(f"Delete theme '{label}'?", parent=_ui_parent()):
        return False
    if not library.delete_theme(theme_id):
        showInfo(f"Could not delete {label}", parent=_ui_parent())
        return False
    redraw()
    return True


def rename_theme(theme_id: str):
    """Rename the theme (display name only) after asking for the new name."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return None
    name, ok = getText(
        "Theme name:",
        parent=_ui_parent(),
        default=theme.name[:MAX_NAME_LEN],
        title="Rename Theme",
    )
    if not ok:
        return None
    entered = (name or "").strip()
    renamed = library.rename_theme(theme_id, entered)
    if renamed is None:
        showInfo("Name cannot be empty", parent=_ui_parent())
        return None
    if len(entered) > MAX_NAME_LEN:
        showInfo(
            f"Theme name is limited to {MAX_NAME_LEN} characters",
            parent=_ui_parent(),
        )
    redraw()
    return renamed


def rename_theme_to(theme_id: str, new_name: str):
    """Rename with an already-collected name (used by the custom dialog)."""
    if not (new_name or "").strip():
        showInfo("Name cannot be empty", parent=_ui_parent())
        return None
    renamed = library.rename_theme(theme_id, new_name)
    if renamed is None:
        return None
    redraw()
    return renamed


def clone_theme(theme_id: str, name: str | None = None):
    """Duplicate a theme package (asks the caller for the name).

    Non-destructive: never overwrites, the original stays untouched and
    the clone is not activated. A blank name notifies and aborts.
    """
    if isinstance(name, str) and not name.strip():
        showInfo("Name cannot be empty", parent=_ui_parent())
        return None
    clone = library.clone_theme(theme_id, name=name)
    if clone is None:
        if library.get_theme(theme_id) is not None:
            showInfo("Could not duplicate theme", parent=_ui_parent())
        return None
    showInfo(
        f"Duplicated as '{shorten(clone.name, MAX_NAME_LEN)}'",
        parent=_ui_parent(),
    )
    return clone


def open_settings_window():
    """Open the standalone settings window (lazy import: dialog uses us)."""
    from . import dialog as _dialog

    return _dialog.show_settings()


def export_theme_file(theme_id: str):
    """Export one installed theme to a .atheme bundle (asks where)."""
    theme = library.get_theme(theme_id)
    if theme is None:
        showInfo("Select a theme first", parent=_ui_parent())
        return None
    path, _ = QFileDialog.getSaveFileName(
        _ui_parent(),
        "Export theme",
        str(Path.home() / f"{theme.id}{bundle_mod.BUNDLE_EXT}"),
        f"Theme Store (*{bundle_mod.BUNDLE_EXT})",
    )
    if not path:
        return None
    try:
        dest = bundle_mod.export_theme(theme_id, Path(path))
    except bundle_mod.BundleError as exc:
        showInfo(f"Export failed: {exc}", parent=_ui_parent())
        return None
    showInfo(f"Exported theme '{shorten(theme.name, MAX_NAME_LEN)}'", parent=_ui_parent())
    return dest


def import_theme_file():
    """Import a .atheme bundle (asks which file), then show a summary."""
    path, _ = QFileDialog.getOpenFileName(
        _ui_parent(),
        "Import theme",
        str(Path.home()),
        f"Theme Store (*{bundle_mod.BUNDLE_EXT})",
    )
    if not path:
        return None
    try:
        report = bundle_mod.import_bundle(Path(path))
    except bundle_mod.BundleError as exc:
        showInfo(f"Import failed: {exc}", parent=_ui_parent())
        return None
    if report.imported:
        # Activate the first imported theme so the user sees it right away.
        set_theme(report.imported[0])
    showInfo(_format_report(report), parent=_ui_parent())
    return report


def _format_report(report) -> str:
    lines = []
    for theme_id in report.imported:
        theme = library.get_theme(theme_id)
        name = shorten(theme.name, MAX_NAME_LEN) if theme else theme_id
        lines.append(f"Installed: {name}")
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
