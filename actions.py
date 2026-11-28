# User-facing actions triggered from the menu / settings window.
# Thin glue: update state (library/config) -> redraw -> notify.

from __future__ import annotations

from pathlib import Path
from typing import Any

from aqt import mw
from aqt.qt import QFileDialog
from aqt.utils import askUser, openFolder, showInfo

from . import bundle as bundle_mod
from . import config_store, library
from .const import (
    AREA_LEGACY_KEYS,
    AREA_MAIN,
    BACKGROUND_AREAS,
    BACKGROUND_FITS,
    BLUR_MAX_PX,
    BLUR_MIN_PX,
    IMAGE_EXTS,
    LARGE_IMAGE_WARN_BYTES,
    MAX_NAME_LEN,
)
from .utils import clamp_blur_px, clamp_opacity, shorten

IMAGE_FILTER = f"Images ({' '.join(f'*{ext}' for ext in IMAGE_EXTS)})"

# Human nouns for the pick/confirm/clear dialogs, keyed by image slot.
_SLOT_NOUNS = {
    "background": "background image",
    "toolbar": "top toolbar image",
    "toolbar_bottom": "bottom toolbar image",
    "gear": "gear icon",
    "cover": "cover image",
}


_active_parent: Any = None


def _ui_parent():
    """Parent for dialogs: the active Theme Store window when set, else mw."""
    return _active_parent or mw


def redraw() -> None:
    """Refresh the current view without kicking the user out of it.

    Stays on overview/review (via reset) so card styling can be tuned
    in place; anything else falls back to the deck browser.
    """
    try:
        state = mw.state
    except (AttributeError, RuntimeError):
        state = ""
    if state in ("overview", "review"):
        try:
            mw.reset()
        except (AttributeError, RuntimeError):
            pass
        return
    try:
        mw.moveToState("deckBrowser")
    except (AttributeError, RuntimeError):
        pass
    try:
        mw.toolbar.draw()
    except (AttributeError, RuntimeError):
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


def _set_area_effect(theme_id: str, area: str, key: str, value) -> None:
    """Store one effect for one area; "main" keeps the legacy top-level key.

    Toolbar areas inherit anything they do not set themselves, so this
    only writes an override when the caller actually changes that area.
    """
    theme = library.get_theme(theme_id)
    if theme is None:
        return
    if area == AREA_MAIN:
        theme.settings[AREA_LEGACY_KEYS[key]] = value
    else:
        areas = theme.settings.get("areas")
        if not isinstance(areas, dict):
            areas = {}
            theme.settings["areas"] = areas
        blocks = areas.get(area)
        if not isinstance(blocks, dict):
            blocks = {}
            areas[area] = blocks
        blocks[key] = value
    library.save_theme(theme)
    if library.get_active_id() == theme_id:
        redraw()


def set_opacity(theme_id: str, value: float, area: str = AREA_MAIN) -> None:
    """Set a background opacity for one area. Redraws if it is active."""
    _set_area_effect(theme_id, area, "opacity", clamp_opacity(value))


def set_blur(theme_id: str, px: int, area: str = AREA_MAIN) -> None:
    """Set a blur radius (px) for one area. Redraws if it is active."""
    _set_area_effect(
        theme_id, area, "blur", clamp_blur_px(px, 0, BLUR_MIN_PX, BLUR_MAX_PX)
    )


def set_fit(theme_id: str, fit: str, area: str = AREA_MAIN) -> None:
    """Set the background-size fit for one area. Redraws if active."""
    _set_area_effect(
        theme_id, area, "fit", fit if fit in BACKGROUND_FITS else BACKGROUND_FITS[0]
    )


def set_background_fit(theme_id: str, fit: str) -> None:
    """Back-compat alias: set the main area's fit."""
    set_fit(theme_id, fit, AREA_MAIN)


def set_background_areas(theme_id: str, areas: str) -> None:
    """Set where the background shows (all webviews or main view only)."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return
    theme.settings["background_areas"] = (
        areas if areas in BACKGROUND_AREAS else "main"
    )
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


def add_theme_to(new_name: str):
    """Create a new (empty) theme with an already-collected name.

    The theme is NOT activated — the user adds a background inside it
    and applies it explicitly with the Apply button.
    """
    if not (new_name or "").strip():
        showInfo("Name cannot be empty", parent=_ui_parent())
        return None
    return library.create_theme(
        new_name, opacity=config_store.get_cfg().get("opacity", 1.0)
    )


def set_theme_background(theme_id: str):
    """Pick an image file and set it as the theme's background."""
    return _set_theme_image(theme_id, "background")


