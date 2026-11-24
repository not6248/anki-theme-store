# Action tests — state change -> redraw -> notify, with UI stubbed.
# Theme packages are real (in tmp), Anki parts are stubbed.

from pathlib import Path

import pytest

from theme_store import actions, config_store, library
from theme_store.const import ADDON


def _opacity(theme_id):
    loaded = library.get_theme(theme_id)
    assert loaded is not None
    return loaded.opacity


@pytest.fixture
def lib_dir(tmp_path, monkeypatch):
    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    return d


def _make_theme(lib_dir, filename="a.png", name="A", opacity=1.0):
    src = lib_dir.parent / filename
    src.write_bytes(b"img")
    return library.create_theme_from_image(src, name=name, opacity=opacity)


def test_apply_theme_writes_config_redraws_and_notifies(
    addon_mgr, lib_dir, monkeypatch
):
    theme = _make_theme(lib_dir, "Milkyway.png", name="Milkyway")
    redrawn = []
    noticed = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    actions.apply_theme(theme.id)

    assert addon_mgr.getConfig(ADDON)["active_theme"] == theme.id
    assert redrawn == [True]
    assert noticed == ["Theme applied: Milkyway"]


def test_apply_theme_unknown_id_does_nothing(addon_mgr, lib_dir, monkeypatch):
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.apply_theme("nope")

    assert config_store.get_cfg()["active_theme"] == ""
    assert redrawn == []


def test_restore_default_clears_theme(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir)
    config_store.set_cfg(active_theme=theme.id)
    redrawn = []
    noticed = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    actions.restore_default()

    assert addon_mgr.getConfig(ADDON)["active_theme"] == ""
    assert redrawn == [True]
    assert noticed == ["Restored default (no background)"]


def test_add_theme_image_cancel_does_nothing(addon_mgr, lib_dir, monkeypatch):
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: ("", "")
    )

    actions.add_theme_image()

    assert library.list_themes() == []
    assert config_store.get_cfg()["active_theme"] == ""


def test_add_theme_image_imports_and_applies(addon_mgr, lib_dir, monkeypatch, tmp_path):
    src = tmp_path / "sunset.jpg"
    src.write_bytes(b"img")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(src), "")
    )
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: None)

    actions.add_theme_image()

    themes = library.list_themes()
    assert len(themes) == 1
    assert (themes[0].dir / "bg" / "sunset.jpg").read_bytes() == b"img"
    assert addon_mgr.getConfig(ADDON)["active_theme"] == themes[0].id
    assert redrawn == [True]


def test_set_theme_is_silent(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir)
    redrawn = []
    noticed = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: noticed.append(a))

    actions.set_theme(theme.id)

    assert addon_mgr.getConfig(ADDON)["active_theme"] == theme.id
    assert redrawn == [True]
    assert noticed == []


def test_set_opacity_clamps_and_saves(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, opacity=1.0)
    library.set_active_id(theme.id)
    monkeypatch.setattr(actions, "redraw", lambda: None)

    actions.set_opacity(5)
    assert _opacity(theme.id) == 1.0
    actions.set_opacity(-1)
    assert _opacity(theme.id) == 0.0
    actions.set_opacity(0.25)
    assert _opacity(theme.id) == 0.25


def test_set_opacity_without_active_theme_does_nothing(
    addon_mgr, lib_dir, monkeypatch
):
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_opacity(0.5)

    assert redrawn == []


def test_open_settings_window_delegates_to_dialog(addon_mgr, monkeypatch):
    from theme_store import dialog as dialog_mod

    shown = []
    monkeypatch.setattr(dialog_mod, "show_settings", lambda: shown.append(True))

    actions.open_settings_window()

    assert shown == [True]


def test_delete_theme_confirmed_removes_active(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    library.set_active_id(theme.id)
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)

    assert actions.delete_theme(theme.id) is True

    assert not (lib_dir / theme.id).exists()
    assert config_store.get_cfg()["active_theme"] == ""


def test_delete_theme_keeps_other_active(addon_mgr, lib_dir, monkeypatch):
    a = _make_theme(lib_dir, "a.png", name="A")
    b = _make_theme(lib_dir, "b.png", name="B")
    library.set_active_id(b.id)
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)

    assert actions.delete_theme(a.id) is True

    assert not (lib_dir / a.id).exists()
    assert config_store.get_cfg()["active_theme"] == b.id  # untouched


