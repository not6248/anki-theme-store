# Shared pytest setup: stub the `aqt` package (Anki's UI layer) so every
# module under test imports without Anki installed. Only pure logic and
# thin glue are unit-tested here — real Anki behavior is verified manually
# with ~/anki-sandbox/run.sh.

import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

import pytest

PKG_DIR = Path(__file__).resolve().parent.parent  # .../theme_store/
ADDONS_DIR = PKG_DIR.parent  # .../addons21/
for _p in (str(ADDONS_DIR), str(PKG_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


class FakeAddonManager:
    """Minimal stand-in for Anki's AddonManager (config + web exports)."""

    def __init__(self):
        self._configs: dict = {}
        self.web_exports: dict = {}

    def getConfig(self, addon):
        cfg = self._configs.get(addon)
        return dict(cfg) if cfg is not None else None

    def writeConfig(self, addon, cfg):
        self._configs[addon] = dict(cfg)

    def setWebExports(self, addon, pattern):
        self.web_exports[addon] = pattern


def _make_mw():
    mw = MagicMock(name="mw")
    mw.addonManager = FakeAddonManager()
    return mw


# Install stub modules before any `theme_store.*` import runs.
aqt = types.ModuleType("aqt")
aqt_qt = types.ModuleType("aqt.qt")
aqt_utils = types.ModuleType("aqt.utils")

# NOTE: setattr (not dot-assignment) so static checkers don't flag
# attribute writes on a bare ModuleType.
setattr(aqt, "mw", _make_mw())
setattr(aqt, "gui_hooks", MagicMock(name="gui_hooks"))
setattr(aqt.gui_hooks, "webview_will_set_content", MagicMock(name="webview_will_set_content"))
setattr(aqt, "qt", aqt_qt)
setattr(aqt, "utils", aqt_utils)
setattr(aqt_qt, "QAction", MagicMock(name="QAction"))
setattr(aqt_qt, "QMenu", MagicMock(name="QMenu"))
setattr(aqt_qt, "QDialog", MagicMock(name="QDialog"))
setattr(aqt_qt, "QWidget", MagicMock(name="QWidget"))
setattr(aqt_qt, "QVBoxLayout", MagicMock(name="QVBoxLayout"))
setattr(aqt_qt, "QHBoxLayout", MagicMock(name="QHBoxLayout"))
setattr(aqt_qt, "QLabel", MagicMock(name="QLabel"))
setattr(aqt_qt, "QLineEdit", MagicMock(name="QLineEdit"))
setattr(aqt_qt, "QListWidget", MagicMock(name="QListWidget"))
setattr(aqt_qt, "QStackedWidget", MagicMock(name="QStackedWidget"))
setattr(aqt_qt, "QTabWidget", MagicMock(name="QTabWidget"))
setattr(aqt_qt, "QCheckBox", MagicMock(name="QCheckBox"))
setattr(aqt_qt, "QPlainTextEdit", MagicMock(name="QPlainTextEdit"))
setattr(aqt_qt, "QSlider", MagicMock(name="QSlider"))
setattr(aqt_qt, "QSpinBox", MagicMock(name="QSpinBox"))
setattr(aqt_qt, "QStyle", MagicMock(name="QStyle"))
setattr(aqt_qt, "QStyleOptionSlider", MagicMock(name="QStyleOptionSlider"))
setattr(aqt_qt, "QTimer", MagicMock(name="QTimer"))
setattr(aqt_qt, "QPushButton", MagicMock(name="QPushButton"))
setattr(aqt_qt, "QPixmap", MagicMock(name="QPixmap"))
setattr(aqt_qt, "QPainter", MagicMock(name="QPainter"))
setattr(aqt_qt, "QIcon", MagicMock(name="QIcon"))
setattr(aqt_qt, "QSize", MagicMock(name="QSize"))
setattr(aqt_qt, "QListWidgetItem", MagicMock(name="QListWidgetItem"))
setattr(aqt_qt, "Qt", MagicMock(name="Qt"))
setattr(aqt_qt, "QFileDialog", MagicMock(name="QFileDialog"))
setattr(aqt_qt, "QColor", MagicMock(name="QColor"))
setattr(aqt_qt, "QShortcut", MagicMock(name="QShortcut"))
setattr(aqt_qt, "QKeySequence", MagicMock(name="QKeySequence"))
setattr(aqt_qt, "QComboBox", MagicMock(name="QComboBox"))
setattr(aqt_qt, "QDesktopServices", MagicMock(name="QDesktopServices"))
setattr(aqt_qt, "QUrl", MagicMock(name="QUrl"))
setattr(
    aqt_qt.QFileDialog,
    "getOpenFileName",
    MagicMock(name="getOpenFileName", return_value=("", "")),
)
setattr(
    aqt_qt.QFileDialog,
    "getSaveFileName",
    MagicMock(name="getSaveFileName", return_value=("", "")),
)
setattr(aqt_utils, "openFolder", MagicMock(name="openFolder"))
setattr(aqt_utils, "showInfo", MagicMock(name="showInfo"))
setattr(aqt_utils, "askUser", MagicMock(name="askUser", return_value=True))
setattr(aqt_utils, "getText", MagicMock(name="getText", return_value=("", 0)))

sys.modules["aqt"] = aqt
sys.modules["aqt.qt"] = aqt_qt
sys.modules["aqt.utils"] = aqt_utils


@pytest.fixture
def addon_mgr():
    """Shared fake AddonManager with clean state for each test."""
    mgr = aqt.mw.addonManager
    mgr._configs.clear()
    mgr.web_exports.clear()
    aqt_utils.openFolder.reset_mock()
    aqt_utils.showInfo.reset_mock()
    aqt_utils.getText.reset_mock()
    aqt_qt.QFileDialog.reset_mock()
    yield mgr
    mgr._configs.clear()


@pytest.fixture(autouse=True)
def reset_action_parent():
    """Keep the UI-parent context from leaking between tests."""
    from theme_store import actions

    actions._active_parent = None
    yield
    actions._active_parent = None
