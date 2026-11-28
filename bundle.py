# Theme bundles — export/import a theme as one `.atheme` file (a zip).
#
# Bundle layout:
#   <name>.atheme
#     manifest.json          <- format marker + per-theme data + checksums
#     <asset paths...>       <- e.g. bg/day.jpg, gear/gear.png
#
# Compatibility rules:
# - Readers ignore unknown fields (new bundles open in old add-ons).
# - MIGRATIONS upgrades old theme dicts step by step; gaps import best-effort.
# - Unknown settings/asset keys are PRESERVED in theme.json but reported as
#   ignored ("stored but not used by this version").
# - Imports are non-destructive: same id + same content -> skipped as
#   duplicate; otherwise installed under a fresh unique id.

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import zipfile
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import library
from .const import addon_version
from .utils import atomic_write_bytes, is_safe_filename, is_safe_rel

FORMAT = "theme-store-bundle"
FORMAT_VERSION = 1
BUNDLE_EXT = ".atheme"
MANIFEST_NAME = "manifest.json"

# Zip-bomb guards.
MAX_TOTAL_BYTES = 200 * 1024 * 1024
MAX_FILES = 500

# Slots/settings this version understands. Anything else is preserved in
# theme.json but reported as ignored.
KNOWN_SETTINGS = library.KNOWN_SETTINGS
KNOWN_SLOTS = set(library.SLOT_DIRS)


class BundleError(Exception):
    """Fatal bundle problem (not a zip, no manifest, failed guards)."""


@dataclass
class ImportReport:
    imported: list[str] = field(default_factory=list)  # new theme ids
    skipped: list[tuple[str, str]] = field(default_factory=list)  # (label, reason)
    ignored: list[str] = field(default_factory=list)  # stored but unused keys
    warnings: list[str] = field(default_factory=list)


MIGRATIONS: dict[int, Callable[[dict], dict]] = {}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _migrate_theme_data(data: dict, from_version: int) -> tuple[dict, list[str]]:
    notes: list[str] = []
    version = from_version
    while version < FORMAT_VERSION:
        step = MIGRATIONS.get(version)
        if step is None:
            notes.append(
                f"No migration v{version}->v{version + 1}; imported best-effort"
            )
            break
        data = step(data)
        version += 1
    return data, notes


