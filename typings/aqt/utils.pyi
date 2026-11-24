# Stub of the `aqt.utils` surface used by this add-on.

from __future__ import annotations

from typing import Any


def openFolder(path: str) -> None: ...
def showInfo(message: str, parent: Any = None) -> None: ...
def askUser(text: str, parent: Any = None) -> bool: ...
