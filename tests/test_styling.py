# CSS generation + injection tests (Anki hooks stubbed out).

from typing import Any

from simple_theme import config_store, styling, themes


class FakeWebContent:
    def __init__(self):
        self.head = ""


def _setup(monkeypatch, theme, opacity: Any = 1.0):
    monkeypatch.setattr(themes, "current_theme", lambda: theme)
    monkeypatch.setattr(
        config_store, "get_cfg", lambda: {"theme": theme, "opacity": opacity}
    )


def test_build_css_empty_without_theme(monkeypatch):
    _setup(monkeypatch, "")
    assert styling.build_css() == ""


def test_build_css_contains_url_and_opacity(monkeypatch):
    _setup(monkeypatch, "Milkyway.png", 0.5)
    css = styling.build_css()
    assert 'url("/_addons/simple_theme/themes/Milkyway.png")' in css
    assert "opacity: 0.5" in css
    assert "z-index: -99" in css
    assert "pointer-events: none" in css


def test_build_css_quotes_special_chars(monkeypatch):
    _setup(monkeypatch, "my pic (1).png")
    assert "my%20pic%20%281%29.png" in styling.build_css()


def test_build_css_clamps_bad_opacity(monkeypatch):
    _setup(monkeypatch, "a.png", 5)
    assert "opacity: 1.0" in styling.build_css()
    _setup(monkeypatch, "a.png", -3)
    assert "opacity: 0.0" in styling.build_css()
    _setup(monkeypatch, "a.png", "nonsense")
    assert "opacity: 1.0" in styling.build_css()


def test_inject_css_appends_style(monkeypatch):
    _setup(monkeypatch, "a.png")
    web = FakeWebContent()
    styling.inject_css(web, context=None)
    assert "<style>" in web.head
    assert "background-image" in web.head


def test_inject_css_leaves_head_alone_without_theme(monkeypatch):
    _setup(monkeypatch, "")
    web = FakeWebContent()
    styling.inject_css(web, context=None)
    assert web.head == ""
