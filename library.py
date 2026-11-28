# Theme library — the Theme Store model.
#
# Layout (one folder per theme under user_files/, assets split by category):
#   user_files/library/<theme-id>/
#     theme.json        <- id/name/version/author + assets + settings
#     bg/             <- background images (day.jpg, night.jpg, ...)
#     gear/           <- gear icons
#     css/            <- custom stylesheets
#     preview/        <- cover shown in pickers
#
# Rules: code never writes outside user_files/ (except Anki's own config);
# unknown asset/setting keys are preserved, never dropped; deletes go
# to user_files/.trash/ first so they are recoverable.

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from . import config_store
from .const import (
    ADDON_DIR,
    AREA_LEGACY_KEYS,
    AREA_MAIN,
    AREA_SETTING_DEFAULTS,
    AREA_SLOTS,
    BACKGROUND_AREAS,
    BACKGROUND_FITS,
    BLUR_MAX_PX,
    BLUR_MIN_PX,
    IMAGE_EXTS,
    LEGACY_THEME_DIR,
    LIBRARY_DIR,
    MAX_NAME_LEN,
)
from .utils import (
    atomic_write_bytes,
    atomic_write_text,
    clamp_blur_px,
    clamp_opacity,
    is_image_file,
    is_safe_filename,
    unique_dest_name,
)

THEME_JSON = "theme.json"


def _trash_dir() -> Path:
    return LIBRARY_DIR.parent / ".trash"

# Slot -> category folder. A slot stores a FILENAME only (no paths):
# the folder is fixed by the slot, so manifests can't point anywhere else.
# New asset kinds add a new slot here; old versions ignore unknown slots.
SLOT_DIRS = {
    "background": "bg",
    "background_night": "bg",
    # Optional per-toolbar overrides: when set, that toolbar shows this
    # image instead of the main background.
    "toolbar": "bg",
    "toolbar_bottom": "bg",
    "gear": "gear",
    "css": "css",
    "cover": "preview",
}
IMAGE_SLOTS = tuple(slot for slot in SLOT_DIRS if slot != "css")
# Reserved for cover UI (NOTES.md): preview/ folder + cover slot exist,
# UI not built yet per instruction (no new feature). Kept + tested.
CATEGORY_COVER = SLOT_DIRS["cover"]
CSS_TARGETS = (
    "webview",
    "deckbrowser",
    "overview",
    "reviewer",
    "reviewer-bottom",
    "toolbar",
    "toolbar-bottom",
)
DEFAULT_SETTINGS = {
    "opacity": 1.0,
    "css_enabled": True,
    "blur": 0,
    "background_fit": "cover",
    "background_areas": "main",
    **{f"{slot}_enabled": True for slot in IMAGE_SLOTS},
}
KNOWN_SETTINGS = set(DEFAULT_SETTINGS) | {"areas"}


