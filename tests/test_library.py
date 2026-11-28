# Theme library tests — real packages in tmp, Anki parts stubbed.

import json

import pytest

from theme_store import config_store, library


@pytest.fixture
def lib_dir(tmp_path, monkeypatch):
    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    return d


def _make_src(tmp_path, name="a.png", content=b"x"):
    src = tmp_path / name
    src.write_bytes(content)
    return src


def test_slugify():
    assert library.slugify("Milky Way!") == "milky-way"
    assert library.slugify("  ") == "theme"
    assert library.slugify("A_B-c") == "a_b-c"


def test_create_lists_and_reads_back(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(
        _make_src(tmp_path, "Sunset.jpg", b"img"), opacity=0.5
    )

    assert theme.id == "sunset"
    assert (theme.dir / "bg" / "Sunset.jpg").read_bytes() == b"img"

    manifest = json.loads((theme.dir / "theme.json").read_text())
    assert manifest["assets"] == {"background": "Sunset.jpg"}
    assert manifest["settings"] == {"opacity": 0.5}

    listed = library.list_themes()
    assert [t.id for t in listed] == ["sunset"]
    loaded = library.get_theme("sunset")
    assert loaded is not None
    assert loaded.opacity == 0.5


def test_create_unique_ids(lib_dir, tmp_path, addon_mgr):
    first = library.create_theme_from_image(_make_src(tmp_path, "a.png", b"1"))
    second = library.create_theme_from_image(_make_src(tmp_path, "a.png", b"2"))
    assert (first.id, second.id) == ("a", "a-2")


def test_read_skips_broken_packages(lib_dir, tmp_path, addon_mgr):
    (lib_dir / "no-manifest").mkdir()
    bad = lib_dir / "bad-json"
    bad.mkdir()
    (bad / "theme.json").write_text("{oops")
    missing = lib_dir / "missing-bg"
    missing.mkdir()
    (missing / "theme.json").write_text(
        json.dumps({"id": "missing-bg", "assets": {"background": "x.png"}})
    )
    traversal = lib_dir / "traversal"
    traversal.mkdir()
    (traversal / "bg").mkdir()
    (traversal / "theme.json").write_text(
        json.dumps({"id": "traversal", "assets": {"background": "../x.png"}})
    )
    good = library.create_theme_from_image(_make_src(tmp_path, "ok.png"))

    assert [t.id for t in library.list_themes()] == [good.id]


def test_active_roundtrip(lib_dir, tmp_path, addon_mgr):
    assert library.get_active() is None
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.set_active_id(theme.id)
    assert library.get_active_id() == theme.id
    active = library.get_active()
    assert active is not None and active.id == theme.id
    library.set_active_id("")
    assert library.get_active() is None


def test_delete_moves_to_trash_and_clears_active(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "a.png"))
    library.set_active_id(theme.id)

    assert library.delete_theme(theme.id) is True
    assert not (lib_dir / theme.id).exists()
    assert library.get_active_id() == ""
    trash = list((lib_dir.parent / ".trash").iterdir())
    assert len(trash) == 1 and trash[0].name.startswith(theme.id)

    assert library.delete_theme(theme.id) is False  # already gone
    assert library.delete_theme("") is False


def test_empty_trash(lib_dir, tmp_path, addon_mgr):
    assert library.empty_trash() == 0
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.delete_theme(theme.id)
    assert library.empty_trash() == 1
    assert library.empty_trash() == 0


def test_migrate_legacy(lib_dir, tmp_path, monkeypatch, addon_mgr):
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    (legacy / "Beach.png").write_bytes(b"beach")
    (legacy / "note.txt").write_text("skip me")
    monkeypatch.setattr(library, "LEGACY_THEME_DIR", legacy)
    config_store.set_cfg(theme="Beach.png", opacity=0.4)

    created = library.migrate_legacy()

    assert len(created) == 1
    theme = library.get_theme(created[0])
    assert theme is not None
    assert theme.assets == {"background": "Beach.png"}
    assert (theme.dir / "bg" / "Beach.png").read_bytes() == b"beach"
    assert theme.opacity == 0.4  # legacy global opacity carried over
    assert library.get_active_id() == theme.id  # legacy selection mapped

    assert library.migrate_legacy() == []  # idempotent


