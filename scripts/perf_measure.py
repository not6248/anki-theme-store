"""P-01 measurement only (no fix).

Measures pure-logic cost with 50/100 themes (list_themes + build_css).
Dialog QPixmap decoding needs real Qt/Anki, so it is NOT measured here
(manual check with run.sh). Fix only if >200ms.

Run: python3 scripts/perf_measure.py
Baseline (2026-11-28, sandbox):
  n=50  list_themes~1.1ms build_css_all~0.1ms
  n=100 list_themes~2.3ms build_css_all~0.2ms
Far below 200ms -> no fix per instruction.
"""

import sys
import tempfile
import time
import types
from pathlib import Path
from unittest.mock import MagicMock


def _stub_aqt() -> None:
    pkg = Path(__file__).resolve().parents[1]
    if str(pkg.parent) not in sys.path:
        sys.path.insert(0, str(pkg.parent))
    if str(pkg) not in sys.path:
        sys.path.insert(0, str(pkg))
    aqt = types.ModuleType("aqt")
    aqt_qt = types.ModuleType("aqt.qt")
    aqt_utils = types.ModuleType("aqt.utils")

    class FakeMgr:
        def __init__(self) -> None:
            self._c: dict = {}

        def getConfig(self, a):  # noqa: ANN001, ANN202
            return dict(self._c[a]) if a in self._c else None

        def writeConfig(self, a, c):  # noqa: ANN001, ANN202
            self._c[a] = dict(c)

        def setWebExports(self, a, p):  # noqa: ANN001, ANN202
            pass

    mw = MagicMock()
    mw.addonManager = FakeMgr()
    mw.state = "deckBrowser"
    aqt.mw = mw
    aqt.gui_hooks = MagicMock()
    aqt.gui_hooks.webview_will_set_content = MagicMock()
    aqt.qt = aqt_qt
    aqt.utils = aqt_utils
    for n in [
        "QAction", "QMenu", "QDialog", "QWidget", "QVBoxLayout",
        "QHBoxLayout", "QLabel", "QLineEdit", "QListWidget",
        "QStackedWidget", "QTabWidget", "QCheckBox", "QPlainTextEdit",
        "QSlider", "QSpinBox", "QStyle", "QStyleOptionSlider", "QTimer",
        "QPushButton", "QPixmap", "QPainter", "QIcon", "QSize",
        "QListWidgetItem", "Qt", "QFileDialog", "QColor", "QShortcut",
        "QKeySequence", "QComboBox", "QDesktopServices", "QUrl",
    ]:
        setattr(aqt_qt, n, MagicMock(name=n))
    aqt_qt.QFileDialog.getOpenFileName = MagicMock(return_value=("", ""))
    aqt_qt.QFileDialog.getSaveFileName = MagicMock(return_value=("", ""))
    aqt_utils.openFolder = MagicMock()
    aqt_utils.showInfo = MagicMock()
    aqt_utils.askUser = MagicMock(return_value=True)
    aqt_utils.getText = MagicMock(return_value=("", 0))
    sys.modules["aqt"] = aqt
    sys.modules["aqt.qt"] = aqt_qt
    sys.modules["aqt.utils"] = aqt_utils


def main() -> None:
    _stub_aqt()
    from theme_store import library, styling

    for n in (50, 100):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td) / "library"
            d.mkdir()
            library.LIBRARY_DIR = d
            for i in range(n):
                src = Path(td) / f"img{i}.png"
                src.write_bytes(b"x" * 1000)
                library.create_theme_from_image(src, name=f"T{i}")
            t0 = time.perf_counter()
            themes = library.list_themes()
            t1 = time.perf_counter()
            library.set_active_id(themes[0].id)
            t2 = time.perf_counter()
            for t in themes:
                styling.build_css(t)
            t3 = time.perf_counter()
            print(
                f"n={n} list_themes={(t1 - t0) * 1000:.1f}ms "
                f"build_css_all={(t3 - t2) * 1000:.1f}ms "
                f"avg_build={(t3 - t2) / n * 1000:.3f}ms/theme"
            )


if __name__ == "__main__":
    main()
