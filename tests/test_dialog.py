# Settings-window tests — Qt widgets are faked, logic is real.
# dialog.* names are monkeypatched with fakes; aqt stays stubbed.
#
# NOTE: cast() below is deliberate — pyright sees the real Qt types from
# typings/, while at runtime these are our fakes. cast documents exactly
# where tests peek at fake-only internals (rows/text/pixmap).

from pathlib import Path
from typing import cast
from unittest.mock import MagicMock

import pytest

from theme_store import actions, dialog, library


class FakeSignal:
    def __init__(self):
        self._cbs = []

    def connect(self, cb):
        self._cbs.append(cb)

    def emit(self, *args):
        for cb in list(self._cbs):
            cb(*args)


class FakeKeySequence:
    def __init__(self, keys=""):
        self.keys = keys


class FakeShortcut:
    def __init__(self, key=None, parent=None):
        self.key = key.keys if isinstance(key, FakeKeySequence) else key
        self.parent = parent
        self.context = None
        self.activated = FakeSignal()

    def setContext(self, context):
        self.context = context


class FakeSize:
    def __init__(self, w=0, h=0):
        self._w = w
        self._h = h

    def width(self):
        return self._w

    def height(self):
        return self._h


class FakeDialogBase:
    def __init__(self, parent=None):
        self.parent = parent
        self.destroyed = FakeSignal()
        self.title = ""
        self.shown = False
        self._enabled = True

    def setWindowTitle(self, title):
        self.title = title

    def setLayout(self, layout):
        self.layout = layout

    def resize(self, w, h):
        self.size = (w, h)

    def adjustSize(self):
        # Fake layout: fixed content height like a real compact dialog.
        if not hasattr(self, "size") or self.size is None:
            self.size = (440, 140)

    def height(self):
        size = getattr(self, "size", None)
        return size[1] if size else 140

    def sizeHint(self):
        return FakeSize(640, 560)

    def setFixedHeight(self, height):
        self.fixed_height = height

    def setFixedWidth(self, width):
        self.fixed_width = width

    def setEnabled(self, enabled):
        self._enabled = bool(enabled)

    def isEnabled(self):
        return self._enabled

    def show(self):
        self.shown = True

    def raise_(self):
        pass

    def activateWindow(self):
        pass

    def accept(self):
        self.accepted = True

    def reject(self):
        self.accepted = False

    def closeEvent(self, event):
        self.closed = True

    def exec(self):
        return 1


class FakeLayout:
    def __init__(self, parent=None):
        self.children = []
        self.spacings = []
        self.stretches = []
        self.margins = None
        self.gap = None

    def addWidget(self, widget, stretch=0):
        self.children.append(widget)

    def addLayout(self, layout, stretch=0):
        self.children.append(layout)

    def addSpacing(self, size):
        self.spacings.append(size)

    def addStretch(self, stretch=1):
        self.stretches.append(stretch)

    def setFixedWidth(self, width):
        self.fixed_width = width

    def setContentsMargins(self, left, top, right, bottom):
        self.margins = (left, top, right, bottom)

    def setSpacing(self, spacing):
        self.gap = spacing


class FakeWidget:
    def __init__(self, parent=None):
        self.layout = None

    def setLayout(self, layout):
        self.layout = layout

    def setFixedWidth(self, width):
        self.fixed_width = width


class FakeIcon:
    def __init__(self, pixmap=None):
        self.pixmap = pixmap

    def isNull(self):
        return self.pixmap is None


class FakeItem:
    def __init__(self, text=""):
        self._text = text
        self.icon = None

    def setIcon(self, icon):
        self.icon = icon

    def text(self):
        return self._text


class FakeList:
    def __init__(self, parent=None):
        self.rows = []
        self._items: list[FakeItem] = []
        self._row = -1
        self._blocked = False
        self._hidden: set[int] = set()
        self.icon_size = None
        self.uniform_sizes = False
        self.currentRowChanged = FakeSignal()
        self.itemDoubleClicked = FakeSignal()

    def count(self):
        return len(self.rows)

    def clear(self):
        self.rows.clear()
        self._items.clear()
        self._hidden.clear()

    def addItem(self, text):
        self.rows.append(text)
        self._items.append(FakeItem(text))

    def item(self, row):
        if 0 <= row < len(self._items):
            return self._items[row]
        return None

    def setIconSize(self, size):
        self.icon_size = size

    def setUniformItemSizes(self, uniform):
        self.uniform_sizes = bool(uniform)

    def palette(self):
        return FakePalette()

    def blockSignals(self, block):
        self._blocked = block
        return True

    def setCurrentRow(self, row):
        self._row = row
        if not self._blocked:
            self.currentRowChanged.emit(row)

    def setRowHidden(self, row, hide):
        if hide:
            self._hidden.add(row)
        else:
            self._hidden.discard(row)

    def isRowHidden(self, row):
        return row in self._hidden

    def currentRow(self):
        return self._row

    def setHorizontalScrollBarPolicy(self, policy):
        self.h_scroll_policy = policy


class FakeLabel:
    def __init__(self, text="", parent=None):
        self.text = text
        self.pixmap = None
        self._visible = True
        self.tooltip = None
        self.min_width = None
        self.max_width = None
        self.alignment = None

    def setText(self, text):
        self.text = text

    def clear(self):
        self.text = ""
        self.pixmap = FakePixmap()  # Qt: pixmap() is a null QPixmap, not None

    def setPixmap(self, pixmap):
        self.pixmap = pixmap

    def setMinimumSize(self, w, h):
        self.min_size = (w, h)

    def setMinimumWidth(self, width):
        self.min_width = width

    def setMaximumWidth(self, width):
        self.max_width = width

    def setAlignment(self, alignment):
        self.alignment = alignment

    def setToolTip(self, text):
        self.tooltip = text

    def setWordWrap(self, wrap):
        self.word_wrap = bool(wrap)

    def setOpenExternalLinks(self, open_links):
        self.open_links = bool(open_links)

    def text(self):
        return self.text

    def fontMetrics(self):
        return FakeFontMetrics()

    def setVisible(self, visible):
        self._visible = bool(visible)

    def isVisible(self):
        return self._visible