def test_migrate_legacy_no_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(library, "LEGACY_THEME_DIR", tmp_path / "nope")
    assert library.migrate_legacy() == []


def test_migrate_to_user_files_moves_old_dirs(tmp_path, monkeypatch):
    addon_dir = tmp_path / "addon"
    addon_dir.mkdir()
    old_lib = addon_dir / "library"
    old_lib.mkdir()
    (old_lib / "a").mkdir()  # fake installed theme folder
    old_trash = addon_dir / ".trash"
    old_trash.mkdir()
    new_lib = addon_dir / "user_files" / "library"
    monkeypatch.setattr(library, "ADDON_DIR", addon_dir)
    monkeypatch.setattr(library, "LIBRARY_DIR", new_lib)

    moved = library._migrate_to_user_files()

    assert sorted(moved) == [".trash", "library"]
    assert (new_lib / "a").is_dir()
    assert (addon_dir / "user_files" / ".trash").is_dir()
    assert not old_lib.exists()
    # Idempotent: second run moves nothing (targets exist now).
    assert library._migrate_to_user_files() == []


def test_migrate_to_user_files_never_overwrites(tmp_path, monkeypatch):
    addon_dir = tmp_path / "addon"
    addon_dir.mkdir()
    old_lib = addon_dir / "library"
    old_lib.mkdir()
    (old_lib / "old-theme").mkdir()
    new_lib = addon_dir / "user_files" / "library"
    new_lib.mkdir(parents=True)
    (new_lib / "new-theme").mkdir()
    monkeypatch.setattr(library, "ADDON_DIR", addon_dir)
    monkeypatch.setattr(library, "LIBRARY_DIR", new_lib)

    assert library._migrate_to_user_files() == []
    # Both sides untouched.
    assert (old_lib / "old-theme").is_dir()
    assert (new_lib / "new-theme").is_dir()


def _backdate(path, days_old):
    import os
    import time

    stamp = time.time() - days_old * 24 * 3600
    os.utime(path, (stamp, stamp))


def test_prune_trash_removes_only_old_entries(tmp_path, monkeypatch):
    import json

    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    trash = d.parent / ".trash"
    trash.mkdir()
    old = trash / "theme-20200101-000000"
    old.mkdir()
    (old / "theme.json").write_text(json.dumps({"id": "theme"}))
    new = trash / "theme-20260101-000000"
    new.mkdir()
    _backdate(old, 60)
    _backdate(new, 1)

    assert library.prune_trash(max_age_days=30) == 1
    assert not old.exists()
    assert new.exists()


def test_prune_trash_empty_or_missing(tmp_path, monkeypatch):
    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)

    assert library.prune_trash() == 0  # no .trash dir yet


def test_delete_stamps_trash_mtime_so_fresh_delete_survives_prune(
    lib_dir, tmp_path, addon_mgr
):
    import time

    theme = library.create_theme_from_image(_make_src(tmp_path, "a.png"))
    _backdate(theme.dir, 60)  # theme itself is old; deletion is now

    assert library.delete_theme(theme.id) is True
    trashed = list((lib_dir.parent / ".trash").iterdir())
    assert len(trashed) == 1
    # Deletion restamps mtime — otherwise prune would treat a just-deleted
    # old theme as 60 days old and wipe it on the next startup.
    assert abs(trashed[0].stat().st_mtime - time.time()) < 60
    assert library.prune_trash(max_age_days=30) == 0
    assert trashed[0].exists()


