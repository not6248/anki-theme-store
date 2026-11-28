# Bundle tests — export/import round-trips and all the ways
# a foreign bundle can be weird. Library lives in tmp.

import json
import zipfile

import pytest

from theme_store import bundle, library


@pytest.fixture
def lib_dir(tmp_path, monkeypatch):
    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    return d


def _make_theme(tmp_path, name="Sunset", filename="sunset.jpg", content=b"img-bytes"):
    src = tmp_path / filename
    src.write_bytes(content)
    return library.create_theme_from_image(src, name=name, opacity=0.7)


def _rewrite_manifest(zip_path, mutate):
    """Return a new zip with manifest.json transformed by mutate()."""
    with zipfile.ZipFile(zip_path) as zf:
        items = {i.filename: zf.read(i.filename) for i in zf.infolist()}
    manifest = json.loads(items["manifest.json"].decode("utf-8"))
    mutate(manifest)
    items["manifest.json"] = json.dumps(manifest).encode("utf-8")
    out = zip_path.with_name(zip_path.stem + "-mod.atheme")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, blob in items.items():
            zf.writestr(name, blob)
    return out


def _replace_file(zip_path, name, blob):
    with zipfile.ZipFile(zip_path) as zf:
        items = {i.filename: zf.read(i.filename) for i in zf.infolist()}
    items[name] = blob
    out = zip_path.with_name(zip_path.stem + "-mod.atheme")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename, data in items.items():
            zf.writestr(filename, data)
    return out


def test_round_trip_preserves_everything(tmp_path, lib_dir, addon_mgr):
    theme = _make_theme(tmp_path)
    bundle_path = tmp_path / "out.atheme"

    dest = bundle.export_theme(theme.id, bundle_path)
    assert dest == bundle_path and dest.is_file()

    with zipfile.ZipFile(dest) as zf:
        names = set(zf.namelist())
    assert "manifest.json" in names
    assert "bg/sunset.jpg" in names
    assert "theme.json" not in names  # manifest replaces it

    # Wipe the library completely, then import back.
    library.delete_theme(theme.id)
    library.empty_trash()
    assert library.list_themes() == []
    report = bundle.import_bundle(dest)

    assert report.skipped == [] and report.warnings == []
    assert len(report.imported) == 1
    restored = library.get_theme(report.imported[0])
    assert restored is not None
    assert restored.name == "Sunset"
    assert restored.background_path is not None
    assert restored.background_path.read_bytes() == b"img-bytes"
    assert restored.opacity == 0.7


def test_export_adds_suffix_and_rejects_unknown(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    dest = bundle.export_theme(theme.id, tmp_path / "pack")
    assert dest.suffix == bundle.BUNDLE_EXT
    with pytest.raises(bundle.BundleError):
        bundle.export_theme("ghost", tmp_path / "x.atheme")


def test_import_rejects_garbage(tmp_path, lib_dir):
    bad = tmp_path / "bad.atheme"
    bad.write_bytes(b"not a zip")
    with pytest.raises(bundle.BundleError):
        bundle.import_bundle(bad)

    empty = tmp_path / "empty.atheme"
    with zipfile.ZipFile(empty, "w") as zf:
        zf.writestr("bg/x.png", b"x")
    with pytest.raises(bundle.BundleError):
        bundle.import_bundle(empty)  # no manifest

    wrong = tmp_path / "wrong.atheme"
    with zipfile.ZipFile(wrong, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"format": "nope"}))
    with pytest.raises(bundle.BundleError):
        bundle.import_bundle(wrong)