def _export_candidates(theme: library.Theme) -> list[tuple[Path, str]]:
    """Files to pack: skip hidden/symlink/escapes/manifest (S-02)."""
    base = theme.dir.resolve()
    out: list[tuple[Path, str]] = []
    for path in sorted(theme.dir.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.name == library.THEME_JSON:
            continue
        try:
            if not path.resolve().is_relative_to(base):
                continue  # symlink dir escape
        except OSError:
            continue
        rel = path.relative_to(theme.dir).as_posix()
        if any(part.startswith(".") for part in Path(rel).parts):
            continue  # skip hidden files
        out.append((path, rel))
    return out


def _write_export_zip(staging: Path, dest: Path) -> None:
    """Zip staging dir to dest."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(staging.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(staging).as_posix())


def export_theme(theme_id: str, dest: Path) -> Path:
    """Pack one installed theme into a .atheme bundle."""
    theme = library.get_theme(theme_id)
    if theme is None:
        raise BundleError(f"Unknown theme: {theme_id!r}")
    if dest.suffix != BUNDLE_EXT:
        dest = dest.with_suffix(BUNDLE_EXT)

    files: dict[str, str] = {}
    with tempfile.TemporaryDirectory(prefix="stheme-export-") as tmp:
        staging = Path(tmp)
        for path, rel in _export_candidates(theme):
            target = staging / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            data = path.read_bytes()
            target.write_bytes(data)
            files[rel] = _sha256_bytes(data)
        manifest = {
            "format": FORMAT,
            "format_version": FORMAT_VERSION,
            "created_by": f"theme-store {addon_version()}",
            "created_at": _utcnow(),
            "themes": [
                {
                    "id": theme.id,
                    "name": theme.name,
                    "version": theme.version,
                    "created_by": theme.created_by
                    or f"theme-store {addon_version()}",
                    "assets": theme.assets,
                    "settings": theme.settings,
                    "files": files,
                }
            ],
        }
        (staging / MANIFEST_NAME).write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        _write_export_zip(staging, dest)
    return dest


def _read_manifest(zf: zipfile.ZipFile) -> dict:
    try:
        raw = zf.read(MANIFEST_NAME)
    except KeyError:
        raise BundleError("Bundle has no manifest.json")
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BundleError(f"Bundle manifest is not valid JSON: {exc}")
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT:
        raise BundleError("Not a theme-store bundle")
    return manifest


def _is_symlink_info(info: zipfile.ZipInfo) -> bool:
    """True when a zip entry is a symlink (not a regular file/dir)."""
    return ((info.external_attr >> 16) & 0o170000) == 0o120000


def _read_payloads(
    zf: zipfile.ZipFile, infos: list[zipfile.ZipInfo], staging: Path
) -> tuple[dict[str, str], set[str]]:
    """Stream entry bytes into `staging`, hashing on the fly (S-02).

    Returns {rel: sha256} plus skipped symlink names. Unsafe rels never
    touch disk (reported later by _collect_staged_files). Raises on oversize.
    """
    hashes: dict[str, str] = {}
    symlink_names = {i.filename for i in infos if _is_symlink_info(i)}
    total = 0
    for info in infos:
        if info.is_dir() or info.filename in symlink_names:
            continue
        if not is_safe_rel(info.filename):
            continue
        digest = hashlib.sha256()
        target = staging / info.filename
        target.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(info, "r") as src, open(target, "wb") as dst:
            while True:
                chunk = src.read(1024 * 64)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_TOTAL_BYTES:
                    raise BundleError("Bundle is too large (decompressed)")
                digest.update(chunk)
                dst.write(chunk)
        hashes[info.filename] = digest.hexdigest()
    return hashes, symlink_names


def import_bundle(zip_path: Path) -> ImportReport:
    """Install themes from a bundle.

    Never overwrites: identical content is skipped, anything else installs
    under a fresh id — even when a stray folder already uses the name.
    """
    report = ImportReport()
    try:
        zf = zipfile.ZipFile(zip_path)
    except (zipfile.BadZipFile, OSError) as exc:
        raise BundleError(f"Cannot open bundle: {exc}")
    try:
        with zf:
            infos = zf.infolist()
            if len(infos) > MAX_FILES:
                raise BundleError(f"Bundle has too many files ({len(infos)})")
            if sum(i.file_size for i in infos) > MAX_TOTAL_BYTES:
                raise BundleError("Bundle is too large")
            manifest = _read_manifest(zf)
            try:
                bundle_version = int(manifest.get("format_version", 1))
            except (TypeError, ValueError):
                raise BundleError("Bundle has an invalid format_version")
            if bundle_version > FORMAT_VERSION:
                report.warnings.append(
                    f"Bundle is format v{bundle_version} (this add-on reads "
                    f"v{FORMAT_VERSION}); unknown fields will be kept but ignored"
                )
            entries = manifest.get("themes", [])
            if not isinstance(entries, list):
                raise BundleError("Bundle manifest 'themes' is not a list")
            # Single I/O boundary: any zip/decompression failure below becomes
            # BundleError (R1-P0-3), never an uncaught BadZipFile/zlib/EOFError.
            with tempfile.TemporaryDirectory(prefix="stheme-import-") as tmp:
                staging = Path(tmp)
                hashes, symlink_names = _read_payloads(zf, infos, staging)
                for entry in entries:
                    _import_entry(
                        entry, bundle_version, staging, hashes, report,
                        symlink_names,
                    )
    except BundleError:
        raise
    except (zipfile.BadZipFile, OSError, EOFError, zlib.error) as exc:
        raise BundleError(f"Cannot read bundle: {exc}")
    return report


def _import_entry(
    entry: Any,
    bundle_version: int,
    staging: Path,
    hashes: dict[str, str],
    report: ImportReport,
    symlink_names: set[str] | None = None,
) -> None:
    if not isinstance(entry, dict):
        report.skipped.append(("(invalid entry)", "not an object"))
        return
    label = str(entry.get("name") or entry.get("id") or "(unnamed)")
    data, notes = _migrate_theme_data(dict(entry), bundle_version)
    report.warnings.extend(f"{label}: {note}" for note in notes)

    assets = data.get("assets", {})
    settings = data.get("settings", {})
    if not isinstance(assets, dict) or not isinstance(settings, dict):
        report.skipped.append((label, "assets/settings are not objects"))
        return
    files = data.get("files", {})
    if not isinstance(files, dict) or not files:
        report.skipped.append((label, "no files listed"))
        return

    staged = _collect_staged_files(
        label, files, staging, hashes, report, symlink_names
    )
    if staged is None:
        return
    if not _require_declared_files(label, assets, staged, report):
        return
    target_id = _resolve_target_id(label, data, staged, report)
    if target_id is None:
        return  # already installed; skip recorded
    _install_staged_theme(target_id, label, data, assets, settings, staged, report)


def _collect_staged_files(
    label: str,
    files: dict,
    staging: Path,
    hashes: dict[str, str],
    report: ImportReport,
    symlink_names: set[str] | None = None,
) -> dict[str, Path] | None:
    """Verify checksums first; touch the library only when valid."""
    staged: dict[str, Path] = {}
    symlinks = symlink_names or set()
    for rel, expected_sha in files.items():
        if not is_safe_rel(rel):
            report.skipped.append((label, f"unsafe path rejected: {rel}"))
            return None
        if rel in symlinks:
            report.skipped.append((label, f"symlink rejected: {rel}"))
            return None
        if hashes.get(rel) is None:
            report.skipped.append((label, f"missing file: {rel}"))
            return None
        if hashes[rel] != expected_sha:
            report.skipped.append((label, f"checksum mismatch: {rel}"))
            return None
        staged[rel] = staging / rel
    return staged


def _require_declared_files(
    label: str, assets: dict, staged: dict[str, Path], report: ImportReport
) -> bool:
    """Every file a slot declares must be inside the bundle. True when valid."""
    css = assets.get("css", [])
    if not isinstance(css, list) or any(
        not isinstance(name, str)
        or Path(name).name != name
        or Path(name).suffix.lower() != ".css"
        for name in css
    ):
        report.skipped.append((label, "css slot is not a list of css files"))
        return False
    for name in css:
        if f"css/{name}" not in staged:
            report.skipped.append((label, f"css file not in bundle: {name}"))
            return False
    # Background is optional (CSS-only / gear-only themes exist). When a
    # file-backed slot is declared, its file must be inside the bundle.
    for slot in library.IMAGE_SLOTS:
        filename = assets.get(slot, "")
        if not isinstance(filename, str):
            report.skipped.append((label, f"{slot} slot is not a string"))
            return False
        if not filename:
            continue
        if not is_safe_filename(filename):
            report.skipped.append((label, f"{slot} file is not a bare filename"))
            return False
        category = library.SLOT_DIRS.get(slot)
        if category is None:
            continue
        if f"{category}/{filename}" not in staged:
            report.skipped.append((label, f"{slot} file not in bundle"))
            return False
    return True


def _resolve_target_id(
    label: str,
    data: dict,
    staged: dict[str, Path],
    report: ImportReport,
) -> str | None:
    """Pick a fresh id for install, or None when already installed.

    Never overwrites: identical content is skipped, anything else installs
    under a fresh unique id — and a newer incoming theme version is reported
    (not applied over the old). Stray folders never get merged into either.
    """
    raw_id = str(data.get("id") or data.get("name") or "theme")
    wanted_id = library.slugify(raw_id)
    incoming_version = _entry_version(data)
    existing = library.get_theme(wanted_id)
    if existing is None:
        if (library.LIBRARY_DIR / wanted_id).exists():
            return library._unique_id(wanted_id)
        return wanted_id
    if _same_theme_content(existing, data.get("settings", {}), staged):
        report.skipped.append((label, "already installed"))
        return None
    if _parse_version(incoming_version) > _parse_version(existing.version):
        report.warnings.append(
            f"{label}: bundle has newer version {incoming_version} "
            f"(installed: {existing.version}); installed as a separate copy"
        )
    return library._unique_id(wanted_id)


def _entry_version(data: dict) -> str:
    version = data.get("version", "1.0")
    return str(version) if isinstance(version, str) else "1.0"


def _same_theme_content(
    existing, settings: object, staged: dict[str, Path]
) -> bool:
    """True when an installed theme already holds exactly this content.

    Compares every file plus settings — a theme that only differs in CSS,
    gear icon, or opacity is NOT the same and must install as a new copy.
    """
    try:
        return _same_files(existing.dir, staged) and existing.settings == settings
    except OSError:
        return False


def _install_staged_theme(
    wanted_id: str,
    label: str,
    data: dict,
    assets: dict,
    settings: dict,
    staged: dict[str, Path],
    report: ImportReport,
) -> None:
    """Write verified files under a fresh id and register the theme."""
    folder = library.LIBRARY_DIR / wanted_id
    folder.mkdir(parents=True, exist_ok=True)
    try:
        for rel, src in staged.items():
            target = folder / rel
            # Peak memory is one file, not the whole bundle.
            atomic_write_bytes(target, src.read_bytes())
    except OSError as exc:
        shutil.rmtree(folder, ignore_errors=True)
        report.skipped.append((label, f"cannot write files: {exc}"))
        return

    incoming_created = data.get("created_by", "")
    theme = library.Theme(
        id=wanted_id,
        name=library.clean_name(str(data.get("name") or wanted_id)),
        dir=folder,
        assets=assets,
        settings=settings,
        version=_entry_version(data) or "1.0",
        created_by=str(incoming_created)
        if isinstance(incoming_created, str)
        else "",
    )
    library.save_theme(theme)
    report.imported.append(wanted_id)

    for key in settings:
        if key not in KNOWN_SETTINGS:
            report.ignored.append(f"settings.{key} (theme {wanted_id})")
    for slot in assets:
        if slot not in KNOWN_SLOTS:
            report.ignored.append(f"assets.{slot} (theme {wanted_id})")


def _parse_version(value: object) -> tuple[int, ...]:
    """Parse a dotted version string ("1.0") for newer/older comparison."""
    try:
        parts = tuple(int(p) for p in str(value).strip().split(".") if p != "")
    except ValueError:
        return (0,)
    return parts or (0,)


def _sha256_file(path: Path) -> str:
    """SHA-256 of a file, streamed (never fully in memory)."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 64)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _same_files(folder: Path, staged: dict[str, Path]) -> bool:
    """True when a theme folder holds exactly the staged bundle files."""
    current: dict[str, Path] = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.name == library.THEME_JSON:
            continue
        rel = path.relative_to(folder).as_posix()
        if any(part.startswith(".") for part in Path(rel).parts):
            continue
        current[rel] = path
    if set(current) != set(staged):
        return False
    return all(
        _sha256_file(current[rel]) == _sha256_file(staged[rel]) for rel in staged
    )