def test_create_theme_without_background(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme("Blank", opacity=0.6)

    assert theme.assets == {}
    assert theme.background_path is None
    assert theme.background_rel == ""
    assert theme.opacity == 0.6
    stored = library.get_theme(theme.id)
    assert stored is not None and stored.name == "Blank"
    # listed even without any image
    assert theme.id in [t.id for t in library.list_themes()]


def test_set_background_copies_and_replaces(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme("Blank")
    old_bg = tmp_path / "old.png"
    old_bg.write_bytes(b"old")
    theme = library.set_background(theme.id, old_bg)
    assert theme is not None and theme.background_path is not None
    assert theme.background_path.read_bytes() == b"old"

    new_bg = tmp_path / "new.png"
    new_bg.write_bytes(b"new")
    theme = library.set_background(theme.id, new_bg)
    assert theme is not None and theme.background_path is not None
    assert theme.background_path.read_bytes() == b"new"
    # old file cleaned up, no leftovers
    assert sorted(p.name for p in (theme.dir / "bg").iterdir()) == ["new.png"]
    stored = library.get_theme(theme.id)
    assert stored is not None
    assert stored.assets == {"background": "new.png"}


def test_set_background_rejects_bad_input(lib_dir, tmp_path, addon_mgr):
    assert library.set_background("ghost", tmp_path / "x.png") is None
    theme = library.create_theme("Blank")
    assert library.set_background(theme.id, tmp_path / "missing.png") is None


def test_css_add_registers_and_writes_starter(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path))

    dest = library.add_css_file(theme.id, "reviewer")
    assert dest is not None

    assert dest == theme.dir / "css" / "reviewer.css"
    assert "reviewer" in dest.read_text()
    stored = library.get_theme(theme.id)
    assert stored is not None
    assert stored.assets["css"] == ["reviewer.css"]
    # idempotent: adding twice does not duplicate or overwrite
    dest.write_text("mine")
    assert library.add_css_file(theme.id, "reviewer") == dest
    assert dest.read_text() == "mine"


def test_css_add_rejects_bad_input(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    assert library.add_css_file("ghost", "reviewer") is None
    assert library.add_css_file(theme.id, "not-a-page") is None
    assert library.add_css_file(theme.id, "../evil") is None


def test_css_files_only_lists_existing(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.add_css_file(theme.id, "reviewer")
    theme = library.get_theme(theme.id)
    assert theme is not None
    assert library.css_files(theme) == ["reviewer.css"]
    # registered but deleted on disk -> dropped
    (theme.dir / "css" / "reviewer.css").unlink()
    assert library.css_files(theme) == []


def test_css_path_validation(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.add_css_file(theme.id, "reviewer")
    assert library.css_path(theme, "reviewer.css") == theme.dir / "css" / "reviewer.css"
    assert library.css_path(theme, "../x.css") is None
    assert library.css_path(theme, "x.png") is None
    assert library.css_path(theme, "missing.css") is None


def test_reset_css_file_rewrites_starter(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.add_css_file(theme.id, "reviewer")
    (theme.dir / "css" / "reviewer.css").write_text("custom!")

    assert library.reset_css_file(theme.id, "reviewer.css") is True

    content = (theme.dir / "css" / "reviewer.css").read_text()
    assert "reviewer" in content and "custom!" not in content
    assert library.reset_css_file(theme.id, "ghost.css") is False
    assert library.reset_css_file("ghost", "reviewer.css") is False


def test_remove_css_file_unregisters(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.add_css_file(theme.id, "reviewer")
    assert library.remove_css_file(theme.id, "reviewer.css") is True
    assert not (theme.dir / "css" / "reviewer.css").exists()
    stored = library.get_theme(theme.id)
    assert stored is not None
    assert stored.assets.get("css", []) == []
    # idempotent-ish: second remove fails cleanly
    assert library.remove_css_file(theme.id, "reviewer.css") is False
    assert library.remove_css_file(theme.id, "../evil.css") is False
    assert library.remove_css_file("ghost", "reviewer.css") is False


def test_css_enabled_flag_round_trips(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    assert library.css_enabled(theme) is True
    library.set_css_enabled(theme.id, False)
    stored = library.get_theme(theme.id)
    assert stored is not None
    assert library.css_enabled(stored) is False
    assert stored.settings["css_enabled"] is False


def test_rename_theme_changes_display_name_only(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme("Old Name")

    renamed = library.rename_theme(theme.id, "  New Name  ")

    assert renamed is not None
    assert renamed.id == theme.id  # id stays stable
    assert renamed.name == "New Name"
    stored = library.get_theme(theme.id)
    assert stored is not None and stored.name == "New Name"
    assert library.rename_theme(theme.id, "   ") is None
    assert library.rename_theme("ghost", "X") is None


def test_theme_names_are_capped(lib_dir, addon_mgr):
    from theme_store.const import MAX_NAME_LEN

    theme = library.create_theme("T" * 100)
    assert len(theme.name) == MAX_NAME_LEN

    renamed = library.rename_theme(theme.id, "R" * 100)
    assert renamed is not None
    assert len(renamed.name) == MAX_NAME_LEN
    assert renamed.name == "R" * MAX_NAME_LEN


def test_clone_theme_copies_package(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "Sunset.jpg", b"img"))
    library.add_css_file(theme.id, "reviewer")
    (theme.dir / "css" / "reviewer.css").write_text("body { color: red; }")
    library.set_active_id(theme.id)

    clone = library.clone_theme(theme.id)

    assert clone is not None
    assert clone.id == "sunset-copy"
    assert clone.name == "Sunset copy"
    assert clone.id != theme.id
    assert clone.background_path is not None
    assert clone.background_path.read_bytes() == b"img"
    assert (clone.dir / "css" / "reviewer.css").read_text() == "body { color: red; }"
    assert clone.assets["css"] == ["reviewer.css"]
    # original untouched and still active; clone is not auto-activated
    assert (theme.dir / "bg" / "Sunset.jpg").exists()
    assert library.get_active_id() == theme.id
    # independent copies: editing the clone does not touch the original
    (clone.dir / "css" / "reviewer.css").write_text("clone only")
    assert (theme.dir / "css" / "reviewer.css").read_text() == "body { color: red; }"


def test_clone_theme_never_overwrites(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "A.png", b"a"))

    first = library.clone_theme(theme.id)
    second = library.clone_theme(theme.id)

    assert first is not None and second is not None
    assert (first.id, first.name) == ("a-copy", "A copy")
    assert (second.id, second.name) == ("a-copy-2", "A copy 2")
    assert theme.id == "a"  # original id unchanged


def test_clone_theme_unknown_returns_none(lib_dir, addon_mgr):
    assert library.clone_theme("ghost") is None


def test_clone_theme_with_custom_name(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "A.png", b"a"))

    clone = library.clone_theme(theme.id, name="  My Copy  ")

    assert clone is not None
    assert clone.name == "My Copy"
    assert clone.id != theme.id


def test_clone_theme_blank_name_returns_none(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "A.png", b"a"))

    assert library.clone_theme(theme.id, name="   ") is None
    assert len(library.list_themes()) == 1  # nothing created


def test_clone_theme_custom_name_uniquified(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "A.png", b"a"))
    library.create_theme("Taken")

    clone = library.clone_theme(theme.id, name="Taken")

    assert clone is not None
    assert clone.name == "Taken 2"


def test_clone_name_respects_length_cap(lib_dir, addon_mgr):
    from theme_store.const import MAX_NAME_LEN

    theme = library.create_theme("N" * MAX_NAME_LEN)
    clone = library.clone_theme(theme.id)

    assert clone is not None
    assert len(clone.name) <= MAX_NAME_LEN


def test_set_and_clear_gear(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme("G")
    assert theme.gear_path is None
    assert theme.gear_rel == ""

    src = _make_src(tmp_path, "gears.png", b"gear")
    updated = library.set_gear(theme.id, src)
    assert updated is not None
    assert updated.assets["gear"] == "gears.png"
    assert updated.gear_path is not None
    assert updated.gear_path.read_bytes() == b"gear"
    assert updated.gear_rel == "gear/gears.png"

    # Replace: old file cleaned up.
    src2 = _make_src(tmp_path, "new.png", b"new")
    updated2 = library.set_gear(theme.id, src2)
    assert updated2 is not None
    assert sorted(p.name for p in (theme.dir / "gear").iterdir()) == ["new.png"]

    cleared = library.clear_gear(theme.id)
    assert cleared is not None
    assert cleared.gear_path is None
    assert "gear" not in cleared.assets
    # Clearing again is a no-op but still returns the theme.
    assert library.clear_gear(theme.id) is not None
    assert library.set_gear("ghost", src) is None
    assert library.clear_gear("ghost") is None


def test_cover_fallback_for_display(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))
    assert theme.cover_path is None
    assert theme.display_image_path == theme.background_path

    cover_src = _make_src(tmp_path, "cover.jpg", b"cover")
    with_cover = library.set_cover(theme.id, cover_src)
    assert with_cover is not None
    assert with_cover.cover_path is not None
    # Cover wins over background for pickers/previews.
    assert with_cover.display_image_path == with_cover.cover_path

    assert library.clear_cover(theme.id) is not None
    assert library.get_theme(theme.id).display_image_path is not None  # bg again


def test_unsafe_gear_name_rejects_theme(lib_dir, tmp_path, addon_mgr):
    import json

    theme = library.create_theme("X")
    manifest = theme.dir / "theme.json"
    data = json.loads(manifest.read_text())
    data["assets"]["gear"] = "../evil.png"
    manifest.write_text(json.dumps(data))
    assert library.get_theme(theme.id) is None
    assert theme.id not in [t.id for t in library.list_themes()]


def test_clear_background_removes_file(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))

    cleared = library.clear_background(theme.id)

    assert cleared is not None
    assert cleared.background_path is None
    assert cleared.assets == {}
    assert list((theme.dir / "bg").iterdir()) == []
    # Clearing again is a no-op but still returns the theme.
    assert library.clear_background(theme.id) is not None
    assert library.clear_background("ghost") is None


def test_image_enabled_flags_default_on(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))

    assert theme.background_enabled is True
    assert theme.gear_enabled is True

    library.set_image_enabled(theme.id, "background", False)
    stored = library.get_theme(theme.id)
    assert stored is not None
    assert stored.background_enabled is False
    assert stored.gear_enabled is True  # untouched

    library.set_image_enabled(theme.id, "gear", False)
    assert library.get_theme(theme.id).gear_enabled is False

    # Unknown slot/theme: no crash, no write.
    library.set_image_enabled(theme.id, "hologram", False)
    assert library.get_theme(theme.id).settings.get("hologram_enabled") is None
    library.set_image_enabled("ghost", "background", False)


def test_background_areas_defaults_to_main(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))

    assert theme.background_areas == "main"

    theme.settings["background_areas"] = "all"
    assert theme.background_areas == "all"
    theme.settings["background_areas"] = "everywhere"  # unknown -> main
    assert theme.background_areas == "main"


