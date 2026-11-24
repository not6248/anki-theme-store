# Menu tests — Tools > Simple Theme is a single action that opens
# the settings window directly (no submenu).
#
# NOTE: cast(Any, ...) marks the exact spots where the runtime object is
# a test mock while pyright sees the real Qt stub type.

from typing import Any, cast

from simple_theme import actions
from simple_theme import menu as menu_module


def test_build_action_registers_single_entry(monkeypatch, addon_mgr):
    add_action = cast(Any, menu_module.mw.form.menuTools.addAction)
    qt_action = cast(Any, menu_module.QAction)
    add_action.reset_mock()
    qt_action.reset_mock()

    action = menu_module.build_action()

    add_action.assert_called_once_with(action)
    # action label shown in the Tools menu
    assert qt_action.call_args[0][0] == "Simple Theme..."


def test_action_opens_settings_window(monkeypatch, addon_mgr):
    opened = []
    monkeypatch.setattr(
        actions, "open_settings_window", lambda: opened.append(True)
    )

    action = menu_module.build_action()
    connect = cast(Any, action.triggered.connect)
    callback = connect.call_args[0][0]
    callback()

    assert opened == [True]
