# Stub of the `aqt.qt` surface used by this add-on.

from __future__ import annotations

from typing import Any, Callable


class _Signal:
    def connect(self, fn: Callable[..., Any]) -> None: ...


class QAction:
    triggered: _Signal
    def __init__(self, text: str, parent: Any = None) -> None: ...
    def setCheckable(self, checkable: bool) -> None: ...
    def setChecked(self, checked: bool) -> None: ...
    def setEnabled(self, enabled: bool) -> None: ...


class QFileDialog:
    @staticmethod
    def getOpenFileName(
        parent: Any, caption: str, directory: str, filter: str
    ) -> tuple[str, str]: ...


class QMenu:
    aboutToShow: _Signal
    def clear(self) -> None: ...
    def addAction(self, action: QAction) -> QAction: ...
    def addSeparator(self) -> None: ...
