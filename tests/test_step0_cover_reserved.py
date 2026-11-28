# Step 0 — reserved cover API (NOTES.md #9).
# cover UI ยังไม่มี (ตามคำสั่ง: ห้ามเพิ่มฟีเจอร์) แต่ library รองรับแล้ว
# เทสต์นี้ล็อกพฤติกรรมเดิมไว้กันลบผิดตอน X-01.

import pytest

from theme_store import library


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


def test_cover_rel_and_category_reserved(lib_dir, tmp_path, addon_mgr):
    # CATEGORY_COVER ต้องคงอยู่และชี้ preview/ (reserved for cover UI)
    assert library.SLOT_DIRS["cover"] == "preview"
    assert library.CATEGORY_COVER == "preview"

    theme = library.create_theme("Blank")
    assert theme.cover_rel == ""
    assert theme.cover_path is None

    src = _make_src(tmp_path, "cover.jpg", b"cover")
    with_cover = library.set_cover(theme.id, src)
    assert with_cover is not None
    assert with_cover.cover_rel == "preview/cover.jpg"
    assert with_cover.cover_path is not None
    assert with_cover.cover_path.read_bytes() == b"cover"
