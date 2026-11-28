# Pure helpers — no Anki imports on purpose, so `tests/` can run
# with plain pytest and no Anki installed.

import os
import tempfile
from pathlib import Path


def clamp_opacity(value, default=1.0) -> float:
    """Coerce to float and clamp into 0.0–1.0. Falls back to `default`."""
    try:
        number = float(value)
    except OverflowError:
        # Huge ints overflow float(): clamp by sign instead of defaulting.
        try:
            return 1.0 if value > 0 else 0.0
        except TypeError:
            number = 1.0
            return max(0.0, min(1.0, number))
    except (TypeError, ValueError):
        try:
            number = float(default)
        except (TypeError, ValueError, OverflowError):
            number = 1.0
    return max(0.0, min(1.0, number))


def clamp_blur_px(value, default=0, lo=0, hi=20) -> int:
    """Coerce to int px and clamp into [lo, hi]. Falls back to `default`.

    Huge ints overflow float(): clamp by sign instead of defaulting.
    """
    try:
        number = int(float(value))
    except OverflowError:
        try:
            return hi if value > 0 else lo
        except TypeError:
            number = 0
            return max(lo, min(hi, number))
    except (TypeError, ValueError):
        try:
            number = int(float(default))
        except (TypeError, ValueError, OverflowError):
            number = 0
    return max(lo, min(hi, number))


def is_image_file(path: Path, exts: tuple[str, ...]) -> bool:
    return (
        path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in exts
    )


def is_safe_filename(value: object) -> bool:
    """Bare filename only — no subpaths, no absolutes, no backslashes (D-01).

    Single source for filename checks used by library and bundle path parts.
    """
    return (
        isinstance(value, str)
        and bool(value)
        and Path(value).name == value
        and "\\" not in value
    )


def is_safe_rel(rel: object) -> bool:
    """Bundle/export rel path: plain relative, no escapes, all parts safe (D-01)."""
    if (
        not isinstance(rel, str)
        or not rel
        or Path(rel).is_absolute()
        or rel.startswith("/")
    ):
        return False
    parts = Path(rel).parts
    if not parts or ".." in parts:
        return False
    return all(is_safe_filename(p) for p in parts)


def unique_dest_name(folder: Path, filename: str) -> str:
    """Return a non-colliding filename inside `folder`.

    Example: "bg.png" -> "bg (2).png" -> "bg (3).png" ...
    Pure string logic (only checks existence on disk), easy to unit test.
    """
    src = Path(filename)
    candidate = src.name
    i = 2
    while (folder / candidate).exists():
        candidate = f"{src.stem} ({i}){src.suffix.lower()}"
        i += 1
    return candidate


def shorten(text: str, limit: int) -> str:
    """Trim text to `limit` chars, ending with an ellipsis when cut.

    Used for dialogs/confirmations so a long theme name cannot make a
    message box wider than the screen.
    """
    text = str(text)
    if len(text) <= limit:
        return text
    if limit <= 0:
        return ""
    if limit == 1:
        return "\u2026"
    return text[: limit - 1].rstrip() + "\u2026"


def atomic_write_bytes(dest: Path, data: bytes) -> None:
    """Write bytes atomically (tmp in same dir + os.replace, R-01).

    Crash/power-loss mid-write leaves the original intact instead of
    a truncated file. Cleans the tmp file when replace fails.
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(dest.parent), prefix=dest.name + ".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_write_text(dest: Path, text: str, encoding: str = "utf-8") -> None:
    """Text variant of atomic_write_bytes (same guarantees)."""
    atomic_write_bytes(dest, text.encode(encoding))