@dataclass
class Theme:
    """One installed theme package."""

    id: str
    name: str
    dir: Path
    assets: dict[str, Any] = field(default_factory=dict)
    settings: dict[str, Any] = field(default_factory=dict)
    version: str = "1.0"
    created_by: str = ""

    @property
    def background_rel(self) -> str:
        """Category-relative location, e.g. 'bg/day.jpg' (for URLs)."""
        return self.slot_rel("background")

    @property
    def gear_rel(self) -> str:
        """Category-relative location, e.g. 'gear/gears.png' (for URLs)."""
        return self.slot_rel("gear")

    @property
    def cover_rel(self) -> str:
        """Category-relative location, e.g. 'preview/cover.jpg' (for URLs).

        Reserved for cover UI (NOTES.md). No UI yet per instruction.
        """
        return self.slot_rel("cover")

    def asset_path(self, slot: str) -> Path | None:
        """Resolve a slot to a file, or None if missing/invalid.

        Only bare filenames are accepted — no subpaths, no escapes.
        Unknown slots return None (forward compatibility).
        """
        category = SLOT_DIRS.get(slot)
        filename = self.assets.get(slot, "")
        if not category or not isinstance(filename, str) or not is_safe_filename(filename):
            return None
        path = self.dir / category / filename
        return path if path.is_file() else None

    @property
    def background_path(self) -> Path | None:
        return self.asset_path("background")

    @property
    def gear_path(self) -> Path | None:
        """Custom deck-list gear icon, or None (optional slot)."""
        return self.asset_path("gear")

    @property
    def cover_path(self) -> Path | None:
        """Custom cover art for pickers, or None (optional slot)."""
        return self.asset_path("cover")

    @property
    def display_image_path(self) -> Path | None:
        """Best thumbnail for lists/previews: cover wins, then background."""
        return self.cover_path or self.background_path

    @property
    def opacity(self) -> float:
        return self.area_opacity(AREA_MAIN)

    @property
    def blur(self) -> int:
        """Background blur radius in px (filter: blur)."""
        return self.area_blur(AREA_MAIN)

    @property
    def background_fit(self) -> str:
        """CSS background-size for the image (cover/contain/fill)."""
        return self.area_fit(AREA_MAIN)

    @property
    def background_areas(self) -> str:
        """Where the image shows: every webview ("all") or main view only."""
        areas = str(self.settings.get("background_areas", "main"))
        return areas if areas in BACKGROUND_AREAS else "main"

    # -- per-area settings (NOTES) ---------------------------------
    # Each area inherits any effect it does not set itself from "main",
    # which in turn falls back to the legacy top-level keys.

    def area_block(self, area: str) -> dict[str, Any]:
        """Per-area override dict (never shared/mutated by callers)."""
        areas = self.settings.get("areas")
        if not isinstance(areas, dict):
            return {}
        block = areas.get(area)
        return block if isinstance(block, dict) else {}

    def area_setting(self, area: str, key: str) -> Any:
        """Resolve one effect: own value -> main override -> legacy -> default."""
        if key not in AREA_SETTING_DEFAULTS:
            raise KeyError(f"Unknown area effect: {key}")
        blocks = [self.area_block(area)]
        if area != AREA_MAIN:
            # An explicit main-area override wins over the legacy keys.
            blocks.append(self.area_block(AREA_MAIN))
        for block in blocks:
            if key in block:
                return block[key]
        value = self.settings.get(AREA_LEGACY_KEYS.get(key, key), None)
        return AREA_SETTING_DEFAULTS[key] if value is None else value

    def area_opacity(self, area: str | None = None) -> float:
        return clamp_opacity(self.area_setting(area or AREA_MAIN, "opacity"))

    def area_blur(self, area: str | None = None) -> int:
        return clamp_blur_px(
            self.area_setting(area or AREA_MAIN, "blur"),
            0,
            BLUR_MIN_PX,
            BLUR_MAX_PX,
        )

    def area_fit(self, area: str | None = None) -> str:
        fit = str(self.area_setting(area or AREA_MAIN, "fit"))
        return fit if fit in BACKGROUND_FITS else BACKGROUND_FITS[0]

    def slot_rel(self, slot: str) -> str:
        """Category-relative location for any image slot ('' when unset)."""
        category = SLOT_DIRS.get(slot)
        name = self.assets.get(slot, "")
        if category is None or not isinstance(name, str) or not is_safe_filename(name):
            return ""
        return f"{category}/{name}"

    def area_rel(self, area: str) -> str:
        """Category-relative image set for an area itself ('' when none)."""
        return self.slot_rel(AREA_SLOTS.get(area, ""))

    def area_enabled(self, area: str) -> bool:
        """Whether this area shows its own image (on by default)."""
        return self.slot_enabled(AREA_SLOTS.get(area, ""))

    def slot_enabled(self, slot: str) -> bool:
        """Per-slot on/off flag, on by default."""
        return bool(self.settings.get(f"{slot}_enabled", True))

    @property
    def background_enabled(self) -> bool:
        """Whether the background image is applied (default on)."""
        return self.slot_enabled("background")

    @property
    def gear_enabled(self) -> bool:
        """Whether the custom gear icon is applied (default on)."""
        return self.slot_enabled("gear")


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9-_]+", "-", name.lower()).strip("-")
    return slug or "theme"


def clean_name(name: str, fallback: str = "Untitled Theme") -> str:
    """Trim a display name and cap it at MAX_NAME_LEN."""
    text = (name or "").strip()
    return (text or fallback)[:MAX_NAME_LEN].rstrip()


def _unique_id(base: str) -> str:
    candidate = base
    i = 2
    while (LIBRARY_DIR / candidate).exists():
        candidate = f"{base}-{i}"
        i += 1
    return candidate


