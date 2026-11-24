# Config store tests — read/write through the (fake) Anki AddonManager.

from simple_theme import config_store
from simple_theme.const import ADDON


def test_get_cfg_returns_defaults_when_empty(addon_mgr):
    assert config_store.get_cfg() == {"active_theme": "", "opacity": 1.0}


def test_get_cfg_merges_stored_over_defaults(addon_mgr):
    addon_mgr._configs[ADDON] = {"active_theme": "sunset"}
    assert config_store.get_cfg() == {"active_theme": "sunset", "opacity": 1.0}


def test_set_cfg_updates_and_persists(addon_mgr):
    out = config_store.set_cfg(active_theme="sunset")
    assert out["active_theme"] == "sunset"
    assert addon_mgr.getConfig(ADDON)["active_theme"] == "sunset"
    # second update keeps the previous key (merge, not replace)
    config_store.set_cfg(opacity=0.5)
    assert config_store.get_cfg() == {"active_theme": "sunset", "opacity": 0.5}