def test_area_settings_inherit_from_main(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))
    theme.settings["opacity"] = 0.5
    theme.settings["blur"] = 4
    theme.settings["background_fit"] = "contain"

    # No per-area block -> inherits main values for every area.
    for area in ("main", "toolbar", "toolbar_bottom"):
        assert theme.area_opacity(area) == 0.5
        assert theme.area_blur(area) == 4
        assert theme.area_fit(area) == "contain"

    theme.settings["areas"] = {"toolbar": {"opacity": 0.9, "fit": "fill"}}
    assert theme.area_opacity("toolbar") == 0.9
    assert theme.area_blur("toolbar") == 4  # unset -> main
    assert theme.area_fit("toolbar") == "fill"
    assert theme.area_opacity("toolbar_bottom") == 0.5  # untouched


def test_set_and_clear_toolbar_images(lib_dir, tmp_path, addon_mgr):
    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))

    top = _make_src(tmp_path, "top.png", b"top")
    bottom = _make_src(tmp_path, "bottom.png", b"bot")
    assert library.set_toolbar(theme.id, top) is not None
    assert library.set_toolbar_bottom(theme.id, bottom) is not None

    stored = library.get_theme(theme.id)
    assert stored.area_rel("toolbar") == "bg/top.png"
    assert stored.area_rel("toolbar_bottom") == "bg/bottom.png"
    assert stored.area_rel("main") == "bg/bg.png"
    assert stored.area_enabled("toolbar") is True

    library.set_image_enabled(theme.id, "toolbar", False)
    assert library.get_theme(theme.id).area_enabled("toolbar") is False

    assert library.clear_toolbar(theme.id) is not None
    stored = library.get_theme(theme.id)
    assert stored.area_rel("toolbar") == ""
    assert stored.area_rel("toolbar_bottom") == "bg/bottom.png"  # untouched


