# Action tests — state change -> redraw -> notify, with UI stubbed.

from pathlib import Path

from simple_theme import actions, config_store
from simple_theme.const import ADDON


def test_apply_theme_writes_config_redraws_and_notifies(
    addon_mgr, monkeypatch
):
    redrawn = []
    noticed = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    actions.apply_theme("Milkyway.png")

    assert addon_mgr.getConfig(ADDON)["theme"] == "Milkyway.png"
    assert redrawn == [True]
    assert noticed == ["Theme applied: Milkyway"]


def test_restore_default_clears_theme(addon_mgr, monkeypatch):
    config_store.set_cfg(theme="a.png")
    redrawn = []
    noticed = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    actions.restore_default()

    assert addon_mgr.getConfig(ADDON)["theme"] == ""
    assert redrawn == [True]
    assert noticed == ["Restored default (no background)"]


def test_add_theme_image_cancel_does_nothing(addon_mgr, monkeypatch):
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: ("", "")
    )
    imported = []
    monkeypatch.setattr(
        actions.themes, "import_image", lambda p: imported.append(p) or Path("x")
    )

    actions.add_theme_image()

    assert imported == []
    assert config_store.get_cfg()["theme"] == ""


def test_add_theme_image_imports_and_applies(addon_mgr, monkeypatch, tmp_path):
    src = tmp_path / "sunset.jpg"
    src.write_bytes(b"img")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(src), "")
    )
    dest_dir = tmp_path / "themes"
    monkeypatch.setattr(actions.themes, "THEME_DIR", dest_dir)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: None)

    actions.add_theme_image()

    assert (dest_dir / "sunset.jpg").read_bytes() == b"img"
    assert addon_mgr.getConfig(ADDON)["theme"] == "sunset.jpg"
    assert redrawn == [True]


def test_open_theme_folder_opens_ensure_dir(addon_mgr, monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(actions.themes, "ensure_dir", lambda: tmp_path)
    monkeypatch.setattr(actions, "openFolder", lambda p: opened.append(p))

    actions.open_theme_folder()

    assert opened == [str(tmp_path)]


def test_set_theme_is_silent(addon_mgr, monkeypatch):
    redrawn = []
    noticed = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: noticed.append(a))

    actions.set_theme("a.png")

    assert addon_mgr.getConfig(ADDON)["theme"] == "a.png"
    assert redrawn == [True]
    assert noticed == []


def test_set_opacity_clamps_and_saves(addon_mgr, monkeypatch):
    monkeypatch.setattr(actions, "redraw", lambda: None)

    actions.set_opacity(5)
    assert addon_mgr.getConfig(ADDON)["opacity"] == 1.0
    actions.set_opacity(-1)
    assert addon_mgr.getConfig(ADDON)["opacity"] == 0.0
    actions.set_opacity(0.25)
    assert addon_mgr.getConfig(ADDON)["opacity"] == 0.25


def test_open_settings_window_delegates_to_dialog(addon_mgr, monkeypatch):
    from simple_theme import dialog as dialog_mod

    shown = []
    monkeypatch.setattr(dialog_mod, "show_settings", lambda: shown.append(True))

    actions.open_settings_window()

    assert shown == [True]
