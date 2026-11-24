# CSS generation + injection tests (Anki hooks stubbed out).
# Themes are real packages in tmp; get_active is patched to return them.

from pathlib import Path
from typing import Any

import pytest

from theme_store import library, styling
from theme_store.library import Theme


class FakeWebContent:
    def __init__(self):
        self.head = ""


@pytest.fixture
def lib_dir(tmp_path, monkeypatch):
    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    return d


def _theme(
    lib_dir: Path,
    tmp_path: Path,
    filename: str = "a.png",
    name: str = "A",
    opacity: Any = 1.0,
) -> Theme:
    src = tmp_path / filename
    src.write_bytes(b"x")
    return library.create_theme_from_image(src, name=name, opacity=opacity)


def _setup(monkeypatch, theme):
    monkeypatch.setattr(library, "get_active", lambda: theme)


def test_build_css_empty_without_theme(monkeypatch):
    _setup(monkeypatch, None)
    assert styling.build_css() == ""


def test_build_css_contains_url_and_opacity(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path, "Milkyway.png", "Milkyway", 0.5)
    _setup(monkeypatch, theme)
    css = styling.build_css()
    assert f'url("/_addons/theme_store/library/{theme.id}/bg/Milkyway.png")' in css
    assert "opacity: 0.5" in css
    assert "z-index: -99" in css
    assert "pointer-events: none" in css


def test_build_css_quotes_special_chars(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path, "my pic (1).png")
    _setup(monkeypatch, theme)
    assert f"/{theme.id}/bg/my%20pic%20%281%29.png" in styling.build_css()


def test_build_css_clamps_bad_opacity(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)
    for bad, good in [(5, "1.0"), (-3, "0.0"), ("nonsense", "1.0")]:
        theme.settings["opacity"] = bad
        assert f"opacity: {good}" in styling.build_css()


def test_inject_css_appends_style(monkeypatch, lib_dir, tmp_path):
    _setup(monkeypatch, _theme(lib_dir, tmp_path))
    web = FakeWebContent()
    styling.inject_css(web, context=None)
    assert "<style>" in web.head
    assert "background-image" in web.head


def test_inject_css_leaves_head_alone_without_theme(monkeypatch):
    _setup(monkeypatch, None)
    web = FakeWebContent()
    styling.inject_css(web, context=None)
    assert web.head == ""


def test_build_css_empty_without_background(monkeypatch, lib_dir, tmp_path):
    theme = library.create_theme("Blank")
    library.set_active_id(theme.id)
    assert styling.build_css() == ""
