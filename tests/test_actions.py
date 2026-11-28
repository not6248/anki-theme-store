# Action tests — state change -> redraw -> notify, with UI stubbed.
# Theme packages are real (in tmp), Anki parts are stubbed.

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


def test_set_theme_background_copies_and_replaces(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    theme = _make_theme(lib_dir, "a.png", name="A")
    new = tmp_path / "ocean.jpg"
    new.write_bytes(b"ocean")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(new), "")
    )
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    updated = actions.set_theme_background(theme.id)

    assert updated is not None
    assert updated.background_path is not None
    assert updated.background_path.read_bytes() == b"ocean"
    assert updated.assets == {"background": "ocean.jpg"}
    # old loose file cleaned up, no redraw (theme not active)
    assert not (theme.dir / "bg" / "a.png").exists()
    assert redrawn == []
    stored = library.get_theme(theme.id)
    assert stored is not None and stored.background_path is not None
    assert stored.background_path.name == "ocean.jpg"


def test_set_theme_background_redraws_when_active(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    theme = _make_theme(lib_dir, "a.png", name="A")
    library.set_active_id(theme.id)
    new = tmp_path / "ocean.jpg"
    new.write_bytes(b"ocean")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(new), "")
    )
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    assert actions.set_theme_background(theme.id) is not None
    assert redrawn == [True]


def test_set_theme_background_cancel_or_unknown(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    theme = _make_theme(lib_dir, "a.png", name="A")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: ("", "")
    )

    assert actions.set_theme_background(theme.id) is None
    assert actions.set_theme_background("ghost") is None
    assert (theme.dir / "bg" / "a.png").exists()  # untouched


def test_set_theme_background_warns_on_large_file(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    """NOTES #10: >15MB warns (kept as-is) but still sets."""
    theme = _make_theme(lib_dir, "a.png", name="A")
    big = tmp_path / "big.jpg"
    big.write_bytes(b"x" * 20)
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(big), "")
    )
    monkeypatch.setattr(actions, "LARGE_IMAGE_WARN_BYTES", 10)
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))
    monkeypatch.setattr(actions, "redraw", lambda: None)

    updated = actions.set_theme_background(theme.id)

    assert updated is not None
    assert updated.background_path is not None
    assert updated.background_path.read_bytes() == b"x" * 20
    assert any("Large image" in msg for msg in noticed)


def test_set_theme_background_no_warn_on_small_file(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    theme = _make_theme(lib_dir, "a.png", name="A")
    small = tmp_path / "small.jpg"
    small.write_bytes(b"y")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(small), "")
    )
    monkeypatch.setattr(actions, "LARGE_IMAGE_WARN_BYTES", 10 * 1024 * 1024)
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))
    monkeypatch.setattr(actions, "redraw", lambda: None)

    assert actions.set_theme_background(theme.id) is not None
    assert noticed == []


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


def test_add_theme_to_creates_without_activating(addon_mgr, lib_dir, monkeypatch):
    monkeypatch.setattr(actions, "redraw", lambda: None)

    theme = actions.add_theme_to("  Sunset  ")

    assert theme is not None
    assert theme.name == "Sunset"
    assert config_store.get_cfg()["active_theme"] == ""


def test_add_theme_to_rejects_blank(addon_mgr, lib_dir, monkeypatch):
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    assert actions.add_theme_to("   ") is None
    assert len(noticed) == 1
    assert library.list_themes() == []


