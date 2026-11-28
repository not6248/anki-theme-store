# Pure helper tests — no Anki involved.

import pytest

from theme_store.utils import (
    clamp_blur_px,
    clamp_opacity,
    is_image_file,
    shorten,
    unique_dest_name,
)


@pytest.mark.parametrize(
    "value,expected",
    [
        (1.0, 1.0),
        (0.5, 0.5),
        (0, 0.0),
        ("0.3", 0.3),
        (5, 1.0),  # clamped from above
        (-2, 0.0),  # clamped from below
        ("bad", 1.0),  # invalid -> default
        (None, 1.0),  # invalid -> default
    ],
)
def test_clamp_opacity(value, expected):
    assert clamp_opacity(value) == expected


def test_clamp_opacity_custom_default():
    assert clamp_opacity("bad", default=0.2) == 0.2
    assert clamp_opacity(None, default=99) == 1.0  # default itself clamped


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, 0),
        (5, 5),
        ("7", 7),
        (3.9, 3),
        (99, 20),  # clamped from above
        (-2, 0),  # clamped from below
        ("bad", 0),  # invalid -> default
        (None, 0),  # invalid -> default
    ],
)
def test_clamp_blur_px(value, expected):
    assert clamp_blur_px(value) == expected


def test_is_image_file_accepts_images(tmp_path):
    img = tmp_path / "bg.PNG"
    img.write_bytes(b"x")
    assert is_image_file(img, (".png", ".jpg"))


def test_is_image_file_rejects(tmp_path):
    note = tmp_path / "note.txt"
    note.write_text("hi")
    assert not is_image_file(note, (".png", ".jpg"))

    hidden = tmp_path / ".hidden.png"
    hidden.write_bytes(b"x")
    assert not is_image_file(hidden, (".png",))

    assert not is_image_file(tmp_path / "missing.png", (".png",))  # not on disk
    assert not is_image_file(tmp_path, (".png",))  # a directory, not a file


def test_unique_dest_name_no_collision(tmp_path):
    assert unique_dest_name(tmp_path, "bg.png") == "bg.png"


def test_unique_dest_name_collision(tmp_path):
    (tmp_path / "bg.png").write_bytes(b"x")
    assert unique_dest_name(tmp_path, "bg.png") == "bg (2).png"

    (tmp_path / "bg (2).png").write_bytes(b"x")
    assert unique_dest_name(tmp_path, "bg.png") == "bg (3).png"


def test_unique_dest_name_lowercases_suffix(tmp_path):
    (tmp_path / "bg.PNG").write_bytes(b"x")
    assert unique_dest_name(tmp_path, "bg.PNG") == "bg (2).png"


def test_shorten_keeps_short_text():
    assert shorten("abc", 5) == "abc"
    assert shorten("abcde", 5) == "abcde"
    assert shorten("", 5) == ""


def test_shorten_elides_long_text():
    assert shorten("abcdef", 5) == "abcd\u2026"
    assert len(shorten("x" * 100, 10)) == 10
    assert shorten("x" * 100, 1) == "\u2026"


def test_atomic_write_preserves_original_on_failure(tmp_path, monkeypatch):
    import os

    from theme_store import utils

    dest = tmp_path / "theme.json"
    dest.write_text("original", encoding="utf-8")
    real_replace = os.replace

    def _boom(src, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(os, "replace", _boom)
    try:
        utils.atomic_write_text(dest, "new-content")
    except OSError:
        pass
    else:
        raise AssertionError("should have raised")
    assert dest.read_text(encoding="utf-8") == "original"
    # no tmp leftovers
    assert [p.name for p in tmp_path.iterdir()] == ["theme.json"]
    # success path still works (restore replace)
    monkeypatch.setattr(os, "replace", real_replace)
    utils.atomic_write_text(dest, "new-content")
    assert dest.read_text(encoding="utf-8") == "new-content"


def test_atomic_write_bytes_roundtrip(tmp_path):
    from theme_store import utils

    dest = tmp_path / "a.bin"
    utils.atomic_write_bytes(dest, b"\x00\x01")
    assert dest.read_bytes() == b"\x00\x01"


def test_is_safe_filename_and_rel():
    from theme_store import utils

    assert utils.is_safe_filename("a.png")
    assert not utils.is_safe_filename("../evil.png")
    assert not utils.is_safe_filename("a/b.png")
    assert not utils.is_safe_filename("")
    assert not utils.is_safe_filename("a\\b.png")
    assert utils.is_safe_rel("bg/a.png")
    assert not utils.is_safe_rel("../evil.png")
    assert not utils.is_safe_rel("/abs.png")
    assert not utils.is_safe_rel("")


def test_clamp_rejects_huge_and_nonfinite_without_throw():
    # R1-P0-1: 10**1000 / inf must clamp by sign, never raise OverflowError.
    assert clamp_opacity(10**1000) == 1.0
    assert clamp_opacity(-10**1000) == 0.0
    assert clamp_opacity(float("inf")) == 1.0
    assert clamp_opacity(float("-inf")) == 0.0
    assert clamp_opacity(float("nan")) == 1.0  # nan -> default path
    assert clamp_blur_px(10**1000) == 20
    assert clamp_blur_px(-10**1000) == 0
    assert clamp_blur_px(float("inf")) == 20
    assert clamp_blur_px(float("-inf")) == 0
    assert clamp_blur_px(float("nan")) == 0
    assert clamp_opacity("bad") == 1.0
    assert clamp_blur_px("bad") == 0
