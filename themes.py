# Theme discovery + file management.
# Knows where theme images live and which one is active. No UI here.

from pathlib import Path

from . import config_store
from .const import IMAGE_EXTS, THEME_DIR
from .utils import is_image_file, unique_dest_name


def theme_files() -> list[Path]:
    if not THEME_DIR.is_dir():
        return []
    return sorted(
        (p for p in THEME_DIR.iterdir() if is_image_file(p, IMAGE_EXTS)),
        key=lambda p: p.name.lower(),
    )


def current_theme() -> str:
    name = (config_store.get_cfg().get("theme") or "").strip()
    return name if (THEME_DIR / name).is_file() else ""


def import_image(src: Path) -> Path:
    """Copy an outside image into themes/ with a collision-free name."""
    THEME_DIR.mkdir(parents=True, exist_ok=True)
    dest = THEME_DIR / unique_dest_name(THEME_DIR, src.name)
    dest.write_bytes(src.read_bytes())
    return dest


def ensure_dir() -> Path:
    THEME_DIR.mkdir(parents=True, exist_ok=True)
    return THEME_DIR


def delete_image(name: str) -> bool:
    """Remove a theme image file. Returns True if a file was removed."""
    if not name or Path(name).name != name:  # reject empty / path traversal
        return False
    path = THEME_DIR / name
    if not path.is_file():
        return False
    path.unlink()
    return True