def test_theme_version_and_created_by_round_trip(lib_dir, tmp_path, addon_mgr):
    import json

    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))

    assert theme.version == "1.0"
    assert theme.created_by == ""

    theme.version = "2.3"
    theme.created_by = "theme-store 0.4.0"
    library.save_theme(theme)
    stored = library.get_theme(theme.id)

    assert stored is not None
    assert stored.version == "2.3"
    assert stored.created_by == "theme-store 0.4.0"
    manifest = json.loads((theme.dir / "theme.json").read_text())
    assert manifest["version"] == "2.3"
    assert manifest["created_by"] == "theme-store 0.4.0"


def test_theme_version_defaults_when_missing(lib_dir, tmp_path, addon_mgr):
    import json

    theme = library.create_theme_from_image(_make_src(tmp_path, "bg.png", b"bg"))
    manifest = theme.dir / "theme.json"
    data = json.loads(manifest.read_text())
    del data["version"]
    del data["created_by"]
    manifest.write_text(json.dumps(data))

    stored = library.get_theme(theme.id)

    assert stored is not None
    assert stored.version == "1.0"
    assert stored.created_by == ""


def test_unsafe_css_slot_rejects_theme(lib_dir, addon_mgr):
    theme = library.create_theme("X")
    manifest = theme.dir / "theme.json"
    for bad_css in ("reviewer.css", ["../evil.css"], ["evil.png"], [123]):
        data = json.loads(manifest.read_text())
        data["assets"]["css"] = bad_css
        manifest.write_text(json.dumps(data))
        assert library.get_theme(theme.id) is None
        assert theme.id not in [t.id for t in library.list_themes()]


