# Pure helpers — no Anki imports on purpose, so `tests/` can run
# with plain pytest and no Anki installed.

from pathlib import Path


def clamp_opacity(value, default=1.0) -> float:
    """Coerce to float and clamp into 0.0–1.0. Falls back to `default`."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        try:
            number = float(default)
        except (TypeError, ValueError):
            number = 1.0
    return max(0.0, min(1.0, number))


def clamp_blur_px(value, default=0, lo=0, hi=20) -> int:
    """Coerce to int px and clamp into [lo, hi]. Falls back to `default`."""
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        try:
            number = int(float(default))
        except (TypeError, ValueError):
            number = 0
    return max(lo, min(hi, number))


def is_image_file(path: Path, exts: tuple[str, ...]) -> bool:
    return (
        path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in exts
    )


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