def _safe_id(theme_id: str) -> bool:
    """Theme ids are folder names: bare names only (defense-in-depth, S-01).

    Callers today pass ids from the list (safe), but config is user-editable
    so get_theme/delete_theme must never escape LIBRARY_DIR.
    Keeps cover API (cover_rel) untouched.
    """
    return is_safe_filename(theme_id)


def _read_theme(folder: Path) -> Theme | None:
    manifest = folder / THEME_JSON
    if not manifest.is_file():
        return None
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        # ValueError covers JSONDecodeError + UnicodeDecodeError (bad bytes).
        return None
    assets = data.get("assets", {})
    if not isinstance(assets, dict):
        return None
    # Image slots are optional (a theme can be styles-only). Every present
    # slot must be a bare filename; background must also exist on disk.
    for slot in IMAGE_SLOTS:
        value = assets.get(slot, "")
        if not value:
            continue
        if not isinstance(value, str) or not is_safe_filename(value):
            return None
        if slot == "background" and not (folder / SLOT_DIRS["background"] / value).is_file():
            return None
    css = assets.get("css", [])
    if not isinstance(css, list) or any(
        not isinstance(name, str)
        or not is_safe_filename(name)
        or Path(name).suffix.lower() != ".css"
        for name in css
    ):
        return None
    settings = data.get("settings", {})
    version = data.get("version", "1.0")
    created_by = data.get("created_by", "")
    theme_id = data.get("id", folder.name)
    theme_name = data.get("name", folder.name)
    return Theme(
        id=theme_id if isinstance(theme_id, str) and theme_id else folder.name,
        name=theme_name if isinstance(theme_name, str) and theme_name else folder.name,
        dir=folder,
        assets=assets,
        settings=settings if isinstance(settings, dict) else {},
        version=str(version) if isinstance(version, str) and version else "1.0",
        created_by=str(created_by) if isinstance(created_by, str) else "",
    )


def save_theme(theme: Theme) -> None:
    theme.dir.mkdir(parents=True, exist_ok=True)
    data = {
        "id": theme.id,
        "name": theme.name,
        "version": theme.version or "1.0",
        "created_by": theme.created_by,
        "format_version": 1,
        "assets": theme.assets,
        "settings": theme.settings,
    }
    atomic_write_text(
        theme.dir / THEME_JSON,
        json.dumps(data, indent=2, ensure_ascii=False),
    )


def list_themes() -> list[Theme]:
    if not LIBRARY_DIR.is_dir():
        return []
    themes = []
    for folder in sorted(LIBRARY_DIR.iterdir(), key=lambda p: p.name.lower()):
        if folder.is_dir() and not folder.name.startswith("."):
            theme = _read_theme(folder)
            if theme is not None:
                themes.append(theme)
    return sorted(themes, key=lambda t: t.name.lower())


def get_theme(theme_id: str) -> Theme | None:
    if not _safe_id(theme_id):
        return None
    return _read_theme(LIBRARY_DIR / theme_id)


def rename_theme(theme_id: str, new_name: str) -> Theme | None:
    """Rename a theme (display name only — the id stays stable)."""
    theme = get_theme(theme_id)
    text = (new_name or "").strip()
    if theme is None or not text:
        return None
    theme.name = clean_name(text, fallback="")
    save_theme(theme)
    return theme


def _unique_display_name(base: str) -> str:
    """Return a display name no installed theme is using yet (len-capped)."""
    base = clean_name(base)
    names = {t.name for t in list_themes()}
    candidate = base
    i = 2
    while candidate in names:
        suffix = f" {i}"
        candidate = base[: max(0, MAX_NAME_LEN - len(suffix))].rstrip() + suffix
        i += 1
    return candidate


def _clone_ignore(path: str, names: list[str]) -> list[str]:
    """Skip hidden entries and symlinks (same guards as export, S-02)."""
    return [n for n in names if n.startswith(".") or (Path(path) / n).is_symlink()]


