# CSS generation + injection tests (Anki hooks stubbed out).
# Themes are real packages in tmp; get_active is patched to return them.

from pathlib import Path
from typing import Any

import pytest

from theme_store import library, styling
from theme_store.const import AREA_TOOLBAR, AREA_TOOLBAR_BOTTOM
from theme_store.library import Theme


class FakeWebContent:
    def __init__(self):
        self.head = ""


def _make_src(tmp_path, name="a.png", content=b"x"):
    src = tmp_path / name
    src.write_bytes(content)
    return src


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
    assert f'url("/_addons/theme_store/user_files/library/{theme.id}/bg/Milkyway.png")' in css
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


def test_build_css_blur_and_fit(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)
    css = styling.build_css()
    assert "background-size: cover" in css
    assert "filter: blur(0px)" in css

    theme.settings["blur"] = 99
    theme.settings["background_fit"] = "contain"
    css = styling.build_css()
    assert "background-size: contain" in css
    assert "filter: blur(20px)" in css

    theme.settings["background_fit"] = "fill"  # stretch full page
    assert "background-size: 100% 100%" in styling.build_css()

    theme.settings["background_fit"] = "stretch"  # unknown -> cover
    assert "background-size: cover" in styling.build_css()


def _toolbar_context(name, module="aqt.toolbar"):
    cls = type(name, (), {})
    cls.__module__ = module
    return cls()


def test_build_css_skips_toolbars_when_main_only(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)
    assert theme.background_areas == "main"  # the default

    assert styling.build_css(theme) != ""
    assert styling.build_css(theme, AREA_TOOLBAR) == ""
    assert styling.build_css(theme, AREA_TOOLBAR_BOTTOM) == ""

    theme.settings["background_areas"] = "all"
    assert styling.build_css(theme, AREA_TOOLBAR) != ""
    assert styling.build_css(theme, AREA_TOOLBAR_BOTTOM) != ""


def test_area_image_overrides_main(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path, "main.png")
    _setup(monkeypatch, theme)
    theme.settings["background_areas"] = "main"  # toolbars plain by default
    library.save_theme(theme)
    src = tmp_path / "tb.png"
    src.write_bytes(b"tb")
    library.set_toolbar(theme.id, src)
    theme = library.get_theme(theme.id)

    # Own toolbar image shows even with "Show on = main".
    css = styling.build_css(theme, AREA_TOOLBAR)
    assert "tb.png" in css
    assert "main.png" not in css
    # Bottom bar has no own image and main is main-only -> plain.
    assert styling.build_css(theme, AREA_TOOLBAR_BOTTOM) == ""

    # Toolbar image off -> plain again (main stays main-only).
    library.set_image_enabled(theme.id, "toolbar", False)
    theme = library.get_theme(theme.id)
    assert styling.build_css(theme, AREA_TOOLBAR) == ""

    # With "Show on = all", the unset bottom bar inherits the main image.
    theme.settings["background_areas"] = "all"
    library.save_theme(theme)
    theme = library.get_theme(theme.id)
    assert "main.png" in styling.build_css(theme, AREA_TOOLBAR_BOTTOM)
    assert "main.png" in styling.build_css(theme, AREA_TOOLBAR)


def test_area_effects_inherit_from_main(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)
    theme.settings["background_areas"] = "all"
    theme.settings["opacity"] = 0.4
    theme.settings["blur"] = 5
    theme.settings["background_fit"] = "contain"
    library.save_theme(theme)
    theme = library.get_theme(theme.id)

    css = styling.build_css(theme, AREA_TOOLBAR)
    assert "opacity: 0.4" in css  # inherited from main
    assert "blur(5px)" in css
    assert "background-size: contain" in css

    theme.settings["areas"] = {"toolbar": {"opacity": 0.9, "blur": 0, "fit": "fill"}}
    css = styling.build_css(theme, AREA_TOOLBAR)
    assert "opacity: 0.9" in css  # own override
    assert "blur(0px)" in css
    assert "background-size: 100% 100%" in css


def test_inject_css_skips_background_on_toolbars(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)

    web = FakeWebContent()
    web.css = []
    styling.inject_css(web, _toolbar_context("TopToolbar"))
    assert "body::before" not in web.head  # no background on toolbars

    web2 = FakeWebContent()
    web2.css = []
    styling.inject_css(web2, None)
    assert "body::before" in web2.head  # main view keeps it


def test_inject_css_detects_real_toolbar_contexts(monkeypatch, lib_dir, tmp_path):
    """Context class names observed in a live Anki session."""
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)
    assert theme.background_areas == "main"

    web = FakeWebContent()
    web.css = []
    styling.inject_css(web, _toolbar_context("TopToolbar"))
    assert "body::before" not in web.head

    web = FakeWebContent()
    web.css = []
    styling.inject_css(
        web, _toolbar_context("DeckBrowserBottomBar", "aqt.deckbrowser")
    )
    assert "body::before" not in web.head

    web = FakeWebContent()
    web.css = []
    styling.inject_css(web, _toolbar_context("DeckBrowser", "aqt.deckbrowser"))
    assert "body::before" in web.head  # main deck view keeps it


