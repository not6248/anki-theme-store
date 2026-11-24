# Menu tests — the Tools menu lists exactly the files on disk and each
# entry fires with its own filename (guards the loop-closure pitfall).

from collections.abc import Callable
from pathlib import Path

from simple_theme import actions, menu as menu_module, themes


class FakeAction:
    def __init__(self, text, parent=None):
        self.text = text
        self.parent = parent
        self.checkable = False
        self.checked = False
        self.enabled = True
        self.triggered = self  # QAction.triggered.connect(...) support
        self._cb: Callable[[], None] | None = None

    def connect(self, cb):
        self._cb = cb

    def setCheckable(self, v):
        self.checkable = v

    def setChecked(self, v):
        self.checked = v

    def setEnabled(self, v):
        self.enabled = v

    def fire(self):
        assert self._cb is not None
        self._cb()


class FakeMenu:
    def __init__(self):
        self.items: list = []
        self.separators = 0

    def clear(self):
        self.items.clear()
        self.separators = 0

    def addAction(self, action):
        self.items.append(action)
        return action

    def addSeparator(self):
        self.separators += 1


def _rebuild_with(monkeypatch, files, active):
    monkeypatch.setattr(menu_module, "QAction", FakeAction)
    monkeypatch.setattr(themes, "theme_files", lambda: [Path(f) for f in files])
    monkeypatch.setattr(themes, "current_theme", lambda: active)
    menu = FakeMenu()
    menu_module._rebuild(menu)
    return menu


def test_rebuild_empty_shows_placeholder_and_disables_restore(monkeypatch):
    menu = _rebuild_with(monkeypatch, [], "")

    texts = [i.text for i in menu.items]
    assert texts[0] == "Add theme image..."
    assert "(no themes yet)" in texts
    assert menu.separators == 2

    placeholder = next(i for i in menu.items if i.text == "(no themes yet)")
    assert placeholder.enabled is False
    restore = next(i for i in menu.items if i.text == "Restore default")
    assert restore.enabled is False


def test_rebuild_lists_themes_and_marks_active(monkeypatch):
    # NOTE: _rebuild keeps input order; sorting happens in theme_files(),
    # so feed it pre-sorted like the real caller does.
    menu = _rebuild_with(monkeypatch, ["A.jpg", "b.png"], "b.png")

    texts = [i.text for i in menu.items]
    assert texts == [
        "Add theme image...",
        "A",
        "b",
        "Restore default",
        "Open theme folder",
    ]

    by_text = {i.text: i for i in menu.items}
    assert by_text["A"].checkable and by_text["b"].checkable
    assert by_text["b"].checked is True
    assert by_text["A"].checked is False
    assert by_text["Restore default"].enabled is True


def test_theme_entry_fires_with_its_own_filename(monkeypatch):
    menu = _rebuild_with(monkeypatch, ["b.png", "A.jpg"], "")

    applied = []
    monkeypatch.setattr(actions, "apply_theme", lambda name: applied.append(name))

    by_text = {i.text: i for i in menu.items}
    by_text["A"].fire()
    by_text["b"].fire()

    assert applied == ["A.jpg", "b.png"]


def test_restore_entry_calls_restore_default(monkeypatch):
    # NOTE: _rebuild binds actions.restore_default at connect time,
    # so the patch must be in place BEFORE rebuilding.
    called = []
    monkeypatch.setattr(actions, "restore_default", lambda: called.append(True))
    menu = _rebuild_with(monkeypatch, ["b.png"], "b.png")

    by_text = {i.text: i for i in menu.items}
    by_text["Restore default"].fire()

    assert called == [True]
