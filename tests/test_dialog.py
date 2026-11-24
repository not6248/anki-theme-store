# Settings-window tests — Qt widgets are faked, logic is real.
# dialog.* names are monkeypatched with fakes; aqt stays stubbed.
#
# NOTE: cast() below is deliberate — pyright sees the real Qt types from
# typings/, while at runtime these are our fakes. cast documents exactly
# where tests peek at fake-only internals (rows/text/pixmap).

from pathlib import Path
from typing import cast

import pytest

from simple_theme import actions, config_store, dialog, library


class FakeSignal:
    def __init__(self):
        self._cbs = []

    def connect(self, cb):
        self._cbs.append(cb)

    def emit(self, *args):
        for cb in list(self._cbs):
            cb(*args)


class FakeDialogBase:
    def __init__(self, parent=None):
        self.parent = parent
        self.destroyed = FakeSignal()
        self.title = ""
        self.shown = False

    def setWindowTitle(self, title):
        self.title = title

    def setLayout(self, layout):
        self.layout = layout

    def resize(self, w, h):
        self.size = (w, h)

    def show(self):
        self.shown = True

    def raise_(self):
        pass

    def activateWindow(self):
        pass

    def accept(self):
        self.accepted = True


class FakeLayout:
    def __init__(self, parent=None):
        self.children = []

    def addWidget(self, widget, stretch=0):
        self.children.append(widget)

    def addLayout(self, layout):
        self.children.append(layout)


class FakeList:
    def __init__(self, parent=None):
        self.rows = []
        self._row = -1
        self._blocked = False
        self.currentRowChanged = FakeSignal()

    def clear(self):
        self.rows.clear()

    def addItem(self, text):
        self.rows.append(text)

    def blockSignals(self, block):
        self._blocked = block
        return True

    def setCurrentRow(self, row):
        self._row = row
        if not self._blocked:
            self.currentRowChanged.emit(row)

    def currentRow(self):
        return self._row


class FakeLabel:
    def __init__(self, text="", parent=None):
        self.text = text
        self.pixmap = None

    def setText(self, text):
        self.text = text

    def setPixmap(self, pixmap):
        self.pixmap = pixmap

    def setMinimumSize(self, w, h):
        self.min_size = (w, h)


class FakeSlider:
    def __init__(self, parent=None):
        self._value = 0
        self._blocked = False
        self._orientation = None
        self.valueChanged = FakeSignal()

    def setRange(self, lo, hi):
        self.range = (lo, hi)

    def setOrientation(self, orientation):
        self._orientation = orientation

    def orientation(self):
        return self._orientation

    def setValue(self, value):
        self._value = value
        if not self._blocked:
            self.valueChanged.emit(value)

    def value(self):
        return self._value

    def blockSignals(self, block):
        self._blocked = block
        return True


class FakeSpin:
    def __init__(self, parent=None):
        self._value = 0
        self._blocked = False
        self.suffix = ""
        self.valueChanged = FakeSignal()

    def setRange(self, lo, hi):
        self.range = (lo, hi)

    def setSuffix(self, suffix):
        self.suffix = suffix

    def setValue(self, value):
        self._value = value
        if not self._blocked:
            self.valueChanged.emit(value)

    def value(self):
        return self._value

    def blockSignals(self, block):
        self._blocked = block
        return True


class FakeButton:
    def __init__(self, text="", parent=None):
        self.text = text
        self._enabled = True
        self.clicked = FakeSignal()

    def setEnabled(self, enabled):
        self._enabled = enabled

    def isEnabled(self):
        return self._enabled


class FakePixmap:
    def __init__(self, path=""):
        self.path = path

    def isNull(self):
        return False

    def scaled(self, w, h, aspect, mode):
        self.scaled_args = (w, h, aspect, mode)
        return self


class FakeAspect:
    KeepAspectRatio = "keep"


class FakeTransform:
    SmoothTransformation = "smooth"


class FakeOrientation:
    Horizontal = "horizontal"
    Vertical = "vertical"


class FakeQt:
    AspectRatioMode = FakeAspect
    TransformationMode = FakeTransform
    Orientation = FakeOrientation


@pytest.fixture
def fake_qt(monkeypatch):
    """Swap the stubbed Qt classes for fakes, then reload dialog so the
    SettingsDialog base class binds to the fakes (subclassing binds the
    base at class-creation time — patching the name later has no effect)."""
    import importlib
    import sys

    import simple_theme.dialog as dlg_mod

    stub_qt = sys.modules["aqt.qt"]
    fakes = {
        "QDialog": FakeDialogBase,
        "QVBoxLayout": FakeLayout,
        "QHBoxLayout": FakeLayout,
        "QLabel": FakeLabel,
        "QListWidget": FakeList,
        "QSlider": FakeSlider,
        "QSpinBox": FakeSpin,
        "QPushButton": FakeButton,
        "QPixmap": FakePixmap,
        "Qt": FakeQt,
    }
    for name, fake in fakes.items():
        monkeypatch.setattr(stub_qt, name, fake, raising=False)
    importlib.reload(dlg_mod)
    return dlg_mod


@pytest.fixture
def lib_dir(tmp_path, monkeypatch):
    from simple_theme import library

    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    src = tmp_path / "b.png"
    src.write_bytes(b"x")
    theme = library.create_theme_from_image(src, name="B")
    return d, theme


@pytest.fixture(autouse=True)
def clean_singleton():
    dialog._instance = None
    yield
    dialog._instance = None


def _open(addon_mgr, lib_dir, active=True, opacity=0.8):
    from simple_theme import library

    _, theme = lib_dir
    if active:
        library.set_active_id(theme.id)
    theme.settings["opacity"] = opacity
    library.save_theme(theme)
    return dialog.show_settings(), theme