def clone_theme(theme_id: str, name: str | None = None) -> Theme | None:
    """Duplicate a theme package under a fresh id ("<name> copy").

    Copies the whole folder (background, CSS, future slots) and rewrites
    only id/name in the manifest, so unknown keys stay intact.
    The clone is NOT activated. Never overwrites: ids/names are uniquified.
    Pass `name` to suggest the display name (blank returns None).
    """
    theme = get_theme(theme_id)
    if theme is None:
        return None
    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    new_id = _unique_id(f"{slugify(theme.name)}-copy")
    if name is None:
        new_name = _unique_display_name(f"{theme.name} copy")
    else:
        text = (name or "").strip()
        if not text:
            return None
        new_name = _unique_display_name(text)
    folder = LIBRARY_DIR / new_id
    try:
        shutil.copytree(theme.dir, folder, ignore=_clone_ignore)
    except OSError:
        shutil.rmtree(folder, ignore_errors=True)
        return None
    manifest = folder / THEME_JSON
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    data.update({"id": new_id, "name": new_name})
    try:
        atomic_write_text(
            manifest, json.dumps(data, indent=2, ensure_ascii=False)
        )
    except OSError:
        shutil.rmtree(folder, ignore_errors=True)
        return None
    return get_theme(new_id)


def get_active_id() -> str:
    value = config_store.get_cfg().get("active_theme") or ""
    return value.strip() if isinstance(value, str) else ""


def set_active_id(theme_id: str) -> None:
    config_store.set_cfg(active_theme=theme_id)


_active_cache: Theme | None = None
_active_cache_key: tuple | None = None


def get_active() -> Theme | None:
    """Active theme, cached by id + manifest mtime (hot path for inject_css).

    The key misses whenever the selection changes or the file is rewritten.
    """
    active_id = get_active_id()
    if not active_id:
        return None
    try:
        mtime = (LIBRARY_DIR / active_id / THEME_JSON).stat().st_mtime_ns
    except OSError:
        mtime = -1
    key = (str(LIBRARY_DIR), active_id, mtime)
    global _active_cache, _active_cache_key
    if _active_cache is not None and _active_cache_key == key:
        return _active_cache
    theme = get_theme(active_id)
    _active_cache = theme
    _active_cache_key = key
    return theme


def create_theme(name: str, opacity: float = 1.0) -> Theme:
    """Create an empty theme package (no background yet)."""
    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    stem = clean_name(name)
    theme_id = _unique_id(slugify(stem))
    folder = LIBRARY_DIR / theme_id
    folder.mkdir(parents=True, exist_ok=True)
    theme = Theme(
        id=theme_id,
        name=stem,
        dir=folder,
        assets={},
        settings={"opacity": clamp_opacity(opacity)},
    )
    save_theme(theme)
    return theme


def create_theme_from_image(
    src: Path, name: str | None = None, opacity: float = 1.0
) -> Theme:
    """Copy an outside image in as a new theme package (asset -> bg/)."""
    stem = Path(name).stem if name else src.stem
    theme = create_theme(stem, opacity=opacity)
    return set_background(theme.id, src) or theme


def set_background(theme_id: str, src: Path) -> Theme | None:
    """Copy an image into a theme's bg/ and select it (replaces the old one)."""
    return set_slot_image(theme_id, "background", src)


def set_gear(theme_id: str, src: Path) -> Theme | None:
    """Copy an image into a theme's gear/ and select it (replaces old)."""
    return set_slot_image(theme_id, "gear", src)


def set_cover(theme_id: str, src: Path) -> Theme | None:
    """Copy an image into a theme's preview/ and select it (replaces old)."""
    return set_slot_image(theme_id, "cover", src)


def set_toolbar(theme_id: str, src: Path) -> Theme | None:
    """Copy an image in as the top toolbar's own background."""
    return set_slot_image(theme_id, "toolbar", src)


def set_toolbar_bottom(theme_id: str, src: Path) -> Theme | None:
    """Copy an image in as the bottom toolbar's own background."""
    return set_slot_image(theme_id, "toolbar_bottom", src)


def set_slot_image(theme_id: str, slot: str, src: Path) -> Theme | None:
    """Copy an outside image into a theme slot (filename-only, like bg/)."""
    category = SLOT_DIRS.get(slot)
    if category is None:
        return None
    theme = get_theme(theme_id)
    if theme is None or not src.is_file():
        return None
    if not is_image_file(src, IMAGE_EXTS):
        return None
    target_dir = theme.dir / category
    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / unique_dest_name(target_dir, src.name)
    atomic_write_bytes(dest, src.read_bytes())
    old = theme.assets.get(slot)
    theme.assets[slot] = dest.name
    save_theme(theme)
    if old and old != dest.name:
        try:
            (target_dir / old).unlink()
        except OSError:
            pass
    return get_theme(theme_id)


def clear_gear(theme_id: str) -> Theme | None:
    """Remove a theme's custom gear icon (deck list falls back to default)."""
    return clear_slot(theme_id, "gear")


