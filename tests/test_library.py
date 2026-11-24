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