def test_custom_css_named_toolbar_does_not_misclassify_main(
    monkeypatch, lib_dir, tmp_path
):
    """A theme stylesheet 'toolbar.css' must not make a main page toolbar-like."""
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)
    theme.settings["background_areas"] = "all"
    library.save_theme(theme)
    theme.settings["css_enabled"] = True
    library.add_css_file(theme.id, "toolbar")
    theme = library.get_theme(theme.id)
    _setup(monkeypatch, theme)

    web = FakeWebContent()
    web.css = ["css/deckbrowser.css"]  # stock list BEFORE theme URLs
    styling.inject_css(web, None)
    assert "body::before" in web.head  # still treated as the main page


def _toolbar_page(css_name):
    web = FakeWebContent()
    web.css = [f"css/{css_name}"]
    return web


def test_inject_css_detects_toolbars_by_stylesheet(monkeypatch, lib_dir, tmp_path):
    """Real Anki toolbar pages load toolbar.css / toolbar-bottom.css."""
    theme = _theme(lib_dir, tmp_path)
    _setup(monkeypatch, theme)
    assert theme.background_areas == "main"

    # No context object at all — the stylesheet alone must be enough.
    for css_name in ("toolbar.css", "toolbar-bottom.css"):
        web = _toolbar_page(css_name)
        styling.inject_css(web, None)
        assert "body::before" not in web.head, css_name

    web = _toolbar_page("deckbrowser.css")
    styling.inject_css(web, None)
    assert "body::before" in web.head

    theme.settings["background_areas"] = "all"
    web = _toolbar_page("toolbar.css")
    styling.inject_css(web, None)
    assert "body::before" in web.head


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


def test_inject_css_appends_matching_theme_css(monkeypatch, lib_dir, tmp_path):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.add_css_file(theme.id, "reviewer")
    library.add_css_file(theme.id, "toolbar")
    library.set_active_id(theme.id)

    class FakeWeb:
        css = ["css/reviewer.css", "other.css"]
        head = ""

    web = FakeWeb()
    styling.inject_css(web, context=None)
    assert any("library/" in u and "css/reviewer.css" in u for u in web.css)
    assert not any("toolbar.css" in u for u in web.css)  # page lacks it


def test_inject_css_skipped_when_disabled(monkeypatch, lib_dir, tmp_path):
    theme = library.create_theme_from_image(_make_src(tmp_path))
    library.add_css_file(theme.id, "reviewer")
    library.set_css_enabled(theme.id, False)
    library.set_active_id(theme.id)

    class FakeWeb:
        css = ["css/reviewer.css"]
        head = ""

    web = FakeWeb()
    styling.inject_css(web, context=None)
    assert web.css == ["css/reviewer.css"]


def test_gear_css_empty_without_gear(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    library.set_active_id(theme.id)
    assert styling.gear_url(theme) == ""
    assert styling.build_gear_css() == ""


def test_gear_css_overrides_gears_class(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    gear_src = tmp_path / "gears.png"
    gear_src.write_bytes(b"g")
    library.set_gear(theme.id, gear_src)
    stored = library.get_theme(theme.id)
    assert stored is not None
    library.set_active_id(theme.id)

    url = styling.gear_url(stored)
    assert f"/library/{theme.id}/gear/gears.png" in url
    css = styling.build_gear_css()
    assert "img.gears" in css
    assert f'content: url("{url}")' in css
    # Anki inverts .gears in night mode — reset it so the file shows as-is.
    assert "filter: none" in css
    # Anki dims every .gears to opacity .5 — custom icon stays full bright.
    assert "opacity: 1" in css

    class FakeWeb:
        css = []
        head = ""

    web = FakeWeb()
    styling.inject_css(web, context=None)
    assert "img.gears" in web.head
    assert "background-image" in web.head  # background still injected


def test_disabled_background_skips_css(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    library.set_active_id(theme.id)
    assert "background-image" in styling.build_css()

    library.set_image_enabled(theme.id, "background", False)
    assert styling.build_css() == ""

    class FakeWeb:
        css = []
        head = ""

    web = FakeWeb()
    styling.inject_css(web, context=None)
    assert "background-image" not in web.head


def test_disabled_gear_skips_css(monkeypatch, lib_dir, tmp_path):
    theme = _theme(lib_dir, tmp_path)
    gear_src = tmp_path / "gears.png"
    gear_src.write_bytes(b"g")
    library.set_gear(theme.id, gear_src)
    library.set_active_id(theme.id)
    assert "img.gears" in styling.build_gear_css()

    library.set_image_enabled(theme.id, "gear", False)
    assert styling.build_gear_css() == ""


def test_build_css_with_huge_settings_does_not_raise(monkeypatch, lib_dir, tmp_path):
    # R1-P0-1 integration: crafted theme.json values must clamp, not crash inject.
    theme = _theme(lib_dir, tmp_path)
    theme.settings["opacity"] = 10**1000
    theme.settings["blur"] = 10**1000
    library.save_theme(theme)
    monkeypatch.setattr(library, "get_active", lambda: theme)
    css = styling.build_css()
    assert "opacity: 1.0" in css
    assert "blur(20px)" in css