class FakeFontMetrics:
    def elidedText(self, text, mode, width, flags=0):
        max_chars = max(1, width // 7)
        if len(text) <= max_chars:
            return text
        return text[: max_chars - 1] + "\u2026"


class FakeSlider:
    def __init__(self, parent=None):
        self._value = 0
        self._blocked = False
        self._orientation = None
        self._enabled = True
        self.valueChanged = FakeSignal()

    def setEnabled(self, enabled):
        self._enabled = bool(enabled)

    def isEnabled(self):
        return self._enabled

    def setRange(self, lo, hi):
        self.range = (lo, hi)

    def setOrientation(self, orientation):
        self._orientation = orientation

    def orientation(self):
        return self._orientation

    def setValue(self, value):
        self._value = value
        if not self._blocked:
            self.valueChanged.emit(value)

    def value(self):
        return self._value

    def blockSignals(self, block):
        self._blocked = block
        return True


class FakeTimer:
    def __init__(self, parent=None):
        self.timeout = FakeSignal()
        self.interval = 0
        self.single_shot = False
        self._active = False

    def setSingleShot(self, single):
        self.single_shot = bool(single)

    def setInterval(self, msec):
        self.interval = msec

    def start(self):
        self._active = True

    def stop(self):
        self._active = False

    def isActive(self):
        return self._active

    def fire(self):
        if not self._active:
            return False
        self._active = False
        self.timeout.emit()
        return True


class FakeLineEdit:
    def __init__(self, parent=None):
        self._text = ""
        self.max_length = None
        self.selected = False
        self.focused = False
        self.returnPressed = FakeSignal()
        self.textChanged = FakeSignal()
        self.placeholder = ""

    def setText(self, text):
        new = text[: self.max_length] if self.max_length else text
        if new != self._text:
            self._text = new
            self.textChanged.emit(new)

    def clear(self):
        self.setText("")

    def setPlaceholderText(self, text):
        self.placeholder = text

    def text(self):
        return self._text

    def setMaxLength(self, length):
        self.max_length = length

    def selectAll(self):
        self.selected = True

    def setFocus(self):
        self.focused = True


class FakeStack:
    def __init__(self, parent=None):
        self.widgets = []
        self._index = 0

    def addWidget(self, widget):
        self.widgets.append(widget)
        return len(self.widgets) - 1

    def setCurrentIndex(self, index):
        self._index = index

    def currentIndex(self):
        return self._index


class FakeTabs:
    def __init__(self, parent=None):
        self.tabs = []

    def addTab(self, widget, title):
        self.tabs.append((widget, title))


class FakeCheck:
    def __init__(self, text="", parent=None):
        self.text = text
        self._checked = False
        self._blocked = False
        self._enabled = True
        self.toggled = FakeSignal()

    def setEnabled(self, enabled):
        self._enabled = bool(enabled)

    def isEnabled(self):
        return self._enabled

    def isChecked(self):
        return self._checked

    def setChecked(self, checked):
        self._checked = bool(checked)
        if not self._blocked:
            self.toggled.emit(self._checked)

    def blockSignals(self, block):
        self._blocked = block
        return True


class FakeText:
    def __init__(self, parent=None):
        self._text = ""

    def setPlainText(self, text):
        self._text = text

    def toPlainText(self):
        return self._text


class FakeCombo:
    def __init__(self, parent=None):
        self._items: list[str] = []
        self._index = -1
        self._blocked = False
        self._enabled = True
        self.currentTextChanged = FakeSignal()

    def addItems(self, items):
        self._items.extend(items)
        if self._index == -1 and self._items:
            self._index = 0

    def setCurrentText(self, text):
        if text in self._items and self._items.index(text) != self._index:
            self._index = self._items.index(text)
            if not self._blocked:
                self.currentTextChanged.emit(text)

    def currentText(self):
        if 0 <= self._index < len(self._items):
            return self._items[self._index]
        return ""

    def setEnabled(self, enabled):
        self._enabled = bool(enabled)

    def isEnabled(self):
        return self._enabled

    def blockSignals(self, block):
        self._blocked = block
        return True


class FakeSpin:
    def __init__(self, parent=None):
        self._value = 0
        self._blocked = False
        self._enabled = True
        self.suffix = ""
        self.valueChanged = FakeSignal()

    def setEnabled(self, enabled):
        self._enabled = bool(enabled)

    def isEnabled(self):
        return self._enabled

    def setRange(self, lo, hi):
        self.range = (lo, hi)

    def setSuffix(self, suffix):
        self.suffix = suffix

    def setValue(self, value):
        self._value = value
        if not self._blocked:
            self.valueChanged.emit(value)

    def value(self):
        return self._value

    def blockSignals(self, block):
        self._blocked = block
        return True


class FakeButton:
    def __init__(self, text="", parent=None):
        self.text = text
        self._enabled = True
        self.clicked = FakeSignal()

    def setEnabled(self, enabled):
        self._enabled = enabled

    def isEnabled(self):
        return self._enabled

    def setText(self, text):
        self.text = text

    def setMinimumHeight(self, height):
        self.min_height = height

    def setFlat(self, flat):
        self.flat = bool(flat)

    def setCursor(self, cursor):
        self.cursor = cursor

    def setIcon(self, icon):
        self.icon = icon

    def setStyleSheet(self, style):
        self.style_sheet = style


class FakePixmap:
    def __init__(self, path="", w=None, h=None):
        if isinstance(path, int):
            # QPixmap(width, height) canvas constructor.
            self.path = ""
            self._w = path
            self._h = w or 0
            self._null = False
        else:
            self.path = path
            self._w = w if w is not None else (100 if path else 0)
            self._h = h if h is not None else (60 if path else 0)
            self._null = not path
        self._blits: list = []
        self._pill = None

    def isNull(self):
        return self._null

    def fill(self, color):
        self.filled = color

    def width(self):
        return self._w

    def height(self):
        return self._h

    def copy(self, x, y, w, h):
        cropped = FakePixmap(self.path, w, h)
        cropped._null = self._null
        cropped.copied_from = (x, y, w, h)
        return cropped

    def scaled(self, w, h, aspect, mode):
        self.scaled_args = (w, h, aspect, mode)
        # Simulate Qt fill behaviour for the expanding mode.
        if aspect == "expanding":
            scale = max(w / self._w, h / self._h)
            out = FakePixmap(self.path, int(self._w * scale), int(self._h * scale))
        else:
            scale = min(w / self._w, h / self._h)
            out = FakePixmap(self.path, int(self._w * scale), int(self._h * scale))
        out._null = self._null
        out.scaled_args = (w, h, aspect, mode)
        return out


class FakePainter:
    """Records paint ops on the canvas pixmap (no real rasterization)."""

    def __init__(self, canvas=None):
        self.canvas = canvas

    def drawPixmap(self, x, y, pixmap):
        if self.canvas is not None:
            self.canvas._blits.append((x, y, pixmap))

    def setPen(self, pen):
        if self.canvas is not None:
            self.canvas._pen = pen

    def setBrush(self, brush):
        if self.canvas is not None:
            self.canvas._brush = brush

    def drawRoundedRect(self, x, y, w, h, x_radius, y_radius):
        if self.canvas is not None:
            self.canvas._pill = (x, y, w, h, x_radius, y_radius)

    def end(self):
        self.ended = True


class FakeBrush:
    def __init__(self, name="brush"):
        self.name = name


class FakePalette:
    def text(self):
        return FakeBrush("text")

    def highlight(self):
        return FakeBrush("highlight")


class FakeAspect:
    KeepAspectRatio = "keep"
    KeepAspectRatioByExpanding = "expanding"


class FakeTransform:
    SmoothTransformation = "smooth"


class FakeOrientation:
    Horizontal = "horizontal"
    Vertical = "vertical"


class FakeAlignment:
    AlignLeft = 1
    AlignTop = 2
    AlignCenter = 3


class FakeElide:
    ElideRight = "right"


class FakeScrollBarPolicy:
    ScrollBarAlwaysOff = "off"


class FakePenStyle:
    NoPen = "nopen"


class FakeGlobalColor:
    transparent = "transparent"


class FakeCursorShape:
    PointingHandCursor = "pointing_hand"


class FakeShortcutContext:
    WindowShortcut = "window"
    WidgetWithChildrenShortcut = "widget_with_children"


class FakeQt:
    AspectRatioMode = FakeAspect
    TransformationMode = FakeTransform
    Orientation = FakeOrientation
    AlignmentFlag = FakeAlignment
    CursorShape = FakeCursorShape
    PenStyle = FakePenStyle
    GlobalColor = FakeGlobalColor
    ShortcutContext = FakeShortcutContext
    TextElideMode = FakeElide
    ScrollBarPolicy = FakeScrollBarPolicy


@pytest.fixture
def fake_qt(monkeypatch):
    """Swap the stubbed Qt classes for fakes, then reload dialog so the
    SettingsDialog base class binds to the fakes (subclassing binds the
    base at class-creation time — patching the name later has no effect)."""
    import importlib
    import sys

    import theme_store.dialog as dlg_mod
    import theme_store.dialog_consts as consts_mod
    import theme_store.dialog_main as main_mod
    import theme_store.dialog_qss as qss_mod
    import theme_store.dialog_widgets as widgets_mod

    stub_qt = sys.modules["aqt.qt"]
    fakes = {
        "QDialog": FakeDialogBase,
        "QWidget": FakeWidget,
        "QVBoxLayout": FakeLayout,
        "QHBoxLayout": FakeLayout,
        "QLabel": FakeLabel,
        "QLineEdit": FakeLineEdit,
        "QListWidget": FakeList,
        "QSlider": FakeSlider,
        "QStyle": MagicMock(name="QStyle"),
        "QStyleOptionSlider": MagicMock(name="QStyleOptionSlider"),
        "QTimer": FakeTimer,
        "QSpinBox": FakeSpin,
        "QComboBox": FakeCombo,
        "QPushButton": FakeButton,
        "QShortcut": FakeShortcut,
        "QKeySequence": FakeKeySequence,
        "QStackedWidget": FakeStack,
        "QTabWidget": FakeTabs,
        "QCheckBox": FakeCheck,
        "QPlainTextEdit": FakeText,
        "QPixmap": FakePixmap,
        "QPainter": FakePainter,
        "QIcon": FakeIcon,
        "QSize": FakeSize,
        "Qt": FakeQt,
    }
    for name, fake in fakes.items():
        monkeypatch.setattr(stub_qt, name, fake, raising=False)
    # Reload submodules in dependency order (consts -> qss -> widgets -> main -> shim)
    # so each binds the fakes above; verbatim moves only, no logic change.
    importlib.reload(consts_mod)
    importlib.reload(qss_mod)
    importlib.reload(widgets_mod)
    importlib.reload(main_mod)
    importlib.reload(dlg_mod)
    return dlg_mod


@pytest.fixture
def lib_dir(tmp_path, monkeypatch):
    from theme_store import library

    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    src = tmp_path / "b.png"
    src.write_bytes(b"x")
    theme = library.create_theme_from_image(src, name="B")
    return d, theme


@pytest.fixture(autouse=True)
def clean_singleton():
    # Singleton lives in dialog_main after the 4b split (dialog.py is a shim).
    from theme_store import dialog_main as main_mod

    main_mod._instance = None
    yield
    main_mod._instance = None


def _open(addon_mgr, lib_dir, active=True, opacity=0.8):
    from theme_store import library

    _, theme = lib_dir
    if active:
        library.set_active_id(theme.id)
    theme.settings["opacity"] = opacity
    library.save_theme(theme)
    return dialog.show_settings(), theme


def _rows(dlg):
    return cast(FakeList, dlg.theme_list).rows


def _patch_text_dialog(monkeypatch, fake):
    """Patch TextInputDialog where dialog_main looks it up (single path).

    dialog_main binds the name via from-import, so tests must patch
    theme_store.dialog_main.TextInputDialog. Keep the lookup path here so
    a future move needs exactly one edit; the fake itself stays in each
    test so the accept/cancel behavior under test remains visible.
    """
    monkeypatch.setattr("theme_store.dialog_main.TextInputDialog", fake)


def _patch_css_editor(monkeypatch, fake):
    """Patch CssEditorDialog where dialog_main looks it up (single path)."""
    monkeypatch.setattr("theme_store.dialog_main.CssEditorDialog", fake)


def _patch_about_dialog(monkeypatch, fake):
    """Patch AboutDialog where dialog_main looks it up (single path)."""
    monkeypatch.setattr("theme_store.dialog_main.AboutDialog", fake)


@pytest.fixture
def silence_info(monkeypatch):
    """Mute actions.showInfo for tests that assert other behavior.

    Only for tests that never inspect showInfo output; tests asserting
    on notified messages keep their own capturing patch.
    """
    monkeypatch.setattr(actions, "showInfo", lambda *a, **k: None)


def test_starts_on_detail_when_active(addon_mgr, fake_qt, lib_dir):
    dlg, theme = _open(addon_mgr, lib_dir)

    assert dlg.pages.currentIndex() == 1
    assert cast(FakeLabel, dlg.detail_name).text == "B"
    assert _rows(dlg) == [dialog.DEFAULT_LABEL, "B"]
    assert dlg.opacity_slider.value() == 80
    assert cast(FakeSpin, dlg.opacity_spin).value() == 80
    assert dlg.opacity_slider.orientation() == "horizontal"
    assert isinstance(dlg.opacity_slider, dialog.JumpSlider)
    assert cast(FakeLabel, dlg.preview).pixmap is not None


def test_settings_window_is_not_height_locked(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)

    assert not hasattr(dlg, "fixed_height")  # both dimensions stay resizable


def test_text_input_dialog_fixed_height_width_resizable(
    addon_mgr, fake_qt, lib_dir
):
    from theme_store.const import MAX_NAME_LEN

    editor = dialog.TextInputDialog(
        None, "Rename Theme", "Theme name:", "X" * 120
    )

    assert editor.fixed_height == editor.height() == 140  # content height
    assert editor.size[0] == 440  # sensible default width
    assert not hasattr(editor, "fixed_width")
    assert editor.edit.max_length == MAX_NAME_LEN
    assert len(editor.edit.text()) == MAX_NAME_LEN


def test_long_theme_name_elides_without_widening_header(
    addon_mgr, fake_qt, lib_dir
):
    from theme_store import library
    from theme_store.const import MAX_NAME_LEN

    _, theme = lib_dir
    long_name = "V" * 120
    library.rename_theme(theme.id, long_name)
    library.set_active_id(theme.id)
    dlg = dialog.show_settings()

    label = cast(FakeLabel, dlg.detail_name)
    assert label.max_width == dialog.NAME_MAX_W
    assert label.min_width == 0
    assert label.tooltip == long_name[:MAX_NAME_LEN]  # full stored name
    assert label.text.endswith("\u2026")
    assert len(label.text) < MAX_NAME_LEN
    assert cast(FakeLabel, dlg.preview).alignment == (
        FakeQt.AlignmentFlag.AlignLeft | FakeQt.AlignmentFlag.AlignTop
    )


def test_starts_on_library_when_no_active(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    assert dlg.pages.currentIndex() == 0
    assert dlg.theme_list.currentRow() == 0


def test_empty_hint_visible_without_custom_themes(
    addon_mgr, fake_qt, tmp_path, monkeypatch
):
    from theme_store import library

    empty = tmp_path / "library"
    empty.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", empty)
    library.set_active_id("")
    dlg = dialog.show_settings()

    assert cast(FakeLabel, dlg.empty_hint).isVisible() is True
    assert cast(FakeList, dlg.theme_list).rows == [
        dialog.DEFAULT_LABEL
    ]


def test_empty_hint_hidden_with_custom_themes(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    assert cast(FakeLabel, dlg.empty_hint).isVisible() is False


def test_click_row_opens_detail_without_applying(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    from theme_store import library

    applied = []
    monkeypatch.setattr(actions, "set_theme", lambda tid: applied.append(tid))
    monkeypatch.setattr(actions, "apply_theme", lambda tid: applied.append(tid))
    library.set_active_id("")
    dlg = dialog.show_settings()
    assert dlg.pages.currentIndex() == 0

    dlg.theme_list.setCurrentRow(0)
    assert applied == []  # selecting Default: nothing happens
    assert dlg.pages.currentIndex() == 0

    dlg.theme_list.setCurrentRow(1)
    assert applied == []  # selecting a theme: still nothing
    assert dlg.pages.currentIndex() == 0  # stays on the list
    assert dlg.btn_delete.isEnabled() is True
    assert dlg.btn_customize.isEnabled() is True
    assert dlg.btn_export.isEnabled() is True


def test_back_returns_to_library(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)
    assert dlg.pages.currentIndex() == 1

    dlg.btn_back.clicked.emit()

    assert dlg.pages.currentIndex() == 0


def test_library_actions_on_right_list_on_left(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    content = dlg.page_library.layout.children[1]  # after the "Themes" label
    assert isinstance(content.children[0], FakeLayout)  # theme list column
    assert isinstance(content.children[1], FakeWidget)  # buttons column


def test_back_selects_viewed_theme_not_active(addon_mgr, fake_qt, lib_dir, tmp_path):
    """Back from Detail focuses the viewed row, even when it's Preview-only."""
    from theme_store import library

    dlg, active_theme = _open(addon_mgr, lib_dir)  # detail = active (B)
    src = tmp_path / "c.png"
    src.write_bytes(b"y")
    other = library.create_theme_from_image(src, name="C")
    assert other.id != active_theme.id

    dlg._open_detail(other.id)  # view C (○ Preview), active stays B
    assert dlg.pages.currentIndex() == 1

    dlg.btn_back.clicked.emit()

    assert dlg.pages.currentIndex() == 0
    assert dlg._selected_id() == other.id
    assert dlg.theme_list.currentRow() == 2  # Default=0, B=1, C=2


def test_customize_button_opens_detail(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    applied = []
    monkeypatch.setattr(actions, "set_theme", lambda tid: applied.append(tid))
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)

    dlg.btn_customize.clicked.emit()

    assert applied == []  # customize only views
    assert dlg.pages.currentIndex() == 1
    assert cast(FakeLabel, dlg.detail_status).text == "○ Preview"


def test_double_click_opens_detail_without_applying(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.blockSignals(True)
    dlg.theme_list.setCurrentRow(1)
    dlg.theme_list.blockSignals(False)

    cast(FakeList, dlg.theme_list).itemDoubleClicked.emit()

    assert dlg.pages.currentIndex() == 1
    assert cast(FakeLabel, dlg.detail_name).text == "B"
    assert cast(FakeLabel, dlg.detail_status).text == "○ Preview"
    assert library.get_active_id() == ""


def test_apply_button_activates_viewed_theme(
    addon_mgr, fake_qt, lib_dir, monkeypatch, silence_info
):
    from theme_store import library

    monkeypatch.setattr(actions, "redraw", lambda: None)
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)
    cast(FakeList, dlg.theme_list).itemDoubleClicked.emit()  # open detail
    assert cast(FakeLabel, dlg.detail_status).text == "○ Preview"
    assert dlg.btn_apply.isEnabled() is True

    dlg.btn_apply.clicked.emit()

    assert library.get_active_id() == dlg._themes[0].id
    assert cast(FakeLabel, dlg.detail_status).text == "● Active"
    assert dlg.btn_apply.isEnabled() is False


def test_active_theme_shows_active_status(addon_mgr, fake_qt, lib_dir):
    dlg, theme = _open(addon_mgr, lib_dir)

    assert cast(FakeLabel, dlg.detail_status).text == "● Active"
    assert dlg.btn_apply.isEnabled() is False


def test_slider_change_updates_opacity_after_debounce(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_slider.setValue(50)

    assert seen == []  # debounced: nothing saved mid-drag
    assert cast(FakeSpin, dlg.opacity_spin).value() == 50  # UI still synced
    timer = cast(FakeTimer, dlg._opacity_timer)
    assert timer.single_shot is True
    assert timer.interval == dialog.OPACITY_DEBOUNCE_MS

    timer.fire()

    assert seen == [(dlg._detail_id, 0.5)]


def test_spin_change_updates_opacity_after_debounce(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_spin.setValue(25)

    assert seen == []
    assert dlg.opacity_slider.value() == 25  # synced
    cast(FakeTimer, dlg._opacity_timer).fire()
    assert seen == [(dlg._detail_id, 0.25)]


def test_blur_slider_updates_after_debounce(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_blur", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.blur_slider.setValue(6)

    assert seen == []  # debounced: nothing saved mid-drag
    assert cast(FakeSpin, dlg.blur_spin).value() == 6  # UI still synced
    timer = cast(FakeTimer, dlg._blur_timer)
    assert timer.single_shot is True
    assert timer.interval == dialog.OPACITY_DEBOUNCE_MS

    timer.fire()

    assert seen == [(dlg._detail_id, 6)]


def test_fit_combo_change_calls_action(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_background_fit", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    assert dlg.fit_combo.currentText() == "cover"
    dlg.fit_combo.setCurrentText("contain")

    assert seen == [(dlg._detail_id, "contain")]

    dlg.fit_combo.setCurrentText("fill")

    assert seen == [(dlg._detail_id, "contain"), (dlg._detail_id, "fill")]


def test_refresh_syncs_blur_and_fit_widgets(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)
    theme.settings["blur"] = 8
    theme.settings["background_fit"] = "contain"
    library.save_theme(theme)

    dlg.refresh_detail()

    assert dlg.blur_slider.value() == 8
    assert cast(FakeSpin, dlg.blur_spin).value() == 8
    assert dlg.fit_combo.currentText() == "contain"


def test_opacity_debounce_keeps_only_last_value(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_slider.setValue(40)
    dlg.opacity_slider.setValue(60)
    cast(FakeTimer, dlg._opacity_timer).fire()

    assert seen == [(dlg._detail_id, 0.6)]


def test_close_flushes_pending_opacity(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_slider.setValue(30)
    assert seen == []

    dlg.btn_detail_close.clicked.emit()  # accept()

    assert seen == [(dlg._detail_id, 0.3)]
    assert dlg.accepted is True


def test_esc_reject_flushes_pending_opacity(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_slider.setValue(30)
    assert seen == []

    dlg.reject()  # ESC path

    assert seen == [(dlg._detail_id, 0.3)]
    assert dlg.accepted is False


def test_pages_are_plain_widgets_not_dialogs(addon_mgr, fake_qt, lib_dir):
    """ESC must reach the main window: no nested QDialog may swallow it.

    A nested QDialog rejects ESC itself and hides only its own page, leaving
    a blank window that refresh() never repairs (only a restart fixed it).
    """
    dlg, _ = _open(addon_mgr, lib_dir)

    pages = [dlg.page_library, dlg.page_detail, *dlg.detail_stack.widgets]
    assert len(pages) == 2 + len(dlg.detail_stack.widgets) > 2
    for page in pages:
        assert isinstance(page, FakeWidget)
        assert not isinstance(page, FakeDialogBase)


def test_back_flushes_pending_opacity(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_opacity", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.opacity_slider.setValue(30)
    dlg.btn_back.clicked.emit()

    assert seen == [(dlg._detail_id, 0.3)]


def test_restore_default_via_primary_button(addon_mgr, fake_qt, lib_dir, monkeypatch):
    called = []
    monkeypatch.setattr(actions, "restore_default", lambda: called.append(True))
    dlg, _ = _open(addon_mgr, lib_dir)
    dlg.pages.setCurrentIndex(0)
    dlg.theme_list.setCurrentRow(0)

    assert dlg.btn_apply_list.text == "Restore Default"
    dlg.btn_apply_list.clicked.emit()

    assert called == [True]


def test_primary_button_label_follows_selection(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)
    dlg.pages.setCurrentIndex(0)
    dlg.theme_list.setCurrentRow(0)
    assert dlg.btn_apply_list.text == "Restore Default"

    dlg.theme_list.setCurrentRow(1)
    assert dlg.btn_apply_list.text == "Apply Theme"


def test_add_button_uses_name_dialog(addon_mgr, fake_qt, lib_dir, monkeypatch):
    created = {}

    class FakeNameDialog:
        def __init__(self, parent, title, label, initial="", max_length=60):
            created["parent"] = parent
            created["title"] = title
            created["initial"] = initial

        def exec(self):
            return 1

        def value(self):
            return "Fresh"

    _patch_text_dialog(monkeypatch, FakeNameDialog)
    dlg, _ = _open(addon_mgr, lib_dir)
    dlg.pages.setCurrentIndex(0)

    dlg.btn_add.clicked.emit()

    assert created["parent"] is dlg  # owned by the settings window
    assert created["title"] == "New Theme"
    assert created["initial"] == "My Theme"
    assert cast(FakeLabel, dlg.detail_name).text == "Fresh"


def test_add_button_creates_and_opens_detail(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    created = []

    class FakeNameDialog:
        def __init__(self, *args, **kwargs):
            pass

        def exec(self):
            return 1

        def value(self):
            return "Fresh"

    _patch_text_dialog(monkeypatch, FakeNameDialog)
    real_create = library.create_theme
    monkeypatch.setattr(
        library, "create_theme", lambda *a, **k: created.append(True) or real_create(*a, **k)
    )
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.pages.setCurrentIndex(0)

    dlg.btn_add.clicked.emit()

    assert created == [True]
    assert dlg.pages.currentIndex() == 1  # straight into the new theme
    assert cast(FakeLabel, dlg.detail_name).text == "Fresh"
    assert cast(FakeLabel, dlg.detail_status).text == "○ Preview"  # not auto-applied


def test_add_button_cancel_does_nothing(addon_mgr, fake_qt, lib_dir, monkeypatch):
    class CancelNameDialog:
        def __init__(self, *args, **kwargs):
            pass

        def exec(self):
            return 0

        def value(self):
            return "Should not save"

    _patch_text_dialog(monkeypatch, CancelNameDialog)
    library.set_active_id("")
    dlg = dialog.show_settings()

    dlg.btn_add.clicked.emit()

    assert dlg.pages.currentIndex() == 0
    assert len(library.list_themes()) == 1  # only B


def test_set_background_button_updates_preview(addon_mgr, fake_qt, lib_dir, monkeypatch, tmp_path):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)
    dlg.btn_customize.clicked.emit()  # open detail (view only)
    new = tmp_path / "ocean.jpg"
    new.write_bytes(b"ocean")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(new), "")
    )

    dlg.btn_set_bg.clicked.emit()

    assert dlg._detail_id and cast(FakeLabel, dlg.preview).pixmap is not None


def test_apply_button_on_list_applies_selected(
    addon_mgr, fake_qt, lib_dir, monkeypatch, silence_info
):
    from theme_store import library

    monkeypatch.setattr(actions, "redraw", lambda: None)
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)
    assert dlg.btn_apply_list.isEnabled() is True

    dlg.btn_apply_list.clicked.emit()

    assert library.get_active_id() == dlg._themes[0].id
    assert dlg.btn_apply_list.isEnabled() is False  # already active


def test_apply_on_default_row_restores(addon_mgr, fake_qt, lib_dir, monkeypatch, silence_info):
    """NOTES: Apply on Default row = Restore Default."""
    from theme_store import library

    monkeypatch.setattr(actions, "redraw", lambda: None)
    dlg, theme = _open(addon_mgr, lib_dir)  # active = B
    assert library.get_active_id() == theme.id
    dlg.pages.setCurrentIndex(0)
    dlg.theme_list.setCurrentRow(0)  # Default row
    assert dlg.btn_apply_list.isEnabled() is True  # something active -> can restore

    dlg.btn_apply_list.clicked.emit()

    assert library.get_active_id() == ""
    assert dlg.btn_apply_list.isEnabled() is False  # already default


def test_apply_on_default_row_disabled_when_already_default(
    addon_mgr, fake_qt, lib_dir
):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(0)

    assert dlg.btn_apply_list.isEnabled() is False


def test_rename_button_updates_name(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    created = {}

    class FakeNameDialog:
        def __init__(self, parent, title, label, initial="", max_length=60):
            created["parent"] = parent
            created["initial"] = initial

        def exec(self):
            return 1

        def value(self):
            return "Renamed"

    _patch_text_dialog(monkeypatch, FakeNameDialog)
    monkeypatch.setattr(actions, "redraw", lambda: None)
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)
    assert dlg.btn_rename.isEnabled() is True

    dlg.btn_rename.clicked.emit()

    assert created["parent"] is dlg  # owned by the settings window
    assert created["initial"] == "B"
    renamed = library.get_theme(dlg._themes[0].id)
    assert renamed is not None and renamed.name == "Renamed"
    assert cast(FakeList, dlg.theme_list).rows[1] == "Renamed"


def test_rename_dialog_cancel_keeps_name(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    from theme_store import library

    class CancelNameDialog:
        def __init__(self, *args, **kwargs):
            pass

        def exec(self):
            return 0

        def value(self):
            return "Should not save"

    _patch_text_dialog(monkeypatch, CancelNameDialog)
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)

    dlg.btn_rename.clicked.emit()

    unchanged = library.get_theme(dlg._themes[0].id)
    assert unchanged is not None and unchanged.name == "B"


def test_duplicate_button_creates_and_selects_clone(
    addon_mgr, fake_qt, lib_dir, monkeypatch, silence_info
):
    from theme_store import library

    monkeypatch.setattr(actions, "redraw", lambda: None)
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)
    assert dlg.btn_duplicate.isEnabled() is True

    dlg.btn_duplicate.clicked.emit()

    rows = cast(FakeList, dlg.theme_list).rows
    assert rows[1:] == ["B", "B copy"]
    assert dlg.theme_list.currentRow() == 2  # clone selected
    assert dlg._selected_id() == "b-copy"
    assert library.get_active_id() == ""  # clone not applied


def test_duplicate_button_disabled_on_default_row(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(0)

    assert dlg.btn_duplicate.isEnabled() is False


def test_duplicate_button_prefills_name_and_creates(
    addon_mgr, fake_qt, lib_dir, monkeypatch, silence_info
):
    from theme_store import library

    created = {}

    class FakeNameDialog:
        def __init__(self, parent, title, label, initial="", max_length=60):
            created["parent"] = parent
            created["initial"] = initial

        def exec(self):
            return 1

        def value(self):
            return "B copy edited"

    _patch_text_dialog(monkeypatch, FakeNameDialog)
    monkeypatch.setattr(actions, "redraw", lambda: None)
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)

    dlg.btn_duplicate.clicked.emit()

    assert created["parent"] is dlg  # owned by the settings window
    assert created["initial"] == "B copy"
    rows = cast(FakeList, dlg.theme_list).rows
    assert rows[1:] == ["B", "B copy edited"]
    assert dlg._selected_id() != ""


def test_duplicate_button_cancel_creates_nothing(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    from theme_store import library

    class CancelNameDialog:
        def __init__(self, *args, **kwargs):
            pass

        def exec(self):
            return 0

        def value(self):
            return "Should not save"

    _patch_text_dialog(monkeypatch, CancelNameDialog)
    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)

    dlg.btn_duplicate.clicked.emit()

    assert len(library.list_themes()) == 1  # only B


def test_export_button_exports_selected(addon_mgr, fake_qt, lib_dir, monkeypatch):
    called = []
    monkeypatch.setattr(
        actions, "export_theme_file", lambda tid: called.append(tid) or Path("x")
    )
    dlg, theme = _open(addon_mgr, lib_dir)
    dlg.pages.setCurrentIndex(0)
    dlg.theme_list.blockSignals(True)
    dlg.theme_list.setCurrentRow(1)
    dlg.theme_list.blockSignals(False)

    dlg.btn_export.clicked.emit()

    assert called == [theme.id]


def test_import_button_refreshes_after_import(
    addon_mgr, fake_qt, lib_dir, monkeypatch, tmp_path
):
    from theme_store import bundle as bundle_mod
    from theme_store import library

    monkeypatch.setattr(
        actions, "import_theme_file", lambda: bundle_mod.ImportReport()
    )
    dlg, _ = _open(addon_mgr, lib_dir)
    dlg.pages.setCurrentIndex(0)
    src = tmp_path / "new.png"
    src.write_bytes(b"n")
    library.create_theme_from_image(src, name="New")

    dlg.btn_import.clicked.emit()

    assert _rows(dlg) == [dialog.DEFAULT_LABEL, "B", "New"]


def test_singleton_reused_and_refreshed(addon_mgr, fake_qt, lib_dir, tmp_path):
    from theme_store import library

    first, _ = _open(addon_mgr, lib_dir)
    src = tmp_path / "c.png"
    src.write_bytes(b"y")
    library.create_theme_from_image(src, name="C")

    second = dialog.show_settings()

    assert second is first
    second.pages.setCurrentIndex(0)
    assert _rows(second) == [dialog.DEFAULT_LABEL, "B", "C"]


def test_destroyed_clears_singleton(addon_mgr, fake_qt, lib_dir):
    from theme_store import dialog_main as main_mod

    dlg, _ = _open(addon_mgr, lib_dir)
    dlg.destroyed.emit()
    assert main_mod._instance is None
    assert dialog.show_settings() is not dlg


def test_delete_button_disabled_without_active(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    assert dlg.btn_delete.isEnabled() is False

    library.set_active_id(dlg._themes[0].id)
    dlg.refresh_library()

    assert dlg.btn_delete.isEnabled() is True


def test_actions_parent_dialogs_to_settings_window(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    dlg, _ = _open(addon_mgr, lib_dir)
    dlg.pages.setCurrentIndex(0)
    dlg.theme_list.setCurrentRow(1)
    seen = []

    def fake_delete(_theme_id):
        seen.append(actions._active_parent)
        return False

    monkeypatch.setattr(actions, "delete_theme", fake_delete)
    dlg.btn_delete.clicked.emit()

    assert seen == [dlg]
    assert actions._active_parent is None  # restored afterwards


def test_delete_button_confirmed_removes_file(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)
    dlg, theme = _open(addon_mgr, lib_dir)
    d, _ = lib_dir
    dlg.pages.setCurrentIndex(0)

    dlg.btn_delete.clicked.emit()

    # button acts on the selected row (active theme's row here)
    assert not (d / theme.id).exists()
    assert library.get_active_id() == ""
    assert _rows(dlg) == [dialog.DEFAULT_LABEL]


def test_delete_button_cancelled_keeps_file(addon_mgr, fake_qt, lib_dir, monkeypatch):
    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)
    dlg, theme = _open(addon_mgr, lib_dir)
    d, _ = lib_dir
    dlg.pages.setCurrentIndex(0)

    dlg.btn_delete.clicked.emit()

    assert (d / theme.id).exists()
    assert library.get_active_id() == theme.id


def test_delete_button_on_default_row_does_nothing(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    asked = []
    monkeypatch.setattr(
        actions, "askUser", lambda *a, **k: asked.append(True) or True
    )
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    dlg.btn_delete.clicked.emit()

    assert asked == []


# -- CSS tab -------------------------------------------------------------


def _open_css(addon_mgr, fake_qt, lib_dir):
    dlg, theme = _open(addon_mgr, lib_dir)
    assert dlg.pages.currentIndex() == 1
    return dlg, theme


def test_css_tab_lists_all_targets(addon_mgr, fake_qt, lib_dir):
    from theme_store.library import CSS_TARGETS

    dlg, _ = _open_css(addon_mgr, fake_qt, lib_dir)

    rows = cast(FakeList, dlg.css_list).rows
    assert rows == list(CSS_TARGETS)  # no checkmarks yet
    assert dlg.css_enable.isChecked() is True


def test_css_edit_creates_file_and_saves(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    created = {}

    class FakeEditor:
        def __init__(self, parent, title, initial, on_save):
            created["title"] = title
            created["initial"] = initial
            created["on_save"] = on_save

        def exec(self):
            created["opened"] = True
            return 0

    _patch_css_editor(monkeypatch, FakeEditor)
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)
    dlg.css_list.setCurrentRow(3)  # reviewer
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    dlg.btn_css_edit.clicked.emit()

    assert created["title"] == "reviewer.css"
    assert "reviewer" in created["initial"]  # starter template
    # Opening the editor must not touch disk — Cancel leaves no file behind.
    assert not (theme.dir / "css" / "reviewer.css").exists()
    stored_before = library.get_theme(theme.id)
    assert stored_before is not None
    assert "reviewer.css" not in stored_before.assets.get("css", [])
    assert cast(FakeList, dlg.css_list).rows[3] == "reviewer"  # no checkmark yet
    created["on_save"]("body { color: red; }")
    assert redrawn == [True]
    assert (theme.dir / "css" / "reviewer.css").read_text() == "body { color: red; }"
    stored = library.get_theme(theme.id)
    assert stored is not None
    assert "reviewer.css" in stored.assets["css"]
    assert cast(FakeList, dlg.css_list).rows[3] == "reviewer \u2713"


def test_css_edit_cancel_creates_nothing(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    opened = {}

    class CancelEditor:
        def __init__(self, parent, title, initial, on_save):
            opened["title"] = title
            opened["initial"] = initial
            # Cancel: exec returns without ever calling on_save.

        def exec(self):
            return 0

    _patch_css_editor(monkeypatch, CancelEditor)
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)
    dlg.css_list.setCurrentRow(3)  # reviewer (no custom file yet)

    dlg.btn_css_edit.clicked.emit()

    assert opened["title"] == "reviewer.css"
    assert "reviewer" in opened["initial"]  # starter preview, not a file
    assert not (theme.dir / "css" / "reviewer.css").exists()
    stored = library.get_theme(theme.id)
    assert stored is not None
    assert "reviewer.css" not in stored.assets.get("css", [])
    assert redrawn == []
    dlg.refresh_css_list()
    assert cast(FakeList, dlg.css_list).rows[3] == "reviewer"  # still no checkmark


def test_css_edit_opens_existing_content(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    created = {}

    class FakeEditor:
        def __init__(self, parent, title, initial, on_save):
            created["initial"] = initial

        def exec(self):
            return 0

    _patch_css_editor(monkeypatch, FakeEditor)
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)
    library.add_css_file(theme.id, "toolbar")
    (theme.dir / "css" / "toolbar.css").write_text("old")
    dlg.refresh_css_list()
    dlg.css_list.setCurrentRow(5)  # toolbar

    dlg.btn_css_edit.clicked.emit()

    assert created["initial"] == "old"


def test_css_toggle_calls_set_enabled(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(
        actions, "set_css_enabled", lambda tid, val: seen.append((tid, val))
    )
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)

    dlg.css_enable.setChecked(False)

    assert seen == [(theme.id, False)]


def test_css_open_folder(addon_mgr, fake_qt, lib_dir, monkeypatch):
    opened = []
    monkeypatch.setattr(actions, "open_css_folder", lambda tid: opened.append(tid))
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)

    dlg.btn_css_folder.clicked.emit()

    assert opened == [theme.id]


def test_css_reset_rewrites_starter(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)
    library.add_css_file(theme.id, "reviewer")
    (theme.dir / "css" / "reviewer.css").write_text("custom!")
    dlg.refresh_css_list()
    dlg.css_list.setCurrentRow(3)  # reviewer

    dlg.btn_css_reset.clicked.emit()

    content = (theme.dir / "css" / "reviewer.css").read_text()
    assert "reviewer" in content and "custom!" not in content


def test_css_reset_cancelled_keeps_content(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)
    library.add_css_file(theme.id, "reviewer")
    (theme.dir / "css" / "reviewer.css").write_text("custom!")
    dlg.refresh_css_list()
    dlg.css_list.setCurrentRow(3)  # reviewer

    dlg.btn_css_reset.clicked.emit()

    assert (theme.dir / "css" / "reviewer.css").read_text() == "custom!"


def test_css_reset_button_only_enabled_with_file(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open_css(addon_mgr, fake_qt, lib_dir)

    assert dlg.btn_css_reset.isEnabled() is False
    assert dlg.btn_css_delete.isEnabled() is False

    dlg.css_list.setCurrentRow(0)

    assert dlg.btn_css_reset.isEnabled() is False
    assert dlg.btn_css_delete.isEnabled() is False


def test_css_delete_button_removes_file(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    monkeypatch.setattr(actions, "askUser", lambda *a, **k: True)
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)
    library.add_css_file(theme.id, "reviewer")
    dlg.refresh_css_list()
    dlg.css_list.setCurrentRow(3)  # reviewer

    dlg.btn_css_delete.clicked.emit()

    assert not (theme.dir / "css" / "reviewer.css").exists()
    assert cast(FakeList, dlg.css_list).rows[3] == "reviewer"  # ✓ gone
    assert dlg.btn_css_delete.isEnabled() is False


def test_css_delete_button_cancelled_keeps_file(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    monkeypatch.setattr(actions, "askUser", lambda *a, **k: False)
    dlg, theme = _open_css(addon_mgr, fake_qt, lib_dir)
    library.add_css_file(theme.id, "reviewer")
    dlg.refresh_css_list()
    dlg.css_list.setCurrentRow(3)  # reviewer

    dlg.btn_css_delete.clicked.emit()

    assert (theme.dir / "css" / "reviewer.css").exists()


# -- gear icon (NOTES) + library thumbnails (NOTES shortcut) --------


def test_library_list_shows_thumbnails(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    assert cast(FakeList, dlg.theme_list).icon_size is not None
    assert cast(FakeList, dlg.theme_list).uniform_sizes is True
    item = cast(FakeList, dlg.theme_list).item(1)
    assert item is not None and item.icon is not None  # status lane + thumb
    # Full status icon: indicator lane + square thumb, never source-shaped.
    assert item.icon.pixmap.width() == dialog.STATUS_ICON_W
    assert item.icon.pixmap.height() == dialog.THUMB_SIZE
    # Thumbnail is blitted right of the lane.
    # INDICATOR_W lives in dialog_consts after the 4b split.
    from theme_store import dialog_consts as consts_mod

    assert item.icon.pixmap._blits[0][0] == consts_mod.INDICATOR_W


def test_library_list_without_background_has_lane_only_icon(
    addon_mgr, fake_qt, tmp_path, monkeypatch
):
    from theme_store import library

    empty = tmp_path / "library"
    empty.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", empty)
    library.create_theme("Blank")
    library.set_active_id("")
    dlg = dialog.show_settings()

    # No image, but the row still reserves the full lane so text aligns.
    icon = cast(FakeList, dlg.theme_list).item(1).icon
    assert icon is not None
    assert (icon.pixmap.width(), icon.pixmap.height()) == (
        dialog.STATUS_ICON_W,
        dialog.THUMB_SIZE,
    )
    assert icon.pixmap._blits == []  # no thumbnail drawn


def test_detail_gear_preview_and_clear(addon_mgr, fake_qt, lib_dir, tmp_path):
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)
    assert "(default gear)" in cast(FakeLabel, dlg.gear_preview).text
    assert dlg.btn_clear_gear.isEnabled() is False

    gear_src = tmp_path / "gears.png"
    gear_src.write_bytes(b"gear")
    library.set_gear(theme.id, gear_src)
    dlg.refresh_detail()

    assert cast(FakeLabel, dlg.gear_preview).pixmap is not None
    assert dlg.btn_clear_gear.isEnabled() is True


def test_set_gear_button_updates_preview(addon_mgr, fake_qt, lib_dir, monkeypatch, tmp_path):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()
    dlg.theme_list.setCurrentRow(1)
    dlg.btn_customize.clicked.emit()
    new = tmp_path / "gears.png"
    new.write_bytes(b"gear")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(new), "")
    )
    monkeypatch.setattr(actions, "redraw", lambda: None)

    dlg.btn_set_gear.clicked.emit()

    assert cast(FakeLabel, dlg.gear_preview).pixmap is not None
    assert library.get_theme(dlg._detail_id).gear_path is not None


def test_clear_gear_button_removes_icon(addon_mgr, fake_qt, lib_dir, monkeypatch, tmp_path):
    from theme_store import library

    gear_src = tmp_path / "gears.png"
    gear_src.write_bytes(b"gear")
    _, theme = lib_dir
    library.set_gear(theme.id, gear_src)
    library.set_active_id(theme.id)
    dlg = dialog.show_settings()
    assert dlg.pages.currentIndex() == 1
    assert dlg.btn_clear_gear.isEnabled() is True

    monkeypatch.setattr(actions, "redraw", lambda: None)
    dlg.btn_clear_gear.clicked.emit()

    assert library.get_theme(theme.id).gear_path is None
    assert "(default gear)" in cast(FakeLabel, dlg.gear_preview).text


# -- Images tab: consistent section pattern ----------------------------------


def test_images_sections_share_layout_pattern(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)

    # Both image slots: enable-checkbox header + preview + Set/Clear pair.
    assert isinstance(dlg.bg_enable, FakeCheck)
    assert isinstance(dlg.gear_enable, FakeCheck)
    assert dlg.btn_clear_bg.text == "Clear"
    assert dlg.btn_clear_gear.text == "Clear"
    assert dlg.btn_set_bg.text == "Set Background..."
    assert dlg.btn_set_gear.text == "Set Gear..."
    assert cast(FakeLabel, dlg.gear_preview).min_size == (
        dialog.GEAR_PREVIEW_SIZE,
        dialog.GEAR_PREVIEW_SIZE,
    )


def test_images_enable_states_without_images(
    addon_mgr, fake_qt, tmp_path, monkeypatch
):
    from theme_store import library

    empty = tmp_path / "library"
    empty.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", empty)
    blank = library.create_theme("Blank")
    library.set_active_id(blank.id)
    dlg = dialog.show_settings()

    assert dlg.bg_enable.isEnabled() is False
    assert dlg.bg_enable.isChecked() is False
    assert dlg.gear_enable.isEnabled() is False
    assert dlg.btn_clear_bg.isEnabled() is False
    assert dlg.btn_clear_gear.isEnabled() is False
    assert cast(FakeSpin, dlg.opacity_spin).isEnabled() is False
    assert dlg.opacity_slider.isEnabled() is False
    assert "(no background image yet)" in cast(FakeLabel, dlg.preview).text
    assert cast(FakeLabel, dlg.preview).pixmap.isNull() is True


def test_images_enable_states_with_images(addon_mgr, fake_qt, lib_dir, tmp_path):
    from theme_store import library

    gear_src = tmp_path / "gears.png"
    gear_src.write_bytes(b"gear")
    _, theme = lib_dir
    library.set_gear(theme.id, gear_src)
    library.set_active_id(theme.id)
    dlg = dialog.show_settings()

    assert dlg.bg_enable.isEnabled() is True
    assert dlg.bg_enable.isChecked() is True
    assert dlg.gear_enable.isChecked() is True
    assert cast(FakeSpin, dlg.opacity_spin).isEnabled() is True
    assert dlg.btn_clear_bg.isEnabled() is True
    assert dlg.btn_clear_gear.isEnabled() is True


def test_bg_toggle_disables_rendering(addon_mgr, fake_qt, lib_dir):
    from theme_store import library
    from theme_store import styling

    dlg, theme = _open(addon_mgr, lib_dir)
    assert styling.build_css() != ""

    dlg.bg_enable.setChecked(False)

    assert library.get_theme(theme.id).background_enabled is False
    assert styling.build_css() == ""
    assert "(background disabled)" in cast(FakeLabel, dlg.preview).text
    assert cast(FakeLabel, dlg.preview).pixmap.isNull() is True
    assert cast(FakeSpin, dlg.opacity_spin).isEnabled() is False
    assert dlg.opacity_slider.isEnabled() is False

    dlg.bg_enable.setChecked(True)

    assert styling.build_css() != ""
    assert cast(FakeLabel, dlg.preview).pixmap.isNull() is False


def test_gear_toggle_disables_rendering(
    addon_mgr, fake_qt, lib_dir, monkeypatch, tmp_path
):
    from theme_store import library
    from theme_store import styling

    gear_src = tmp_path / "gears.png"
    gear_src.write_bytes(b"gear")
    _, theme = lib_dir
    library.set_gear(theme.id, gear_src)
    library.set_active_id(theme.id)
    dlg = dialog.show_settings()
    assert "img.gears" in styling.build_gear_css()

    monkeypatch.setattr(actions, "redraw", lambda: None)
    dlg.gear_enable.setChecked(False)

    assert library.get_theme(theme.id).gear_enabled is False
    assert styling.build_gear_css() == ""
    assert "(gear disabled)" in cast(FakeLabel, dlg.gear_preview).text

    dlg.gear_enable.setChecked(True)

    assert "img.gears" in styling.build_gear_css()


def test_clear_bg_button_removes_image(addon_mgr, fake_qt, lib_dir, monkeypatch):
    from theme_store import library

    monkeypatch.setattr(actions, "redraw", lambda: None)
    dlg, theme = _open(addon_mgr, lib_dir)
    d, _ = lib_dir
    dlg.pages.setCurrentIndex(1)

    dlg.btn_clear_bg.clicked.emit()

    assert not (theme.dir / "bg" / "b.png").exists()
    assert library.get_theme(theme.id).background_path is None
    assert "(no background image yet)" in cast(FakeLabel, dlg.preview).text
    assert dlg.btn_clear_bg.isEnabled() is False
    assert dlg.bg_enable.isEnabled() is False
    # Library row keeps its lane icon (blank, same size) so text stays aligned.
    icon = cast(FakeList, dlg.theme_list).item(1).icon
    assert icon is not None
    assert icon.pixmap._blits == []
    assert (icon.pixmap.width(), icon.pixmap.height()) == (
        dialog.STATUS_ICON_W,
        dialog.THUMB_SIZE,
    )


def test_set_bg_after_disable_reenables(
    addon_mgr, fake_qt, lib_dir, monkeypatch, tmp_path
):
    from theme_store import library

    _, theme = lib_dir
    library.set_image_enabled(theme.id, "background", False)
    library.set_active_id(theme.id)
    dlg = dialog.show_settings()
    assert dlg.bg_enable.isChecked() is False

    new = tmp_path / "ocean.jpg"
    new.write_bytes(b"ocean")
    monkeypatch.setattr(
        actions.QFileDialog, "getOpenFileName", lambda *a, **k: (str(new), "")
    )
    monkeypatch.setattr(actions, "redraw", lambda: None)

    dlg.btn_set_bg.clicked.emit()

    assert library.get_theme(theme.id).background_enabled is True
    assert dlg.bg_enable.isChecked() is True


def test_library_rows_have_uniform_height(addon_mgr, fake_qt, tmp_path, monkeypatch):
    """Rows stay the same height no matter the image shape."""
    from theme_store import library

    d = tmp_path / "library"
    d.mkdir()
    monkeypatch.setattr(library, "LIBRARY_DIR", d)
    for name in ("tall.png", "wide.png"):
        src = tmp_path / name
        src.write_bytes(b"x")
        library.create_theme_from_image(src, name=name)
    library.set_active_id("")
    dlg = dialog.show_settings()

    lst = cast(FakeList, dlg.theme_list)
    assert lst.uniform_sizes is True
    icons = [lst.item(i).icon for i in (1, 2)]
    assert all(ic is not None for ic in icons)
    sizes = {(ic.pixmap.width(), ic.pixmap.height()) for ic in icons}
    assert sizes == {(dialog.STATUS_ICON_W, dialog.THUMB_SIZE)}


def test_status_pill_marks_active_only(addon_mgr, fake_qt):
    # Imports follow the 4b split (consts -> dialog_consts, helpers -> dialog_widgets).
    from theme_store.dialog_consts import INDICATOR_W, PILL_H, PILL_W, THUMB_SIZE
    from theme_store.dialog_widgets import _status_thumb

    brush = FakeBrush("highlight")

    on = _status_thumb(FakePixmap("x"), True, brush)
    assert (on.width(), on.height()) == (INDICATOR_W + THUMB_SIZE, THUMB_SIZE)
    assert on._pill == (
        (INDICATOR_W - PILL_W) // 2,
        (THUMB_SIZE - PILL_H) // 2,
        PILL_W,
        PILL_H,
        2,
        2,
    )
    assert on._brush.name == "highlight"
    assert on._blits[0][0] == INDICATOR_W  # thumb sits right of the lane

    off = _status_thumb(FakePixmap("x"), False, brush)
    assert off._pill is None
    assert off._blits != []  # thumbnail still drawn


def test_library_active_row_shows_pill(addon_mgr, fake_qt, lib_dir, tmp_path):
    from theme_store import library

    src = tmp_path / "c.png"
    src.write_bytes(b"y")
    other = library.create_theme_from_image(src, name="C")
    _, active_theme = lib_dir
    library.set_active_id(active_theme.id)
    dlg = dialog.show_settings()

    active_row = [t.id for t in dlg._themes].index(active_theme.id) + 1
    assert dlg.theme_list.item(active_row).icon.pixmap._pill is not None
    other_row = [t.id for t in dlg._themes].index(other.id) + 1
    assert dlg.theme_list.item(other_row).icon.pixmap._pill is None
    assert dlg.theme_list.item(0).icon.pixmap._pill is None  # Default idle


def test_default_row_shows_pill_when_active(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.set_active_id("")
    dlg = dialog.show_settings()

    assert dlg.theme_list.item(0).icon.pixmap._pill is not None


def test_square_thumb_center_crops(fake_qt):
    # Use the dialog helper directly with the fake pixmap class.
    # Import follows the 4b split (helper now lives in dialog_widgets).
    from theme_store.dialog_widgets import _square_thumb

    class P:
        def __init__(self, w, h):
            self._w, self._h = w, h

        def scaled(self, w, h, aspect, mode):
            assert aspect == "expanding"
            scale = max(w / self._w, h / self._h)
            return P(int(self._w * scale), int(self._h * scale))

        def width(self):
            return self._w

        def height(self):
            return self._h

        def copy(self, x, y, w, h):
            self.copied = (x, y, w, h)
            out = P(w, h)
            return out

    thumb = _square_thumb(P(60, 120), 48)  # tall image
    assert (thumb.width(), thumb.height()) == (48, 48)
    thumb2 = _square_thumb(P(120, 60), 48)  # wide image
    assert (thumb2.width(), thumb2.height()) == (48, 48)


def test_search_filters_rows_like(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    library.create_theme("Sunset Beach")
    library.create_theme("Mountain View")
    dlg, _ = _open(addon_mgr, lib_dir)

    assert dlg.theme_list.count() == 4  # Default + B + 2 new
    dlg.search_box.setText("SUN")  # case-insensitive LIKE

    visible = [
        row
        for row in range(dlg.theme_list.count())
        if not dlg.theme_list.isRowHidden(row)
    ]
    assert visible == [dlg.theme_list.currentRow()]
    assert dlg._themes[visible[0] - 1].name == "Sunset Beach"

    dlg.btn_search_clear.clicked.emit()
    assert dlg.search_box.text() == ""
    assert all(
        not dlg.theme_list.isRowHidden(row)
        for row in range(dlg.theme_list.count())
    )


def test_search_no_match_disables_actions(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.search_box.setText("zzz-no-such-theme")

    assert dlg.theme_list.currentRow() == -1
    assert dlg.btn_apply_list.isEnabled() is False
    assert dlg.btn_delete.isEnabled() is False

    dlg.btn_search_clear.clicked.emit()
    # Back at row 0 (Default): nothing deletable, but Restore is live
    # because theme B from the fixture is still active.
    assert dlg.theme_list.currentRow() == 0
    assert dlg.btn_delete.isEnabled() is False
    assert dlg.btn_apply_list.text == "Restore Default"
    assert dlg.btn_apply_list.isEnabled() is True


def test_open_folder_passes_selected_theme(addon_mgr, fake_qt, lib_dir, monkeypatch):
    import theme_store.actions as actions_mod
    from theme_store import library

    target = library.create_theme("Target")
    dlg, _ = _open(addon_mgr, lib_dir)
    seen = []
    monkeypatch.setattr(
        actions_mod, "open_theme_folder", lambda tid="": seen.append(tid)
    )

    dlg._select_theme(target.id)
    dlg.btn_folder.clicked.emit()
    assert seen == [target.id]

    dlg.theme_list.setCurrentRow(0)  # Default row -> library fallback
    dlg.btn_folder.clicked.emit()
    assert seen == [target.id, ""]


def test_f2_opens_rename_for_selected_theme(addon_mgr, fake_qt, lib_dir, monkeypatch):
    opened = []

    class FakeNameDialog:
        def __init__(self, parent, title, label, initial=""):
            opened.append((title, initial))

        def exec(self):
            return 0  # cancel: only the opening matters here

    _patch_text_dialog(monkeypatch, FakeNameDialog)
    dlg, theme = _open(addon_mgr, lib_dir)

    assert dlg._shortcut_rename.key == "F2"
    # Qt binding lives in dialog_main after the 4b split.
    from theme_store import dialog_main as main_mod

    assert (
        dlg._shortcut_rename.context
        == main_mod.Qt.ShortcutContext.WidgetWithChildrenShortcut
    )

    dlg._shortcut_rename.activated.emit()
    assert opened == [("Rename Theme", theme.name)]

    dlg.theme_list.setCurrentRow(0)  # Default row: nothing to rename
    dlg._shortcut_rename.activated.emit()
    assert len(opened) == 1


def test_library_double_click_left_button_only(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    """Double-click opens the theme with the left button only."""
    import sys

    from theme_store import dialog_consts as consts_mod

    class FakeButtons:
        LeftButton = 1
        RightButton = 2

    held = {"buttons": 2}

    class FakeApp:
        @staticmethod
        def mouseButtons():
            return held["buttons"]

    stub_qt = sys.modules["aqt.qt"]
    monkeypatch.setattr(stub_qt, "QApplication", FakeApp, raising=False)
    monkeypatch.setattr(stub_qt.Qt, "MouseButton", FakeButtons, raising=False)

    dlg, theme = _open(addon_mgr, lib_dir)
    dlg._on_back()  # library page, theme row selected
    assert dlg.pages.currentIndex() == consts_mod.PAGE_LIBRARY

    dlg._on_library_activated()  # right button: select only
    assert dlg.pages.currentIndex() == consts_mod.PAGE_LIBRARY

    held["buttons"] = 1
    dlg._on_library_activated()  # left button: opens detail
    assert dlg.pages.currentIndex() == consts_mod.PAGE_DETAIL
    assert dlg._detail_id == theme.id


def test_delete_shortcut_removes_selected_theme(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)

    assert dlg._shortcut_delete.key == "Delete"
    dlg._shortcut_delete.activated.emit()

    assert library.get_theme(theme.id) is None

    dlg._shortcut_delete.activated.emit()  # Default row: nothing to delete
    assert library.get_theme(theme.id) is None


def test_about_dialog_has_fixed_size(addon_mgr, fake_qt):
    import theme_store.dialog as dialog_mod
    from theme_store import dialog_consts as consts_mod

    about = dialog_mod.AboutDialog(parent=None)

    assert about.fixed_width == consts_mod.ABOUT_WIDTH
    assert about.fixed_height == about.height()


def test_areas_combo_change_calls_action(addon_mgr, fake_qt, lib_dir, monkeypatch):
    seen = []
    monkeypatch.setattr(actions, "set_background_areas", lambda tid, v: seen.append((tid, v)))
    dlg, _ = _open(addon_mgr, lib_dir)

    assert dlg.areas_combo.currentText() == "Main area only"
    dlg.areas_combo.setCurrentText("All areas")

    assert seen == [(dlg._detail_id, "all")]


def test_refresh_syncs_areas_widget(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)
    theme.settings["background_areas"] = "all"
    library.save_theme(theme)

    dlg.refresh_detail()

    assert dlg.areas_combo.currentText() == "All areas"


def test_toolbar_sections_always_settable(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)  # Show on = main (default)

    # Set buttons are never locked by "Show on"; per-area images work
    # even when the main background stays on the main view only.
    assert dlg.btn_set_tb.isEnabled() is True
    assert dlg.btn_set_tb_bottom.isEnabled() is True
    # Nothing set yet: no Enable/Clear to act on.
    assert dlg.tb_enable.isEnabled() is False
    assert dlg.btn_clear_tb.isEnabled() is False


def test_toolbar_own_image_enables_toggle(addon_mgr, fake_qt, lib_dir):
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)
    src = library.LIBRARY_DIR.parent / "tb.png"
    src.write_bytes(b"tb")
    library.set_toolbar(theme.id, src)
    dlg.refresh_detail()

    assert dlg.tb_enable.isEnabled() is True
    assert dlg.tb_enable.isChecked() is True
    assert dlg.btn_clear_tb.isEnabled() is True
    assert cast(FakeLabel, dlg.tb_preview).pixmap is not None
    # The other toolbar is untouched.
    assert dlg.tb_bottom_enable.isEnabled() is False


def test_toolbar_set_and_clear_use_their_own_slots(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)
    theme.settings["background_areas"] = "all"
    library.save_theme(theme)
    dlg.refresh_detail()

    calls = []
    # F-06 uses explicit mapping (no getattr): patching actions.* is enough.
    monkeypatch.setattr(
        actions, "set_theme_toolbar", lambda tid: calls.append(("set", "toolbar"))
    )
    monkeypatch.setattr(
        actions,
        "clear_theme_toolbar",
        lambda tid: calls.append(("clear", "toolbar")),
    )
    monkeypatch.setattr(
        actions,
        "set_theme_toolbar_bottom",
        lambda tid: calls.append(("set", "toolbar_bottom")),
    )

    dlg.btn_set_tb.clicked.emit()
    dlg.btn_set_tb_bottom.clicked.emit()

    assert calls == [("set", "toolbar"), ("set", "toolbar_bottom")]


def test_footer_has_about_and_support_buttons(addon_mgr, fake_qt, lib_dir):
    dlg, _ = _open(addon_mgr, lib_dir)

    # No version text in the footer — it lives in the About dialog.
    assert not hasattr(dlg, "version_label")
    assert not hasattr(dlg, "version_label_detail")
    assert cast(FakeButton, dlg.btn_about).text == "About"
    assert cast(FakeButton, dlg.btn_about_detail).text == "About"
    assert cast(FakeButton, dlg.btn_support).text == "Support"
    assert cast(FakeButton, dlg.btn_support_detail).text == "Support"


def test_support_buttons_open_about(addon_mgr, fake_qt, lib_dir, monkeypatch):
    opened = []

    class FakeAbout:
        def __init__(self, parent=None):
            self.parent = parent

        def exec(self):
            opened.append(self.parent)
            return 1

    _patch_about_dialog(monkeypatch, FakeAbout)
    dlg, _ = _open(addon_mgr, lib_dir)

    dlg.btn_about.clicked.emit()
    dlg.btn_support.clicked.emit()
    dlg.btn_about_detail.clicked.emit()
    dlg.btn_support_detail.clicked.emit()

    assert opened == [dlg, dlg, dlg, dlg]


def test_about_dialog_content(addon_mgr, fake_qt):
    import theme_store.dialog as dialog_mod
    from theme_store import bundle as bundle_mod
    from theme_store import const as const_mod

    about = dialog_mod.AboutDialog(parent=None)

    assert about.title == "About Theme Store"
    assert "Theme Store" in about.header.text
    assert bundle_mod.addon_version() in about.version_label.text
    assert "not6248" in about.credits.text
    assert const_mod.REPO_URL in about.repo.text


def test_about_inner_support_shares_outer_style(addon_mgr, fake_qt, lib_dir):
    import theme_store.dialog as dialog_mod
    from theme_store import dialog_qss as qss_mod

    dlg, _ = _open(addon_mgr, lib_dir)
    about = dialog_mod.AboutDialog(parent=dlg)

    outer = cast(FakeButton, dlg.btn_support)
    inner = cast(FakeButton, about.btn_support_inner)
    assert inner.text == outer.text == "Support"
    assert inner.style_sheet == outer.style_sheet
    assert inner.style_sheet == qss_mod.SUPPORT_BUTTON_STYLE
    # Real coffee-cup glyph on both (drawn in code, no asset file).
    assert outer.icon is not None and outer.icon.pixmap is not None
    assert inner.icon is not None and inner.icon.pixmap is not None


def test_about_inner_support_without_url_shows_info(addon_mgr, fake_qt, monkeypatch):
    # Patch where AboutDialog looks it up (dialog_widgets, 4b split).
    import theme_store.dialog as dialog_mod
    import theme_store.dialog_widgets as widgets_mod

    monkeypatch.setattr(widgets_mod, "SUPPORT_URL", "")
    noticed = []
    monkeypatch.setattr(
        widgets_mod, "showInfo", lambda msg, parent=None: noticed.append(msg)
    )
    about = dialog_mod.AboutDialog(parent=None)

    about.btn_support_inner.clicked.emit()

    assert noticed == ["Donate link coming soon."]


def test_about_inner_support_with_url_opens_browser(
    addon_mgr, fake_qt, monkeypatch
):
    # Patch where AboutDialog looks it up (dialog_widgets, 4b split).
    import theme_store.dialog as dialog_mod
    import theme_store.dialog_widgets as widgets_mod

    monkeypatch.setattr(widgets_mod, "SUPPORT_URL", "https://ko-fi.com/test")
    about = dialog_mod.AboutDialog(parent=None)

    about.btn_support_inner.clicked.emit()

    widgets_mod.QUrl.assert_called_once_with("https://ko-fi.com/test")
    widgets_mod.QDesktopServices.openUrl.assert_called_once_with(
        widgets_mod.QUrl.return_value
    )


def test_save_css_write_failure_notifies(addon_mgr, fake_qt, lib_dir, monkeypatch):
    # F-03: write failure must not be silent (was: return with no redraw/error).
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)

    fake_path = theme.dir / "css" / "reviewer.css"
    monkeypatch.setattr(library, "add_css_file", lambda tid, target: fake_path)

    def _boom(path, text):
        raise OSError("disk full")

    monkeypatch.setattr("theme_store.dialog_main.atomic_write_text", _boom)
    noticed = []
    monkeypatch.setattr(
        "theme_store.dialog_main.showInfo",
        lambda msg, parent=None: noticed.append(msg),
    )
    redrawn = []
    monkeypatch.setattr(actions, "redraw", lambda: redrawn.append(True))

    dlg._save_css("reviewer", "body{}")

    assert redrawn == []
    assert any("save" in str(m).lower() for m in noticed)


def test_on_set_clear_slot_rejects_unknown_slot(addon_mgr, fake_qt, lib_dir):
    # F-06: unsupported slot must raise ValueError (was AttributeError via getattr).
    # cover exists in library but has no actions/UI (per instruction: no new feature).
    import theme_store.dialog as dialog_mod

    dlg, theme = _open(addon_mgr, lib_dir)
    try:
        dlg._on_set_slot("cover")
    except ValueError as exc:
        assert "cover" in str(exc).lower()
    else:
        raise AssertionError("expected ValueError for unsupported slot 'cover'")
    try:
        dlg._on_clear_slot("cover")
    except ValueError as exc:
        assert "cover" in str(exc).lower()
    else:
        raise AssertionError("expected ValueError for unsupported slot 'cover'")
    # supported slots still work (no raise)
    assert "background" in dialog_mod._SLOT_SET_ACTIONS
    assert "gear" in dialog_mod._SLOT_CLEAR_ACTIONS


def test_refresh_detail_with_huge_settings_does_not_raise(
    addon_mgr, fake_qt, lib_dir
):
    # R1-P0-1 dialog side: crafted settings must clamp, not crash detail page.
    from theme_store import library

    dlg, theme = _open(addon_mgr, lib_dir)
    theme.settings["opacity"] = 10**1000
    theme.settings["blur"] = 10**1000
    library.save_theme(theme)
    dlg.refresh_detail()  # must not raise OverflowError
    assert dlg.opacity_slider.value() == 100
    assert dlg.blur_slider.value() == 20


def test_anki_color_var_falls_back_on_key_or_value_error(monkeypatch):
    # P2: future Anki token mismatch must fall back, not crash dialog open.
    import sys
    import types

    import theme_store.dialog_qss as qss_mod

    for exc in (KeyError("BORDER_SUBTLE"), ValueError("bad token")):
        fake_aqt = types.ModuleType("_aqt")
        fake_colors = types.ModuleType("_aqt.colors")
        fake_colors.BORDER_SUBTLE = "BORDER_SUBTLE"
        fake_colors.CANVAS_ELEVATED = "CANVAS_ELEVATED"
        fake_aqt.colors = fake_colors
        fake_theme = types.ModuleType("aqt.theme")

        class BadManager:
            def var(self, token, _e=exc):
                raise _e

        fake_theme.theme_manager = BadManager()
        monkeypatch.setitem(sys.modules, "_aqt", fake_aqt)
        monkeypatch.setitem(sys.modules, "_aqt.colors", fake_colors)
        monkeypatch.setitem(sys.modules, "aqt.theme", fake_theme)
        assert qss_mod._anki_color_var("BORDER_SUBTLE", "fallback") == "fallback"
        assert qss_mod._subtle_border() == "palette(mid)"


def test_render_slot_preview_memory_error_uses_placeholder(
    addon_mgr, fake_qt, lib_dir, monkeypatch
):
    # P2: giant image OOM must show placeholder, not crash dialog.
    # Choice: catch MemoryError at QPixmap load points (file size does not
    # predict decode size; catching at load is precise, no false rejects).
    import theme_store.dialog_widgets as widgets_mod

    label = widgets_mod.QLabel()
    monkeypatch.setattr(
        widgets_mod, "QPixmap", lambda *a, **k: (_ for _ in ()).throw(MemoryError())
    )
    widgets_mod._render_slot_preview(
        label, lib_dir[1].dir / "bg" / "b.png", True, 88, "empty-note", "off-note"
    )
    assert "empty-note" in label.text or "cannot load" in label.text