def test_unsafe_image_slots_reject_theme(lib_dir, addon_mgr):
    for slot in library.IMAGE_SLOTS:
        theme = library.create_theme(f"Bad-{slot}")
        manifest = theme.dir / "theme.json"
        data = json.loads(manifest.read_text())
        data["assets"][slot] = "../evil.png"
        manifest.write_text(json.dumps(data))
        assert library.get_theme(theme.id) is None
        assert theme.id not in [t.id for t in library.list_themes()]


def test_get_active_id_tolerates_non_string_config(lib_dir, addon_mgr):
    # Characterization for F-02: manual config edit with non-str must not crash.
    addon_mgr._configs[library.config_store.ADDON] = {"active_theme": 123}
    assert library.get_active_id() == ""
    assert library.get_active() is None
    addon_mgr._configs[library.config_store.ADDON] = {"active_theme": ["x"]}
    assert library.get_active_id() == ""


def test_get_theme_rejects_path_traversal(tmp_path, monkeypatch, addon_mgr):
    # S-01: theme_id with separators must not escape LIBRARY_DIR.
    import json

    lib = tmp_path / "library"
    lib.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", lib)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "theme.json").write_text(
        json.dumps({"id": "evil", "name": "evil", "assets": {}, "settings": {}})
    )
    assert library.get_theme("../outside") is None
    assert library.get_theme("a/b") is None
    assert library.get_theme("") is None