def clear_background(theme_id: str) -> Theme | None:
    """Remove a theme's background image (pages fall back to default)."""
    return clear_slot(theme_id, "background")


def clear_cover(theme_id: str) -> Theme | None:
    """Remove a theme's cover art (pickers fall back to background)."""
    return clear_slot(theme_id, "cover")


def clear_toolbar(theme_id: str) -> Theme | None:
    """Remove the top toolbar's own image (falls back to the theme background)."""
    return clear_slot(theme_id, "toolbar")


def clear_slot(theme_id: str, slot: str) -> Theme | None:
    """Remove the file behind a slot and unset it. Unknown slot -> None."""
    category = SLOT_DIRS.get(slot)
    theme = get_theme(theme_id)
    if theme is None or category is None:
        return None
    current = theme.assets.get(slot)
    if not current:
        return theme
    try:
        (theme.dir / category / str(current)).unlink(missing_ok=True)
    except OSError:
        pass
    theme.assets.pop(slot, None)
    save_theme(theme)
    return get_theme(theme_id)


def delete_theme(theme_id: str) -> bool:
    """Move a theme package to .trash/ (recoverable). Clears active select."""
    if not _safe_id(theme_id):
        return False
    folder = LIBRARY_DIR / theme_id
    if not folder.is_dir():
        return False
    trash = _trash_dir()
    trash.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = trash / f"{theme_id}-{stamp}"
    i = 2
    while target.exists():
        target = trash / f"{theme_id}-{stamp}-{i}"
        i += 1
    shutil.move(str(folder), str(target))
    try:
        # Stamp deletion time: rename() keeps the old mtime, which would
        # make a just-deleted theme look old to prune_trash().
        os.utime(target, None)
    except OSError:
        pass
    if get_active_id() == theme_id:
        set_active_id("")
    return True


def _remove_entry(path: Path) -> bool:
    """Remove one file or directory tree; returns True on success."""
    try:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    except OSError:
        return False
    return True


def empty_trash() -> int:
    """Permanently remove trashed themes. Returns the count removed."""
    trash = _trash_dir()
    if not trash.is_dir():
        return 0
    return sum(1 for child in trash.iterdir() if _remove_entry(child))


def prune_trash(max_age_days: int = 30) -> int:
    """Delete trashed themes older than `max_age_days`. Returns count removed.

    Runs at startup so .trash/ (recoverable deletes) cannot grow forever.
    Uses file mtime, so it works regardless of the timestamped folder names.
    """
    from datetime import timedelta

    trash = _trash_dir()
    if not trash.is_dir():
        return 0
    cutoff = datetime.now() - timedelta(days=max_age_days)
    removed = 0
    for child in trash.iterdir():
        try:
            mtime = datetime.fromtimestamp(child.stat().st_mtime)
        except OSError:
            continue
        if mtime < cutoff and _remove_entry(child):
            removed += 1
    return removed


CSS_STARTER = "/* Custom CSS for the '{target}' page — saved with this theme.\n   Anything written here loads after Anki's own stylesheet. */\n"


def css_files(theme: Theme) -> list[str]:
    """Custom CSS filenames declared by the theme that exist on disk."""
    declared = theme.assets.get("css", [])
    if not isinstance(declared, list):
        return []
    out = []
    for name in declared:
        if (
            is_safe_filename(str(name))
            and Path(name).suffix.lower() == ".css"
            and (theme.dir / SLOT_DIRS["css"] / name).is_file()
        ):
            out.append(name)
    return out


def css_path(theme: Theme, filename: str) -> Path | None:
    """Resolve a theme CSS file, or None if invalid/missing."""
    if not is_safe_filename(filename) or Path(filename).suffix.lower() != ".css":
        return None
    path = theme.dir / SLOT_DIRS["css"] / filename
    return path if path.is_file() else None


def css_dir(theme_id: str) -> Path | None:
    """Ensure + return a theme's css/ folder (for Open Folder)."""
    theme = get_theme(theme_id)
    if theme is None:
        return None
    d = theme.dir / SLOT_DIRS["css"]
    d.mkdir(parents=True, exist_ok=True)
    return d


