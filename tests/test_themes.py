# Theme discovery + file management tests (THEME_DIR redirected to tmp).

import pytest

from simple_theme import config_store, themes
from simple_theme.const import ADDON


@pytest.fixture
def theme_dir(tmp_path, monkeypatch):
    d = tmp_path / "themes"
    d.mkdir()
    monkeypatch.setattr(themes, "THEME_DIR", d)
    return d


def _touch(d, name, content=b"x"):
    p = d / name
    p.write_bytes(content)
    return p


def test_theme_files_sorted_and_filtered(theme_dir):
    _touch(theme_dir, "b.png")
    _touch(theme_dir, "A.jpg")
    _touch(theme_dir, "c.GIF")
    _touch(theme_dir, "note.txt")
    _touch(theme_dir, ".hidden.png")
    (theme_dir / "sub").mkdir()

    assert [p.name for p in themes.theme_files()] == ["A.jpg", "b.png", "c.GIF"]


def test_theme_files_missing_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(themes, "THEME_DIR", tmp_path / "nope")
    assert themes.theme_files() == []


def test_current_theme(theme_dir, addon_mgr):
    assert themes.current_theme() == ""  # nothing configured

    _touch(theme_dir, "a.png")
    config_store.set_cfg(theme="a.png")
    assert themes.current_theme() == "a.png"

    config_store.set_cfg(theme="ghost.png")  # configured but file missing
    assert themes.current_theme() == ""


def test_import_image_copies_bytes(theme_dir, tmp_path):
    src = tmp_path / "photo.jpg"
    src.write_bytes(b"jpeg-bytes")
    dest = themes.import_image(src)
    assert dest.parent == theme_dir
    assert dest.read_bytes() == b"jpeg-bytes"


def test_import_image_avoids_collision(theme_dir, tmp_path):
    _touch(theme_dir, "bg.png", b"old")
    src = tmp_path / "bg.png"
    src.write_bytes(b"new")
    dest = themes.import_image(src)
    assert dest.name == "bg (2).png"
    assert dest.read_bytes() == b"new"
    assert (theme_dir / "bg.png").read_bytes() == b"old"  # untouched


def test_ensure_dir_creates(monkeypatch, tmp_path):
    target = tmp_path / "fresh" / "themes"
    monkeypatch.setattr(themes, "THEME_DIR", target)
    assert themes.ensure_dir() == target
    assert target.is_dir()


def test_delete_image_removes_file(theme_dir):
    _touch(theme_dir, "b.png")
    assert themes.delete_image("b.png") is True
    assert not (theme_dir / "b.png").exists()


def test_delete_image_rejects_bad_names(theme_dir, monkeypatch, tmp_path):
    assert themes.delete_image("") is False
    assert themes.delete_image("ghost.png") is False
    assert themes.delete_image("../outside.png") is False  # traversal blocked
    assert themes.delete_image("/abs/path.png") is False
    # real file elsewhere must not be touched even if it exists
    other = tmp_path / "outside.png"
    other.write_bytes(b"keep")
    monkeypatch.setattr(themes, "THEME_DIR", theme_dir)
    assert themes.delete_image("../outside.png") is False
    assert other.exists()