def test_show_builds_rows_and_selects_current(addon_mgr, fake_qt, lib_dir):
    dlg, theme = _open(addon_mgr, lib_dir)

    assert cast(FakeList, dlg.theme_list).rows == [dialog.DEFAULT_LABEL, "B"]
    assert dlg.theme_list.currentRow() == 1
    assert dlg.opacity_slider.value() == 80
    assert cast(FakeSpin, dlg.opacity_spin).value() == 80
    assert dlg.opacity_slider.orientation() == "horizontal"
    assert cast(FakeLabel, dlg.preview).pixmap is not None  # preview of b.png


def test_show_with_no_theme_selects_default(addon_mgr, fake_qt, lib_dir):
    from simple_theme import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    assert dlg.theme_list.currentRow() == 0
    assert cast(FakeLabel, dlg.preview).text == dialog.DEFAULT_LABEL


def test_row_change_applies_silently(addon_mgr, fake_qt, lib_dir, monkeypatch):
    applied = []
    monkeypatch.setattr(actions, "set_theme", lambda tid: applied.append(tid))
    dlg, theme = _open(addon_mgr, lib_dir)

    dlg.theme_list.setCurrentRow(0)
    dlg.theme_list.setCurrentRow(1)

    assert applied == ["", theme.id]


def test_slider_change_updates_opacity(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda v: seen.append(v))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_slider.setValue(50)

    assert seen == [0.5]
    assert cast(FakeSpin, dlg.opacity_spin).value() == 50  # synced


def test_spin_change_updates_opacity(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda v: seen.append(v))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_spin.setValue(25)

    assert seen == [0.25]
    assert dlg.opacity_slider.value() == 25  # synced


def test_restore_button(addon_mgr, fake_qt, lib_dir, monkeypatch):
    called = []
    monkeypatch.setattr(actions, "restore_default", lambda: called.append(True))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.btn_restore.clicked.emit()

    assert called == [True]
    assert cast(FakeList, dlg.theme_list).rows == [dialog.DEFAULT_LABEL, "B"]


def test_add_button(addon_mgr, fake_qt, lib_dir, monkeypatch):
    called = []
    monkeypatch.setattr(actions, "add_theme_image", lambda: called.append(True))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.btn_add.clicked.emit()

    assert called == [True]


def test_export_button_exports_selected(addon_mgr, fake_qt, lib_dir, monkeypatch):
    called = []
    monkeypatch.setattr(
        actions, "export_theme_file", lambda tid: called.append(tid) or Path("x")
    )
    dlg, theme = _open(addon_mgr, lib_dir)

    dlg.btn_export.clicked.emit()

    assert called == [theme.id]


def test_export_button_with_default_row_warns(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    from simple_theme import library

    called = []
    monkeypatch.setattr(
        actions, "export_theme_file", lambda tid: called.append(tid)
    )
    library.set_active_id("")
    dlg = dialog.show_settings()

    dlg.btn_export.clicked.emit()

    assert called == [""]  # dialog passes "", action shows "select first"


def test_import_button_refreshes_after_import(
    addon_mgr, fake_qt, lib_dir, monkeypatch, tmp_path
):
    from simple_theme import bundle as bundle_mod
    from simple_theme import library

    monkeypatch.setattr(
        actions, "import_theme_file", lambda: bundle_mod.ImportReport()
    )
    dlg, _ = _open(addon_mgr, lib_dir)
    src = tmp_path / "new.png"
    src.write_bytes(b"n")
    library.create_theme_from_image(src, name="New")

    dlg.btn_import.clicked.emit()

    assert cast(FakeList, dlg.theme_list).rows == [
        dialog.DEFAULT_LABEL,
        "B",
        "New",
    ]


def test_singleton_reused_and_refreshed(addon_mgr, fake_qt, lib_dir, tmp_path):
    from simple_theme import library

    first, _ = _open(addon_mgr, lib_dir)
    src = tmp_path / "c.png"
    src.write_bytes(b"y")
    library.create_theme_from_image(src, name="C")

    second = dialog.show_settings()

    assert second is first
    assert cast(FakeList, second.theme_list).rows == [
        dialog.DEFAULT_LABEL,
        "B",
        "C",
    ]


def test_destroyed_clears_singleton(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)
    dlg.destroyed.emit()
    assert dialog._instance is None
    assert dialog.show_settings() is not dlg


def test_delete_button_disabled_on_default_row(addon_mgr, fake_qt, lib_dir):
    from simple_theme import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    assert dlg.btn_delete.isEnabled() is False

    dlg.theme_list.setCurrentRow(1)

    assert dlg.btn_delete.isEnabled() is True


def test_delete_button_confirmed_removes_file(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)
    dlg, theme = _open(addon_mgr, lib_dir)
    d, _ = lib_dir

    dlg.btn_delete.clicked.emit()

    assert not (d / theme.id).exists()
    assert library.get_active_id() == ""  # active theme was cleared
    assert cast(FakeList, dlg.theme_list).rows == [dialog.DEFAULT_LABEL]


def test_delete_button_cancelled_keeps_file(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from simple_theme import library

    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)
    dlg, theme = _open(addon_mgr, lib_dir)
    d, _ = lib_dir

    dlg.btn_delete.clicked.emit()

    assert (d / theme.id).exists()
    assert library.get_active_id() == theme.id


def test_delete_button_on_default_row_does_nothing(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    asked = []
    monkeypatch.setattr(
        actions, "askUser", lambda *a, **k: asked.append(True) or True
    )
    from simple_theme import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    dlg.btn_delete.clicked.emit()

    assert asked == []
