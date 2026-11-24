# Config read/write. Only module allowed to talk to Anki's config store,
# so future settings (opacity, per-mode themes, ...) grow here, not everywhere.

from aqt import mw

from .const import ADDON

DEFAULTS = {"active_theme": "", "opacity": 1.0}


def get_cfg() -> dict:
    cfg = mw.addonManager.getConfig(ADDON) or {}
    return {**DEFAULTS, **cfg}


def set_cfg(**updates) -> dict:
    cfg = get_cfg()
    cfg.update(updates)
    mw.addonManager.writeConfig(ADDON, cfg)
    return cfg