def test_set_opacity_clamps_and_saves(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, opacity=1.0)
    library.set_active_id(theme.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_opacity(theme.id, 5)
    assert _opacity(theme.id) == 1.0
    actions.set_opacity(theme.id, -1)
    assert _opacity(theme.id) == 0.0
    actions.set_opacity(theme.id, 0.25)
    assert _opacity(theme.id) == 0.25
    assert redrawn == [True, True, True]


def test_set_opacity_inactive_theme_saves_quietly(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    other = _make_theme(lib_dir, "b.png", name="B")
    library.set_active_id(other.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_opacity(theme.id, 0.3)

    assert _opacity(theme.id) == 0.3
    assert redrawn == []  # not active: saved, but no redraw


def test_set_opacity_unknown_theme_does_nothing(addon_mgr, lib_dir, monkeypatch):
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_opacity("ghost", 0.5)

    assert redrawn == []


def _blur(theme_id):
    loaded = library.get_theme(theme_id)
    assert loaded is not None
    return loaded.blur


def _fit(theme_id):
    loaded = library.get_theme(theme_id)
    assert loaded is not None
    return loaded.background_fit


def test_blur_and_fit_defaults(addon_mgr, lib_dir):
    theme = _make_theme(lib_dir)

    assert _blur(theme.id) == 0
    assert _fit(theme.id) == "cover"


def test_set_blur_clamps_and_saves(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir)
    library.set_active_id(theme.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_blur(theme.id, 99)
    assert _blur(theme.id) == 20
    actions.set_blur(theme.id, -5)
    assert _blur(theme.id) == 0
    actions.set_blur(theme.id, 7)
    assert _blur(theme.id) == 7
    assert redrawn == [True, True, True]


def test_set_blur_inactive_theme_saves_quietly(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    other = _make_theme(lib_dir, "b.png", name="B")
    library.set_active_id(other.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_blur(theme.id, 4)

    assert _blur(theme.id) == 4
    assert redrawn == []  # not active: saved, but no redraw


def test_set_blur_unknown_theme_does_nothing(addon_mgr, lib_dir, monkeypatch):
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_blur("ghost", 4)

    assert redrawn == []


def test_set_background_fit_valid_and_invalid(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir)
    library.set_active_id(theme.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_background_fit(theme.id, "contain")
    assert _fit(theme.id) == "contain"
    actions.set_background_fit(theme.id, "stretch")  # unknown -> cover
    assert _fit(theme.id) == "cover"
    assert redrawn == [True, True]


def test_set_background_fit_unknown_theme_does_nothing(
    addon_mgr, lib_dir, monkeypatch
):
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_background_fit("ghost", "contain")

    assert redrawn == []


def test_set_background_areas_saves_and_redraws_if_active(
    addon_mgr, lib_dir, monkeypatch
):
    theme = _make_theme(lib_dir)
    library.set_active_id(theme.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_background_areas(theme.id, "all")
    assert library.get_theme(theme.id).background_areas == "all"
    actions.set_background_areas(theme.id, "everywhere")  # unknown -> main
    assert library.get_theme(theme.id).background_areas == "main"
    assert redrawn == [True, True]


def test_set_background_areas_unknown_theme_does_nothing(
    addon_mgr, lib_dir, monkeypatch
):
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_background_areas("ghost", "all")

    assert redrawn == []


def test_redraw_stays_on_reviewer_and_overview(addon_mgr, monkeypatch):
    class FakeToolbar:
        def __init__(self):
            self.drawn = []

        def draw(self):
            self.drawn.append(True)

    class FakeMw:
        def __init__(self, state):
            self.state = state
            self.reset_called = []
            self.moved = []
            self.toolbar = FakeToolbar()

        def reset(self):
            self.reset_called.append(True)

        def moveToState(self, *args):
            self.moved.append(args)

    fake = FakeMw("review")
    monkeypatch.setattr(actions, "mw", fake)

    actions.redraw()

    assert fake.reset_called == [True]
    assert fake.moved == []

    fake.state = "overview"

    actions.redraw()

    assert fake.reset_called == [True, True]
    assert fake.moved == []


def test_redraw_falls_back_to_deck_browser(addon_mgr, monkeypatch):
    class FakeToolbar:
        def draw(self):
            pass

    class FakeMw:
        def __init__(self):
            self.state = "deckBrowser"
            self.moved = []
            self.toolbar = FakeToolbar()

        def moveToState(self, *args):
            self.moved.append(args)

    fake = FakeMw()
    monkeypatch.setattr(actions, "mw", fake)

    actions.redraw()

    assert fake.moved == [("deckBrowser",)]


def test_set_css_enabled_saves_and_redraws(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_css_enabled(theme.id, False)

    updated = library.get_theme(theme.id)
    assert updated is not None
    assert updated.settings["css_enabled"] is False
    assert redrawn == [True]
    actions.set_css_enabled("ghost", True)  # unknown id: no crash
    assert redrawn == [True]


def test_open_css_folder_opens_theme_css_dir(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir)
    opened = []
    monkeypatch.setattr(actions, "openFolder", lambda p: opened.append(p))

    actions.open_css_folder(theme.id)

    assert opened == [str(theme.dir / "css")]
    assert (theme.dir / "css").is_dir()


def test_open_css_folder_unknown_theme_notifies(addon_mgr, lib_dir, monkeypatch):
    noticed = []
    monkeypatch.setattr(
        actions, "showInfo", lambda msg, parent=None: noticed.append(msg)
    )

    actions.open_css_folder("ghost")

    assert len(noticed) == 1


def test_reset_css_file_confirmed_rewrites(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir)
    library.add_css_file(theme.id, "reviewer")
    (theme.dir / "css" / "reviewer.css").write_text("custom!")
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    assert actions.reset_css_file(theme.id, "reviewer.css") is True

    assert "custom!" not in (theme.dir / "css" / "reviewer.css").read_text()
    assert redrawn == [True]


def test_reset_css_file_cancelled_or_unknown(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir)
    library.add_css_file(theme.id, "reviewer")
    (theme.dir / "css" / "reviewer.css").write_text("custom!")
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)

    assert actions.reset_css_file(theme.id, "reviewer.css") is False
    assert actions.reset_css_file("", "reviewer.css") is False
    assert (theme.dir / "css" / "reviewer.css").read_text() == "custom!"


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


def test_delete_confirmation_shortens_long_name(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir, "a.png", name="A")
    # Simulate a theme stored by an older/newer version with a long name.
    theme.name = "X" * 120
    library.save_theme(theme)
    asked = []
    monkeypatch.setattr(
        actions, "askUser", lambda msg, **k: asked.append(msg) or False
    )

    assert actions.delete_theme(theme.id) is False

    assert len(asked) == 1
    assert "\u2026" in asked[0]
    assert "X" * 100 not in asked[0]


def test_open_theme_folder_opens_library(addon_mgr, lib_dir, monkeypatch):
    opened = []
    monkeypatch.setattr(actions, "openFolder", lambda p: opened.append(p))

    actions.open_theme_folder("")

    assert opened == [str(lib_dir)]


def test_open_theme_folder_opens_selected_theme(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir)
    opened = []
    monkeypatch.setattr(actions, "openFolder", lambda p: opened.append(p))

    actions.open_theme_folder(theme.id)

    assert opened == [str(theme.dir)]


def test_open_theme_folder_unknown_id_falls_back_to_library(
    addon_mgr, lib_dir, monkeypatch
):
    opened = []
    monkeypatch.setattr(actions, "openFolder", lambda p: opened.append(p))

    actions.open_theme_folder("no-such-theme")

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


def test_delete_css_file_confirmed_removes(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir, "a.png", name="A")
    library.add_css_file(theme.id, "reviewer")
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    assert actions.delete_css_file(theme.id, "reviewer.css") is True

    assert not (theme.dir / "css" / "reviewer.css").exists()
    assert redrawn == [True]


def test_delete_css_file_cancelled_or_missing(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir, "a.png", name="A")
    library.add_css_file(theme.id, "reviewer")
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)

    assert actions.delete_css_file(theme.id, "reviewer.css") is False
    assert (theme.dir / "css" / "reviewer.css").exists()
    assert actions.delete_css_file("ghost", "reviewer.css") is False


def test_rename_theme_to_saves_without_prompt(addon_mgr, lib_dir, monkeypatch):
    from theme_store import library

    theme = _make_theme(lib_dir, "a.png", name="A")
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    renamed = actions.rename_theme_to(theme.id, "  New Name  ")

    assert renamed is not None and renamed.name == "New Name"
    stored = library.get_theme(theme.id)
    assert stored is not None and stored.name == "New Name"
    assert redrawn == [True]


def test_rename_theme_to_rejects_blank(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, **k: noticed.append(msg))

    assert actions.rename_theme_to(theme.id, "   ") is None
    assert len(noticed) == 1
    assert actions.rename_theme_to("ghost", "X") is None


def test_clone_theme_notifies(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    clone = actions.clone_theme(theme.id)

    assert clone is not None and clone.name == "A copy"
    assert noticed == ["Duplicated as 'A copy'"]


def test_clone_theme_unknown_is_silent(addon_mgr, lib_dir, monkeypatch):
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    assert actions.clone_theme("ghost") is None
    assert noticed == []


def test_clone_theme_with_name_notifies(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    clone = actions.clone_theme(theme.id, "Special")

    assert clone is not None and clone.name == "Special"
    assert noticed == ["Duplicated as 'Special'"]


def test_clone_theme_blank_name_notifies(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda msg, parent=None: noticed.append(msg))

    assert actions.clone_theme(theme.id, "   ") is None
    assert len(noticed) == 1
    assert len(library.list_themes()) == 1  # nothing created


def test_set_theme_gear_copies_and_redraws(addon_mgr, lib_dir, monkeypatch, tmp_path):
    theme = _make_theme(lib_dir, "a.png", name="A")
    library.set_active_id(theme.id)
    new = tmp_path / "gears.png"
    new.write_bytes(b"gear")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(new), "")
    )
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    updated = actions.set_theme_gear(theme.id)

    assert updated is not None
    assert updated.gear_path is not None
    assert updated.gear_path.read_bytes() == b"gear"
    assert redrawn == [True]


def test_set_theme_gear_cancel_or_unknown(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: ("", "")
    )
    assert actions.set_theme_gear(theme.id) is None
    assert actions.set_theme_gear("ghost") is None


def test_clear_theme_gear_removes_file(addon_mgr, lib_dir, monkeypatch, tmp_path):
    theme = _make_theme(lib_dir, "a.png", name="A")
    src = tmp_path / "g.png"
    src.write_bytes(b"g")
    library.set_gear(theme.id, src)
    library.set_active_id(theme.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    cleared = actions.clear_theme_gear(theme.id)

    assert cleared is not None and cleared.gear_path is None
    assert redrawn == [True]
    assert actions.clear_theme_gear("ghost") is None


def test_clear_theme_gear_cancelled_keeps_file(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    theme = _make_theme(lib_dir, "a.png", name="A")
    src = tmp_path / "g.png"
    src.write_bytes(b"g")
    library.set_gear(theme.id, src)
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)

    assert actions.clear_theme_gear(theme.id) is None
    assert library.get_theme(theme.id).gear_path is not None


def test_clear_theme_background_cancelled_keeps_file(
    addon_mgr, lib_dir, monkeypatch
):
    theme = _make_theme(lib_dir, "a.png", name="A")
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)

    assert actions.clear_theme_background(theme.id) is None
    assert (theme.dir / "bg" / "a.png").exists()


def test_clear_theme_background_removes_file(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir, "a.png", name="A")
    library.set_active_id(theme.id)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    cleared = actions.clear_theme_background(theme.id)

    assert cleared is not None and cleared.background_path is None
    assert not (theme.dir / "bg" / "a.png").exists()
    assert redrawn == [True]
    assert actions.clear_theme_background("ghost") is None


def test_set_image_enabled_redraws(addon_mgr, lib_dir, monkeypatch):
    theme = _make_theme(lib_dir)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_image_enabled(theme.id, "background", False)

    assert library.get_theme(theme.id).background_enabled is False
    assert redrawn == [True]
    actions.set_image_enabled("ghost", "background", False)  # unknown: silent
    assert redrawn == [True]


def test_set_theme_reenables_slot(addon_mgr, lib_dir, monkeypatch, tmp_path):
    theme = _make_theme(lib_dir, "a.png", name="A")
    library.set_image_enabled(theme.id, "background", False)
    new = tmp_path / "ocean.jpg"
    new.write_bytes(b"ocean")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(new), "")
    )
    monkeypatch.setattr(actions, "redraw", lambda: None)

    updated = actions.set_theme_background(theme.id)

    assert updated is not None and updated.background_enabled is True

    gear = tmp_path / "gears.png"
    gear.write_bytes(b"gear")
    library.set_image_enabled(theme.id, "gear", False)
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(gear), "")
    )

    updated_gear = actions.set_theme_gear(theme.id)

    assert updated_gear is not None and updated_gear.gear_enabled is True


def test_export_theme_to_directory_notifies_no_crash(
    addon_mgr, lib_dir, monkeypatch, tmp_path
):
    # F-01: dest is a directory must notify, not raise IsADirectoryError.
    from theme_store import library as lib_mod

    src = tmp_path / "a.png"
    src.write_bytes(b"img")
    theme = lib_mod.create_theme_from_image(src, name="A")
    out_dir = tmp_path / "out.atheme"
    out_dir.mkdir()
    monkeypatch.setattr(
        actions.QFileDialog, "getSaveFileName", lambda *a, **k: (str(out_dir), "")
    )
    noticed = []
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: noticed.append(a))

    assert actions.export_theme_file(theme.id) is None
    assert any("Export failed" in str(m) for m in noticed)


def test_set_image_enabled_unknown_slot_no_redraw(addon_mgr, lib_dir, monkeypatch):
    # F-04: unknown slot must be a no-op without redraw (was: redraw anyway).
    theme = _make_theme(lib_dir)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    actions.set_image_enabled(theme.id, "hologram", False)

    assert redrawn == []
    assert library.get_theme(theme.id).settings.get("hologram_enabled") is None


def test_redraw_moveToState_failure_does_not_raise(addon_mgr, monkeypatch):
    # F-05: moveToState failure must not propagate (was outside try).
    class BadMw:
        state = "deckBrowser"
        toolbar = type("T", (), {"draw": lambda self: None})()

        def moveToState(self, *a):
            raise RuntimeError("gone")

    monkeypatch.setattr(actions, "mw", BadMw())
    actions.redraw()  # must not raise