def test_delete_theme_cancelled_or_empty(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)

    assert actions.delete_theme(theme.id) is False
    assert actions.delete_theme("") is False
    assert (lib_dir / theme.id).exists()


def test_delete_theme_unknown_id_is_silent(addon_mgr, lib_dir, monkeypatch):
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: noticed.append(a))

    assert actions.delete_theme("ghost") is False
    assert noticed == []  # nothing to confirm, nothing to report


def test_open_theme_folder_opens_library(addon_mgr, lib_dir, monkeypatch):
    opened = []
    monkeypatch.setattr(actions, "openFolder", lambda p: opened.append(p))

    actions.open_theme_folder()

    assert opened == [str(lib_dir)]


def test_export_theme_cancel_or_unknown(addon_mgr, lib_dir, monkeypatch, tmp_path):
    theme = _make_theme(lib_dir)
    monkeypatch.setattr(
        actions.QFileDialog, "getSaveFileName", lambda *a, **k: ("", "")
    )
    assert actions.export_theme_file(theme.id) is None  # cancelled

    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: noticed.append(a))
    assert actions.export_theme_file("ghost") is None  # unknown id
    assert len(noticed) == 1


def test_export_theme_writes_bundle(addon_mgr, lib_dir, monkeypatch, tmp_path):
    import zipfile

    theme = _make_theme(lib_dir, "sunset.jpg", name="Sunset")
    dest = tmp_path / "share" / "sunset.atheme"
    monkeypatch.setattr(
        actions.QFileDialog, "getSaveFileName", lambda *a, **k: (str(dest), "")
    )
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: noticed.append(a))

    out = actions.export_theme_file(theme.id)

    assert out == dest and dest.is_file()
    with zipfile.ZipFile(dest) as zf:
        assert "manifest.json" in zf.namelist()
    assert len(noticed) == 1


def test_import_theme_cancel(addon_mgr, lib_dir, monkeypatch):
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: ("", "")
    )
    assert actions.import_theme_file() is None


def test_import_theme_failure_notifies(addon_mgr, lib_dir, monkeypatch, tmp_path):
    bad = tmp_path / "bad.atheme"
    bad.write_bytes(b"nope")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), "")
    )
    noticed = []
    monkeypatch.setattr(
        actions, "showInfo", lambda msg, parent=None: noticed.append(msg)
    )

    assert actions.import_theme_file() is None
    assert any("Import failed" in msg for msg in noticed)


def test_import_theme_success_activates_first(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    from theme_store import bundle as bundle_mod

    theme = _make_theme(lib_dir, "sunset.jpg", name="Sunset")
    pack = bundle_mod.export_theme(theme.id, tmp_path / "s.atheme")
    library.delete_theme(theme.id)
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(pack), "")
    )
    noticed = []
    monkeypatch.setattr(
        actions, "showInfo", lambda msg, parent=None: noticed.append(msg)
    )

    report = actions.import_theme_file()

    assert report is not None and len(report.imported) == 1
    assert config_store.get_cfg()["active_theme"] == report.imported[0]
    assert any("Installed" in msg for msg in noticed)


def test_delete_theme_failure_notifies(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library as library_mod

    theme = _make_theme(lib_dir)
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)
    monkeypatch.setattr(library_mod, "delete_theme", lambda tid: False)
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: noticed.append(a))

    assert actions.delete_theme(theme.id) is False
    assert len(noticed) == 1


def test_rename_theme_via_dialog(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir, "a.png", name="A")
    monkeypatch.setattr(actions, "getText", lambda *a, **k: ("B", 1))
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    renamed = actions.rename_theme(theme.id)

    assert renamed is not None and renamed.name == "B"
    stored = library.get_theme(theme.id)
    assert stored is not None and stored.name == "B"
    assert redrawn == [True]


def test_rename_theme_cancel_or_blank(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir, "a.png", name="A")
    monkeypatch.setattr(actions, "getText", lambda *a, **k: ("", 0))
    assert actions.rename_theme(theme.id) is None
    monkeypatch.setattr(actions, "getText", lambda *a, **k: ("   ", 1))
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))
    assert actions.rename_theme(theme.id) is None
    assert len(noticed) == 1
    assert actions.rename_theme("ghost") is None
    unchanged = library.get_theme(theme.id)
    assert unchanged is not None and unchanged.name == "A"  # unchanged