def reset_css_file(theme_id: str, filename: str) -> bool:
    """Rewrite one custom CSS file with the starter template.

    Returns False when the theme/file does not exist.
    """
    theme = get_theme(theme_id)
    if theme is None or not is_safe_filename(filename):
        return False
    path = theme.dir / SLOT_DIRS["css"] / filename
    if not path.is_file():
        return False
    try:
        atomic_write_text(path, CSS_STARTER.format(target=Path(filename).stem))
    except OSError:
        return False
    return True


def add_css_file(theme_id: str, target: str) -> Path | None:
    """Create css/<target>.css with a starter template (if missing) and
    register it in theme.json. Returns the file path."""
    theme = get_theme(theme_id)
    if theme is None or target not in CSS_TARGETS:
        return None
    css_folder = theme.dir / SLOT_DIRS["css"]
    css_folder.mkdir(parents=True, exist_ok=True)
    dest = css_folder / f"{target}.css"
    if not dest.is_file():
        atomic_write_text(dest, CSS_STARTER.format(target=target))
    declared = theme.assets.get("css", [])
    if not isinstance(declared, list):
        declared = []
    if dest.name not in declared:
        theme.assets["css"] = [*declared, dest.name]
        save_theme(theme)
    return dest


def remove_css_file(theme_id: str, filename: str) -> bool:
    """Delete a custom CSS file and unregister it. Returns True if removed."""
    theme = get_theme(theme_id)
    if theme is None or not is_safe_filename(filename):
        return False
    path = theme.dir / SLOT_DIRS["css"] / filename
    if not path.is_file():
        return False
    try:
        path.unlink()
    except OSError:
        return False
    declared = theme.assets.get("css", [])
    if isinstance(declared, list) and filename in declared:
        theme.assets["css"] = [n for n in declared if n != filename]
        save_theme(theme)
    return True


def css_enabled(theme: Theme) -> bool:
    return bool(theme.settings.get("css_enabled", True))


def _set_setting(theme_id: str, key: str, value) -> None:
    theme = get_theme(theme_id)
    if theme is None:
        return
    theme.settings[key] = value
    save_theme(theme)


def set_image_enabled(theme_id: str, slot: str, enabled: bool) -> None:
    """Turn a theme's image slot on/off (redraw is the caller's job)."""
    if slot not in SLOT_DIRS:
        return
    _set_setting(theme_id, f"{slot}_enabled", bool(enabled))


def set_css_enabled(theme_id: str, enabled: bool) -> None:
    _set_setting(theme_id, "css_enabled", bool(enabled))


def _migrate_to_user_files() -> list[str]:
    """Move pre-AnkiWeb user data (library/, .trash/) under user_files/.

    Anki deletes everything in the add-on folder on update except
    user_files/ (and meta.json). Idempotent: only moves when the target
    does not exist yet, so it never overwrites newer data.
    """
    moved = []
    for old, new in (
        (ADDON_DIR / "library", LIBRARY_DIR),
        (ADDON_DIR / ".trash", _trash_dir()),
    ):
        try:
            if old.is_dir() and not new.exists():
                new.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(old), str(new))
                moved.append(old.name)
        except OSError:
            pass
    return moved


def migrate_legacy() -> list[str]:
    """Convert v0.1 flat themes/*.image files into library packages.

    Idempotent: images already migrated (matched by filename) are skipped.
    Returns the ids of newly created themes.
    """
    if not LEGACY_THEME_DIR.is_dir():
        return []
    images = sorted(
        (p for p in LEGACY_THEME_DIR.iterdir() if is_image_file(p, IMAGE_EXTS)),
        key=lambda p: p.name.lower(),
    )
    if not images:
        return []
    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    known_files = set()
    for theme in list_themes():
        known_files.add(Path(theme.background_rel).name)
    legacy_opacity = config_store.get_cfg().get("opacity", 1.0)
    legacy_active = (config_store.get_cfg().get("theme") or "").strip()
    created: list[str] = []
    for src in images:
        if src.name in known_files:
            continue
        theme = create_theme_from_image(src, opacity=legacy_opacity)
        known_files.add(src.name)
        created.append(theme.id)
        if src.name == legacy_active:
            set_active_id(theme.id)
    return created


def ensure_migrated() -> None:
    """Run once at startup; safe to call every time."""
    try:
        _migrate_to_user_files()
        migrate_legacy()
        prune_trash()
    except OSError:
        # Intentional: migration must never break Anki startup (user data
        # stays as-is and will be retried next launch). No log channel here.
        pass