def test_import_newer_version_warns_but_keeps_working(
    tmp_path, lib_dir, addon_mgr, monkeypatch
):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "new.atheme")

    def bump(manifest):
        manifest["format_version"] = 99
        manifest["themes"][0]["settings"]["future_flag"] = True
        manifest["themes"][0]["assets"]["hologram"] = "holo.png"

    newer = _rewrite_manifest(pack, bump)
    library.delete_theme(theme.id)
    library.empty_trash()
    report = bundle.import_bundle(newer)

    assert len(report.imported) == 1
    assert any("v99" in w for w in report.warnings)
    # unknown keys are stored (round-trip safe) but reported as unused
    assert any("settings.future_flag" in i for i in report.ignored)
    assert any("assets.hologram" in i for i in report.ignored)
    restored = library.get_theme(report.imported[0])
    assert restored is not None
    assert restored.settings.get("future_flag") is True


def test_import_missing_file_skips_theme(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")

    def drop_bg(manifest):
        manifest["themes"][0]["files"] = {}

    broken = _rewrite_manifest(pack, drop_bg)  # files map emptied
    report = bundle.import_bundle(broken)

    assert report.imported == []
    assert len(report.skipped) == 1


def test_import_checksum_mismatch_skips_theme(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    tampered = _replace_file(pack, "bg/sunset.jpg", b"tampered-bytes")

    report = bundle.import_bundle(tampered)

    assert report.imported == []
    assert any("checksum" in reason for _, reason in report.skipped)


def test_import_rejects_path_traversal(tmp_path, lib_dir):
    evil = tmp_path / "evil.atheme"
    payload = b"evil"
    manifest = {
        "format": bundle.FORMAT,
        "format_version": 1,
        "themes": [
            {
                "id": "evil",
                "name": "evil",
                "assets": {"background": "x.png"},
                "settings": {},
                "files": {"../evil.png": bundle._sha256_bytes(payload)},
            }
        ],
    }
    with zipfile.ZipFile(evil, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("../evil.png", payload)

    report = bundle.import_bundle(evil)

    assert report.imported == []
    assert not (tmp_path / "evil.png").exists()  # nothing escaped
    assert any("unsafe" in reason for _, reason in report.skipped)


def test_import_duplicate_content_skips(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")

    first = bundle.import_bundle(pack)  # same id + same bytes
    assert first.skipped and not first.imported  # already installed


def test_import_same_id_new_content_gets_fresh_id(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    tampered = _replace_file(pack, "bg/sunset.jpg", b"different-bytes")
    # fix the checksum so the new content is accepted
    import hashlib

    def fix_sha(manifest):
        manifest["themes"][0]["files"]["bg/sunset.jpg"] = hashlib.sha256(
            b"different-bytes"
        ).hexdigest()

    fixed = _rewrite_manifest(tampered, fix_sha)
    report = bundle.import_bundle(fixed)

    assert len(report.imported) == 1
    assert report.imported[0] != theme.id
    fresh = library.get_theme(report.imported[0])
    assert fresh is not None and fresh.background_path is not None
    assert fresh.background_path.read_bytes() == (b"different-bytes")


def test_import_same_background_new_css_installs_copy(tmp_path, lib_dir):
    """Same background but edited CSS/gear must NOT be skipped as duplicate."""
    from theme_store import library

    theme = _make_theme(tmp_path)
    library.add_css_file(theme.id, "reviewer")
    (theme.dir / "css" / "reviewer.css").write_text("body { color: red; }")
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    (theme.dir / "css" / "reviewer.css").write_text("body { color: blue; }")

    report = bundle.import_bundle(pack)

    assert len(report.imported) == 1
    assert report.imported[0] != theme.id
    assert report.skipped == []
    fresh = library.get_theme(report.imported[0])
    assert fresh is not None
    assert "reviewer.css" in library.css_files(fresh)


def test_import_same_files_new_settings_installs_copy(tmp_path, lib_dir):
    """Same files but different settings (e.g. opacity) are not identical."""
    from theme_store import library

    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    theme.settings["opacity"] = 0.2
    library.save_theme(theme)

    report = bundle.import_bundle(pack)

    assert len(report.imported) == 1
    assert report.imported[0] != theme.id


def test_migration_chain_runs_in_order(tmp_path, lib_dir, monkeypatch):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    calls = []
    monkeypatch.setattr(
        bundle,
        "MIGRATIONS",
        {
            0: lambda d: calls.append("v0")
            or {**d, "settings": {**d["settings"], "migrated": True}}
        },
    )

    def backdate(manifest):
        manifest["format_version"] = 0

    old = _rewrite_manifest(pack, backdate)
    library.delete_theme(theme.id)
    library.empty_trash()
    report = bundle.import_bundle(old)

    assert calls == ["v0"]
    assert len(report.imported) == 1
    migrated = library.get_theme(report.imported[0])
    assert migrated is not None
    assert "migrated" in migrated.settings


def test_guards_reject_oversized_bundles(tmp_path, lib_dir, monkeypatch):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    monkeypatch.setattr(bundle, "MAX_FILES", 1)  # manifest + bg = 2 files
    with pytest.raises(bundle.BundleError):
        bundle.import_bundle(pack)


def test_round_trip_preserves_gear(tmp_path, lib_dir, addon_mgr):
    from theme_store import library

    theme = _make_theme(tmp_path)
    gear_src = tmp_path / "gears.png"
    gear_src.write_bytes(b"gear-bytes")
    library.set_gear(theme.id, gear_src)
    pack = bundle.export_theme(theme.id, tmp_path / "g.atheme")

    import zipfile

    assert "gear/gears.png" in zipfile.ZipFile(pack).namelist()

    library.delete_theme(theme.id)
    library.empty_trash()
    report = bundle.import_bundle(pack)
    assert len(report.imported) == 1
    restored = library.get_theme(report.imported[0])
    assert restored is not None
    assert restored.gear_path is not None
    assert restored.gear_path.read_bytes() == b"gear-bytes"


def test_import_css_only_theme_without_background(tmp_path, lib_dir, addon_mgr):
    from theme_store import library

    theme = library.create_theme("CSS only")
    library.add_css_file(theme.id, "reviewer")
    pack = bundle.export_theme(theme.id, tmp_path / "c.atheme")

    library.delete_theme(theme.id)
    library.empty_trash()
    report = bundle.import_bundle(pack)

    assert len(report.imported) == 1
    restored = library.get_theme(report.imported[0])
    assert restored is not None
    assert restored.background_path is None
    assert "reviewer.css" in library.css_files(restored)


def test_import_rejects_bad_css_slot(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")

    def break_css(manifest):
        manifest["themes"][0]["assets"]["css"] = "reviewer.css"  # not a list

    broken = _rewrite_manifest(pack, break_css)
    report = bundle.import_bundle(broken)
    assert report.imported == [] and len(report.skipped) == 1

    # Falsy but wrong-typed values must also be rejected (not silently kept).
    for bad in ("", {}, 0, None):
        bad_pack = _rewrite_manifest(
            pack, lambda m, _bad=bad: m["themes"][0]["assets"].update({"css": _bad})
        )
        bad_report = bundle.import_bundle(bad_pack)
        assert bad_report.imported == [] and len(bad_report.skipped) == 1

    # CSS-declaring theme whose file is missing / escapes the folder.
    from theme_store import library

    css_theme = library.create_theme("Has CSS")
    library.add_css_file(css_theme.id, "reviewer")
    pack2 = bundle.export_theme(css_theme.id, tmp_path / "c.atheme")

    def point_missing(manifest):
        manifest["themes"][0]["assets"]["css"] = ["ghost.css"]

    missing = _rewrite_manifest(pack2, point_missing)
    report2 = bundle.import_bundle(missing)
    assert report2.imported == [] and len(report2.skipped) == 1

    def traversal(manifest):
        manifest["themes"][0]["assets"]["css"] = ["../evil.css"]

    evil = _rewrite_manifest(pack2, traversal)
    report3 = bundle.import_bundle(evil)
    assert report3.imported == [] and len(report3.skipped) == 1

    # Image slots must also reject non-string values even when falsy.
    for slot in ("background", "gear", "cover"):
        for bad in (0, False, [], {}, None):
            bad_slot = _rewrite_manifest(
                pack2,
                lambda m, _s=slot, _b=bad: m["themes"][0]["assets"].update({_s: _b}),
            )
            bad_slot_report = bundle.import_bundle(bad_slot)
            assert bad_slot_report.imported == [] and len(bad_slot_report.skipped) == 1


def test_round_trip_preserves_image_enabled_flags(tmp_path, lib_dir, addon_mgr):
    from theme_store import library

    theme = _make_theme(tmp_path)
    library.set_image_enabled(theme.id, "background", False)
    pack = bundle.export_theme(theme.id, tmp_path / "f.atheme")

    library.delete_theme(theme.id)
    library.empty_trash()
    report = bundle.import_bundle(pack)

    assert len(report.imported) == 1
    assert not any("background_enabled" in i for i in report.ignored)
    restored = library.get_theme(report.imported[0])
    assert restored is not None
    assert restored.background_enabled is False


def test_parse_version_orders_dotted_versions():
    assert bundle._parse_version("2.0") > bundle._parse_version("1.9")
    assert bundle._parse_version("1.0") == bundle._parse_version("1.0")
    assert bundle._parse_version("nonsense") == (0,)
    assert bundle._parse_version("") == (0,)


def test_export_entries_carry_version_and_created_by(tmp_path, lib_dir):
    import zipfile

    from theme_store import library

    theme = _make_theme(tmp_path)
    theme.created_by = "theme-store 0.3.0"
    library.save_theme(theme)
    pack = bundle.export_theme(theme.id, tmp_path / "m.atheme")

    with zipfile.ZipFile(pack) as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))

    assert manifest["created_by"].startswith("theme-store ")
    entry = manifest["themes"][0]
    assert entry["version"] == "1.0"
    assert entry["created_by"] == "theme-store 0.3.0"


def test_export_fills_missing_created_by(tmp_path, lib_dir):
    import zipfile

    theme = _make_theme(tmp_path)  # created_by == ""
    pack = bundle.export_theme(theme.id, tmp_path / "m.atheme")

    with zipfile.ZipFile(pack) as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))

    assert manifest["themes"][0]["created_by"].startswith("theme-store ")


def test_import_preserves_version_and_created_by(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    library.delete_theme(theme.id)
    library.empty_trash()

    report = bundle.import_bundle(pack)

    assert len(report.imported) == 1
    restored = library.get_theme(report.imported[0])
    assert restored is not None
    assert restored.version == "1.0"
    assert restored.created_by.startswith("theme-store ")


def test_import_newer_theme_version_warns(tmp_path, lib_dir):
    from theme_store import library

    theme = _make_theme(tmp_path)
    theme.version = "1.0"
    library.save_theme(theme)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")

    def bump(manifest):
        manifest["themes"][0]["version"] = "2.0"
        manifest["themes"][0]["files"]["bg/sunset.jpg"] = bundle._sha256_bytes(
            b"different-bytes"
        )

    newer = _rewrite_manifest(pack, bump)
    newer = _replace_file(newer, "bg/sunset.jpg", b"different-bytes")
    report = bundle.import_bundle(newer)

    assert len(report.imported) == 1
    assert report.imported[0] != theme.id  # never overwrites
    assert any("2.0" in w and "1.0" in w for w in report.warnings)
    assert library.get_theme(report.imported[0]).version == "2.0"


def test_import_same_version_no_version_warning(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    tampered = _replace_file(pack, "bg/sunset.jpg", b"different-bytes")

    def fix_sha(manifest):
        import hashlib

        manifest["themes"][0]["files"]["bg/sunset.jpg"] = hashlib.sha256(
            b"different-bytes"
        ).hexdigest()

    fixed = _rewrite_manifest(tampered, fix_sha)
    report = bundle.import_bundle(fixed)

    assert len(report.imported) == 1
    assert not any("version" in w for w in report.warnings)


def test_import_never_merges_into_stray_folder(tmp_path, lib_dir):
    from theme_store import library

    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    library.delete_theme(theme.id)
    library.empty_trash()
    # Orphan folder with the same name but no readable theme inside.
    stray = lib_dir / theme.id
    stray.mkdir()
    (stray / "junk.txt").write_text("do not touch")

    report = bundle.import_bundle(pack)

    assert len(report.imported) == 1
    assert report.imported[0] != theme.id
    assert (stray / "junk.txt").read_text() == "do not touch"
    assert (stray / "theme.json").exists() is False


def test_round_trip_recognizes_all_current_settings_and_toolbar_slots(
    tmp_path, lib_dir, addon_mgr
):
    from theme_store import library

    theme = _make_theme(tmp_path)
    tb_src = tmp_path / "tb.png"
    tb_src.write_bytes(b"tb-bytes")
    library.set_toolbar(theme.id, tb_src)
    theme = library.get_theme(theme.id)
    assert theme is not None
    theme.settings.update(
        {
            "blur": 6,
            "background_fit": "contain",
            "background_areas": "all",
            "toolbar_enabled": True,
            "toolbar_bottom_enabled": False,
            "areas": {"toolbar": {"opacity": 0.9}},
        }
    )
    library.save_theme(theme)
    pack = bundle.export_theme(theme.id, tmp_path / "full.atheme")

    library.delete_theme(theme.id)
    library.empty_trash()
    report = bundle.import_bundle(pack)

    assert len(report.imported) == 1
    assert report.ignored == []
    restored = library.get_theme(report.imported[0])
    assert restored is not None
    assert restored.blur == 6
    assert restored.background_fit == "contain"
    assert restored.background_areas == "all"
    assert restored.area_rel("toolbar") == "bg/tb.png"
    assert restored.area_opacity("toolbar") == 0.9


def test_import_rejects_missing_toolbar_slot_file(tmp_path, lib_dir):
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    bad = _rewrite_manifest(
        pack,
        lambda m: m["themes"][0]["assets"].update({"toolbar": "ghost.png"}),
    )
    report = bundle.import_bundle(bad)
    assert report.imported == [] and len(report.skipped) == 1


def test_export_skips_symlink_outside(tmp_path, lib_dir):
    # S-02: export must not follow symlinks outside the theme.
    import zipfile

    theme = _make_theme(tmp_path, content=b"inner")
    outside = tmp_path / "secret.bin"
    outside.write_bytes(b"TOP-SECRET-OUTSIDE")
    link = theme.dir / "bg" / "link.png"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("symlinks not supported")
    pack = bundle.export_theme(theme.id, tmp_path / "s.atheme")
    with zipfile.ZipFile(pack) as zf:
        assert "bg/link.png" not in zf.namelist()
        for name in zf.namelist():
            if name == "manifest.json":
                continue
            assert zf.read(name) != b"TOP-SECRET-OUTSIDE"


def test_import_rejects_symlink_entry(tmp_path, lib_dir):
    # S-02: symlink zip entries are never installed.
    import zipfile

    payload = b"link-target"
    manifest = {
        "format": bundle.FORMAT,
        "format_version": 1,
        "themes": [
            {
                "id": "evil",
                "name": "evil",
                "assets": {"background": "evil.png"},
                "settings": {},
                "files": {"bg/evil.png": bundle._sha256_bytes(payload)},
            }
        ],
    }
    evil = tmp_path / "evil.atheme"
    with zipfile.ZipFile(evil, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", __import__("json").dumps(manifest))
        info = zipfile.ZipInfo("bg/evil.png")
        info.create_system = 3
        info.external_attr = (0o120777 << 16)
        zf.writestr(info, payload)
    report = bundle.import_bundle(evil)
    assert report.imported == []
    assert any("symlink" in reason for _, reason in report.skipped)
    assert list(lib_dir.iterdir()) == []


def test_import_cumulative_size_guard_catches_lying_header(
    tmp_path, lib_dir, monkeypatch
):
    # S-02: header file_size forged small must still fail on decompressed size.
    import zipfile as zf_mod

    theme = _make_theme(tmp_path, content=b"x" * 100)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    monkeypatch.setattr(bundle, "MAX_TOTAL_BYTES", 50)

    orig_zip = zf_mod.ZipFile

    class FakeInfo:
        def __init__(self, name):
            self.filename = name
            self.file_size = 1  # lie: tiny header
            self.external_attr = 0

        def is_dir(self):
            return False

    class LyingZip(orig_zip):
        def infolist(self):
            # Return fakes for the header check only; open() resolves the
            # real entries by name, so payload bytes stay real.
            return [FakeInfo(n) for n in super().namelist() if not n.endswith("/")]

        def open(self, name, *a, **k):
            if not isinstance(name, str):
                name = name.filename
            return super().open(name, *a, **k)

    # Also patch bundle.zipfile.ZipFile reference (same module object)
    monkeypatch.setattr(bundle.zipfile, "ZipFile", LyingZip)
    try:
        bundle.import_bundle(pack)
    except bundle.BundleError as exc:
        assert "too large" in str(exc).lower()
    else:
        raise AssertionError("lying header should still be rejected by cumulative guard")


def test_import_truncated_bundle_raises_bundle_error(tmp_path, lib_dir):
    # R1-P0-3: truncated zip must raise BundleError (was uncaught EOFError/BadZipFile).
    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    data = pack.read_bytes()
    truncated = tmp_path / "cut.atheme"
    truncated.write_bytes(data[: max(64, len(data) // 2)])
    try:
        bundle.import_bundle(truncated)
    except bundle.BundleError as exc:
        assert "bundle" in str(exc).lower()
    else:
        raise AssertionError("truncated bundle must raise BundleError")


def test_import_payload_io_error_becomes_bundle_error(tmp_path, lib_dir, monkeypatch):
    # R1-P0-3: zlib/EOFError during payload read must become BundleError.
    import zlib

    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    import zipfile as zf_mod

    orig_open = zf_mod.ZipFile.open

    def _boom(self, name, *a, **k):
        target = name if isinstance(name, str) else name.filename
        if target == "manifest.json":
            return orig_open(self, name, *a, **k)
        raise zlib.error("bad compressed data")

    monkeypatch.setattr(zf_mod.ZipFile, "open", _boom)
    try:
        bundle.import_bundle(pack)
    except bundle.BundleError as exc:
        assert "bundle" in str(exc).lower()
    else:
        raise AssertionError("zlib.error must become BundleError")


def test_import_action_notifies_on_truncated_bundle(
    tmp_path, lib_dir, monkeypatch, addon_mgr
):
    # R1-P0-3 end-to-end: dialog shows "Import failed", no crash.
    from theme_store import actions

    theme = _make_theme(tmp_path)
    pack = bundle.export_theme(theme.id, tmp_path / "p.atheme")
    data = pack.read_bytes()
    bad = tmp_path / "bad.atheme"
    bad.write_bytes(data[: max(64, len(data) // 2)])
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), "")
    )
    noticed = []
    monkeypatch.setattr(
        actions, "showInfo", lambda msg, parent=None: noticed.append(msg)
    )
    assert actions.import_theme_file() is None
    assert any("Import failed" in str(m) for m in noticed)


def test_addon_version_bad_manifest_returns_question_mark(tmp_path, monkeypatch):
    # Audit: manifest.json with invalid bytes must not crash (was UnicodeDecodeError).
    import theme_store.bundle as bmod

    fake_addon = tmp_path / "addon"
    fake_addon.mkdir()
    (fake_addon / "manifest.json").write_bytes(b"\xff\xfe not utf-8")
    monkeypatch.setattr("theme_store.const.ADDON_DIR", fake_addon)
    assert bmod.addon_version() == "?"
