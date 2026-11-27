# Stub of the `aqt.theme` surface used by this add-on.

from __future__ import annotations

from typing import Any


class ThemeManager:
    night_mode: bool
    def var(self, color: Any) -> str: ...


theme_manager: ThemeManager
