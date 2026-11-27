# Minimal type stubs for Anki's `aqt` package.
#
# Why these exist: `aqt` only ships inside Anki's own interpreter, so editors
# (Pylance/pyright) cannot resolve `from aqt import ...` with system Python.
# These stubs describe just the surface this add-on uses — no Anki install
# needed, and they double as documentation of the Anki API we depend on.
#
# If Anki adds/changes an API you use, update the matching .pyi here first:
# a wrong stub is worse than no stub.

from __future__ import annotations

from typing import Any, Callable

from . import qt as qt
from . import theme as theme
from . import utils as utils


class AddonManager:
    def getConfig(self, addon: str) -> dict[str, Any] | None: ...
    def writeConfig(self, addon: str, config: dict[str, Any]) -> None: ...
    def setWebExports(self, addon: str, pattern: str) -> None: ...


class Toolbar:
    def draw(self) -> None: ...


class MenuBar:
    def addMenu(self, title: str) -> qt.QMenu: ...
    def addAction(self, action: qt.QAction) -> None: ...


class MainWindowForm:
    menuTools: MenuBar


class AnkiQt:
    addonManager: AddonManager
    toolbar: Toolbar
    form: MainWindowForm
    state: str
    def moveToState(self, state: str) -> None: ...
    def reset(self) -> None: ...


class _WebviewContentHook:
    def append(self, fn: Callable[..., Any]) -> None: ...


class GuiHooks:
    webview_will_set_content: _WebviewContentHook


mw: AnkiQt
gui_hooks: GuiHooks