def set_theme_gear(theme_id: str):
    """Pick an image file and set it as the theme's deck-list gear icon."""
    return _set_theme_image(theme_id, "gear")


def set_theme_toolbar(theme_id: str):
    """Pick an image shown only on the top toolbar."""
    return _set_theme_image(theme_id, "toolbar")


def set_theme_toolbar_bottom(theme_id: str):
    """Pick an image shown only on the bottom toolbar."""
    return _set_theme_image(theme_id, "toolbar_bottom")


def _pick_image_file(caption: str) -> Path | None:
    """Ask for an image file. Returns None when the dialog is cancelled."""
    path, _ = QFileDialog.getOpenFileName(
        _ui_parent(),
        caption,
        str(Path.home()),
        IMAGE_FILTER,
    )
    if not path:
        return None
    return Path(path)


def _warn_if_large_image(path: Path) -> None:
    """Warn (but proceed) when a single image exceeds the soft size cap."""
    try:
        if path.stat().st_size <= LARGE_IMAGE_WARN_BYTES:
            return
        size_mb = path.stat().st_size / (1024 * 1024)
    except OSError:
        return
    showInfo(
        f"Large image ({size_mb:.1f} MB, over "
        f"{LARGE_IMAGE_WARN_BYTES // (1024 * 1024)} MB): "
        "kept as-is (no resize/convert). "
        "The theme file and exported .atheme will be large.",
        parent=_ui_parent(),
    )


def _set_theme_image(theme_id: str, slot: str, caption: str = ""):
    """Shared Set ... flow: pick -> warn -> store -> re-enable -> redraw."""
    if library.get_theme(theme_id) is None:
        return None
    noun = _SLOT_NOUNS.get(slot, "image")
    path = _pick_image_file(caption or f"Select a {noun}")
    if path is None:
        return None
    _warn_if_large_image(path)
    if library.set_slot_image(theme_id, slot, path) is None:
        return None
    # Picking a new image means "use this" — re-enable the slot.
    library.set_image_enabled(theme_id, slot, True)
    if library.get_active_id() == theme_id:
        redraw()
    return library.get_theme(theme_id)


def clear_theme_gear(theme_id: str):
    """Remove a theme's custom gear icon (deck list uses the default)."""
    return _clear_theme_image(theme_id, "gear")


def clear_theme_background(theme_id: str):
    """Remove a theme's background image (pages use the default)."""
    return _clear_theme_image(theme_id, "background")


def clear_theme_toolbar(theme_id: str):
    """Remove the top toolbar image (falls back to the background)."""
    return _clear_theme_image(theme_id, "toolbar")


def clear_theme_toolbar_bottom(theme_id: str):
    """Remove the bottom toolbar image (falls back to the background)."""
    return _clear_theme_image(theme_id, "toolbar_bottom")


def _clear_theme_image(theme_id: str, slot: str):
    """Shared Clear flow: confirm -> remove file -> redraw if active."""
    theme = library.get_theme(theme_id)
    if theme is None:
        return None
    label = shorten(theme.name, MAX_NAME_LEN)
    if not askUser(f"Remove {_SLOT_NOUNS[slot]} for '{label}'?", parent=_ui_parent()):
        return None
    if library.clear_slot(theme_id, slot) is None:
        return None
    if library.get_active_id() == theme_id:
        redraw()
    return library.get_theme(theme_id)


def set_image_enabled(theme_id: str, slot: str, enabled: bool) -> None:
    """Turn a theme's image slot on/off (redraws so pages pick it up)."""
    if library.get_theme(theme_id) is None or slot not in library.SLOT_DIRS:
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
    except (bundle_mod.BundleError, OSError) as exc:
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


def open_theme_folder(theme_id: str = "") -> None:
    """Open the selected theme's folder (library root when none selected)."""
    theme = library.get_theme(theme_id) if theme_id else None
    folder = theme.dir if theme is not None else library.LIBRARY_DIR
    folder.mkdir(parents=True, exist_ok=True)
    openFolder(str(folder))