def test_delete_theme_rejects_path_traversal(tmp_path, monkeypatch, addon_mgr):
    lib = tmp_path / "library"
    lib.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", lib)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "x.txt").write_text("keep")
    assert library.delete_theme("../outside") is False
    assert (outside / "x.txt").exists()


def test_clone_cleans_partial_folder_on_copy_failure(
    lib_dir, tmp_path, monkeypatch, addon_mgr
):
    # R-02: copytree failure must not leave a half-copied folder behind.
    import shutil

    src = tmp_path / "a.png"
    src.write_bytes(b"a")
    theme = library.create_theme_from_image(src)
    before = {p.name for p in lib_dir.iterdir()}

    def _boom(*a, **k):
        raise OSError("copy failed")

    monkeypatch.setattr(shutil, "copytree", _boom)
    assert library.clone_theme(theme.id) is None
    assert {p.name for p in lib_dir.iterdir()} == before


def test_set_slot_image_rejects_non_image(lib_dir, tmp_path, addon_mgr):
    # S-03: only image extensions may enter image slots (served via webExports).
    note = tmp_path / "note.txt"
    note.write_bytes(b"not an image")
    theme = library.create_theme("Blank")
    assert library.set_slot_image(theme.id, "background", note) is None
    assert library.get_theme(theme.id).assets == {}
    exe = tmp_path / "run.png.exe"
    exe.write_bytes(b"x")
    assert library.set_slot_image(theme.id, "gear", exe) is None


def test_read_skips_non_utf8_and_binary_manifests(tmp_path, monkeypatch, addon_mgr):
    # R1-P0-2: corrupt theme.json must be skipped, never crash startup.
    lib = tmp_path / "library"
    lib.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", lib)
    bad = lib / "bad-encoding"
    bad.mkdir()
    (bad / "theme.json").write_bytes(b"\xff\xfe\x00invalid-utf8")
    empty = lib / "empty-file"
    empty.mkdir()
    (empty / "theme.json").write_bytes(b"")
    binary = lib / "binary-file"
    binary.mkdir()
    (binary / "theme.json").write_bytes(bytes(range(256)))
    good_src = tmp_path / "ok.png"
    good_src.write_bytes(b"x")
    good = library.create_theme_from_image(good_src)
    # list_themes must skip broken ones, keep the good one (no raise).
    assert [t.id for t in library.list_themes()] == [good.id]
    # ensure_migrated (startup path) must not raise with broken packages present.
    library.ensure_migrated()


def test_remove_and_migrate_tolerate_shutil_error(tmp_path, monkeypatch):
    # Audit: shutil.move/rmtree raise shutil.Error (subclass of OSError).
    import shutil

    def _boom(*a, **k):
        raise shutil.Error("odd perms")

    monkeypatch.setattr(shutil, "rmtree", _boom)
    d = tmp_path / "x"
    d.mkdir()
    assert library._remove_entry(d) is False
    monkeypatch.setattr(shutil, "move", _boom)
    addon_dir = tmp_path / "addon2"
    addon_dir.mkdir()
    (addon_dir / "library").mkdir()
    monkeypatch.setattr(library, "ADDON_DIR", addon_dir)
    monkeypatch.setattr(library, "LIBRARY_DIR", addon_dir / "user_files" / "library")
    assert library._migrate_to_user_files() == []
