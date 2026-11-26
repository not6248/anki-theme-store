# Settings window — Qt only, no business logic.
# State changes go through actions.* (tested), this module only wires widgets.
#
# Two pages: the theme LIBRARY (outer, start here when nothing is active)
# and the theme DETAIL (bg settings + css tab, start here otherwise).

from __future__ import annotations

from functools import partial

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QColor,
    QComboBox,
    QDesktopServices,
    QDialog,
    QHBoxLayout,
    QIcon,
    QKeySequence,
    QLabel,
    QLineEdit,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QShortcut,
    QSize,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QStyle,
    QStyleOptionSlider,
    QTabWidget,
    QTimer,
    QUrl,
    QVBoxLayout,
    QWidget,
    QPainter,
    QPixmap,
    Qt,
)
from aqt.utils import showInfo

from . import actions, library
from .bundle import addon_version
from .const import (
    BACKGROUND_FITS,
    BLUR_MAX_PX,
    BLUR_MIN_PX,
    KOFI_SYMBOL,
    MAX_NAME_LEN,
    REPO_URL,
    SUPPORT_URL,
)
from .library import CSS_TARGETS, Theme

TITLE = "Theme Store Settings"
DEFAULT_LABEL = "Default (no background)"
_AREA_LABELS = {"main": "Main area only", "all": "All areas"}
PREVIEW_W, PREVIEW_H = 420, 260
THUMB_SIZE = 48
GEAR_PREVIEW_SIZE = 64
TOOLBAR_PREVIEW_W, TOOLBAR_PREVIEW_H = 300, 30
# Indicator lane in front of every library thumbnail: an accent pill when
# the theme is active, blank space otherwise — so all rows align on the left.
INDICATOR_W = 16
PILL_W = 4
PILL_H = 24
PILL_RADIUS = 2
STATUS_ICON_W = INDICATOR_W + THUMB_SIZE
PAGE_LIBRARY = 0
PAGE_DETAIL = 1
# Fixed About box width (height follows the content, like TextInputDialog).
ABOUT_WIDTH = 360
# One spacing scale for the whole window: outer padding and gaps.
PAD = 12
GAP = 8
BUTTON_H = 30
WINDOW_W = 640
WINDOW_H = 600
# Max width of the theme name in the detail header; longer names are elided.
NAME_MAX_W = 240
# Wait this long after the last opacity change before saving + redrawing.
OPACITY_DEBOUNCE_MS = 250

_instance: "SettingsDialog | None" = None


class JumpSlider(QSlider):
    """QSlider that jumps the handle to the clicked position.

    Stock Qt pages by one step when the groove is clicked; users expect the
    handle to land under the cursor. Dragging afterwards keeps working.
    """

    def _value_at(self, x: int, y: int) -> int:
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        style = self.style()
        groove = style.subControlRect(
            QStyle.ComplexControl.CC_Slider,
            opt,
            QStyle.SubControl.SC_SliderGroove,
            self,
        )
        handle = style.subControlRect(
            QStyle.ComplexControl.CC_Slider,
            opt,
            QStyle.SubControl.SC_SliderHandle,
            self,
        )
        if self.orientation() == Qt.Orientation.Horizontal:
            low, high, pos = groove.x(), groove.right() - handle.width() + 1, x
        else:
            low, high, pos = groove.y(), groove.bottom() - handle.height() + 1, y
        span = max(1, high - low)
        return QStyle.sliderValueFromPosition(
            self.minimum(),
            self.maximum(),
            pos - low,
            span,
            opt.upsideDown,
        )

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            point = event.position().toPoint()
            self.setValue(self._value_at(point.x(), point.y()))
            self.setSliderDown(True)
            self.setFocus(Qt.FocusReason.MouseFocusReason)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self.isSliderDown():
            point = event.position().toPoint()
            self.setValue(self._value_at(point.x(), point.y()))
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self.isSliderDown():
            self.setSliderDown(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class CssEditorDialog(QDialog):
    """Minimal CSS editor: plain text area + Save/Cancel."""

    def __init__(self, parent, title: str, initial_text: str, on_save) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(560, 420)
        self._on_save = on_save

        root = QVBoxLayout()
        self.setLayout(root)
        self.editor = QPlainTextEdit()
        self.editor.setPlainText(initial_text)
        root.addWidget(self.editor)

        buttons = QHBoxLayout()
        root.addLayout(buttons)
        save = QPushButton("Save")
        cancel = QPushButton("Cancel")
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        save.clicked.connect(self._save)
        cancel.clicked.connect(self.reject)

    def _save(self) -> None:
        self._on_save(self.editor.toPlainText())
        self.accept()


class TextInputDialog(QDialog):
    """One-line prompt with a fixed height and a resizable width.

    Anki's stock getText dialog can be resized vertically; this one cannot,
    and the line edit enforces the theme-name length limit.
    """

    def __init__(
        self,
        parent,
        title: str,
        label: str,
        initial: str = "",
        max_length: int = MAX_NAME_LEN,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        layout = QVBoxLayout()
        layout.setContentsMargins(PAD, PAD, PAD, PAD)
        layout.setSpacing(GAP)
        self.setLayout(layout)

        layout.addWidget(QLabel(label))
        self.edit = QLineEdit()
        self.edit.setMaxLength(max_length)
        self.edit.setText(initial[:max_length])
        self.edit.selectAll()
        self.edit.returnPressed.connect(self.accept)
        layout.addWidget(self.edit)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(GAP)
        layout.addLayout(buttons)
        buttons.addStretch(1)
        self.btn_ok = QPushButton("OK")
        self.btn_cancel = QPushButton("Cancel")
        buttons.addWidget(self.btn_ok)
        buttons.addWidget(self.btn_cancel)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)

        # Lock the height to whatever the content needs; width stays resizable.
        # adjustSize() forces the layout to compute first — sizeHint() alone
        # is unreliable here (it can return the parent's height).
        self.adjustSize()
        self.resize(440, self.height())
        self.setFixedHeight(self.height())
        self.edit.setFocus()

    def value(self) -> str:
        return self.edit.text()


class AboutDialog(QDialog):
    """Small About box: version + support + credits (NOTES #5).

    Reached from the About / Support buttons in either page footer —
    one quiet line of text until opened.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About Theme Store")
        layout = QVBoxLayout()
        layout.setContentsMargins(PAD * 2, PAD * 2, PAD * 2, PAD)
        layout.setSpacing(GAP)
        self.setLayout(layout)

        self.icon_label = QLabel()
        try:
            logo = QPixmap(str(KOFI_SYMBOL))
            if not logo.isNull():
                self.icon_label.setPixmap(
                    logo.scaled(
                        64,
                        64,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        except Exception:
            pass
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.icon_label)

        self.header = QLabel('<b><font size="+2">Theme Store</font></b>')
        self.header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.header)

        self.version_label = QLabel(f"v{addon_version()}")
        self.version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.version_label)

        self.desc = QLabel("Background theme manager for Anki.")
        self.desc.setWordWrap(True)
        self.desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.desc)

        # Same look as the footer Support button (shared factory).
        support_row = QHBoxLayout()
        support_row.setContentsMargins(0, 0, 0, 0)
        support_row.setSpacing(0)
        support_row.addStretch(1)
        self.btn_support_inner = _support_button()
        self.btn_support_inner.clicked.connect(self._open_support)
        support_row.addWidget(self.btn_support_inner)
        support_row.addStretch(1)
        layout.addLayout(support_row)

        self.credits = QLabel("Made by not6248 · MIT")
        self.credits.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.credits)

        self.repo = QLabel(f'<a href="{REPO_URL}">GitHub repository</a>')
        self.repo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.repo.setOpenExternalLinks(True)
        layout.addWidget(self.repo)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(GAP)
        layout.addLayout(buttons)
        buttons.addStretch(1)
        self.btn_close = QPushButton("Close")
        self.btn_close.setMinimumHeight(BUTTON_H)
        buttons.addWidget(self.btn_close)
        self.btn_close.clicked.connect(self.accept)

        # Fixed size like TextInputDialog: content decides the height,
        # width is set — no manual resizing for a simple About box.
        self.adjustSize()
        self.resize(ABOUT_WIDTH, self.height())
        self.setFixedWidth(ABOUT_WIDTH)
        self.setFixedHeight(self.height())

    def _open_support(self) -> None:
        if SUPPORT_URL:
            QDesktopServices.openUrl(QUrl(SUPPORT_URL))
        else:
            showInfo("Donate link coming soon.", parent=self)


SUPPORT_BUTTON_STYLE = "QPushButton { color: palette(link); border: none; }"
SUPPORT_ICON_PX = 16


def _coffee_icon() -> QIcon:
    """Fallback cup glyph (drawn in code) when the bundled symbol is missing."""
    px = SUPPORT_ICON_PX
    canvas = QPixmap(px, px)
    canvas.fill(Qt.GlobalColor.transparent)
    painter = QPainter(canvas)
    try:
        painter.setPen(Qt.PenStyle.NoPen)
        # Saucer.
        painter.setBrush(QColor("#8a5a2b"))
        painter.drawRoundedRect(1, px - 4, px - 2, 3, 1, 1)
        # Cup body.
        painter.setBrush(QColor("#c98f4e"))
        painter.drawRoundedRect(3, 5, px - 8, px - 9, 2, 2)
        # Coffee surface.
        painter.setBrush(QColor("#5a3a1e"))
        painter.drawRoundedRect(4, 6, px - 10, 3, 1, 1)
        # Handle.
        painter.setBrush(QColor("#c98f4e"))
        painter.drawRoundedRect(px - 5, 7, 3, 5, 1, 1)
    finally:
        painter.end()
    return QIcon(canvas)


def _support_icon() -> QIcon:
    """Official Ko-fi cup symbol, drawn fallback when the file is missing."""
    icon = QIcon(str(KOFI_SYMBOL))
    if icon.isNull():
        return _coffee_icon()
    return icon


def _support_button() -> QPushButton:
    """One shared Support look: footer buttons + the About dialog inner one."""
    button = QPushButton("Support")
    button.setFlat(True)
    button.setIcon(_support_icon())
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setStyleSheet(SUPPORT_BUTTON_STYLE)
    return button


def _preview_text(label: QLabel, text: str) -> None:
    """Show a placeholder note (must clear first: setPixmap clears text)."""
    label.clear()
    label.setText(text)


def _preview_image(label: QLabel, pixmap: QPixmap) -> None:
    """Show an image (clear() first so a previous note is dropped)."""
    label.clear()
    label.setPixmap(pixmap)


def _square_thumb(pixmap: QPixmap, size: int) -> QPixmap:
    """Fill a size x size square from pixmap (center-crop, no distortion).

    Falls back to a plain aspect-fit scale when the Qt build lacks
    KeepAspectRatioByExpanding / copy (e.g. very old fakes).
    """
    try:
        filled = pixmap.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        w = filled.width()
        h = filled.height()
        return filled.copy(max(0, (w - size) // 2), max(0, (h - size) // 2), size, size)
    except Exception:
        return pixmap.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )


def _status_thumb(base: QPixmap | None, active: bool, brush) -> QPixmap:
    """Indicator lane + thumbnail: accent pill at the far left when active.

    Every row gets the same {STATUS_ICON_W}x{THUMB_SIZE} icon (lane is
    blank when inactive), so names always start at the same x. `base` is
    None for rows without an image (e.g. Default).
    """
    try:
        canvas = QPixmap(STATUS_ICON_W, THUMB_SIZE)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        try:
            if base is not None:
                painter.drawPixmap(
                    INDICATOR_W, 0, _square_thumb(base, THUMB_SIZE)
                )
            if active:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(brush)
                painter.drawRoundedRect(
                    (INDICATOR_W - PILL_W) // 2,
                    (THUMB_SIZE - PILL_H) // 2,
                    PILL_W,
                    PILL_H,
                    PILL_RADIUS,
                    PILL_RADIUS,
                )
        finally:
            painter.end()
        return canvas
    except Exception:
        # Fall back: thumbnail alone (or nothing) without the lane.
        if base is not None:
            return _square_thumb(base, THUMB_SIZE)
        return QPixmap()


class SettingsDialog(QDialog):
    """Theme Store window: library list outside, theme detail inside."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent or mw)
        self.setWindowTitle(TITLE)
        self.resize(WINDOW_W, WINDOW_H)
        self._themes: list[Theme] = []
        self._detail_id = ""

        root = QVBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setLayout(root)
        self.pages = QStackedWidget()
        root.addWidget(self.pages)

        self.page_library = self._build_library_page()
        self.page_detail = self._build_detail_page()
        self.pages.addWidget(self.page_library)
        self.pages.addWidget(self.page_detail)

        self._pending_opacity: int | None = None
        self._opacity_timer = QTimer(self)
        self._opacity_timer.setSingleShot(True)
        self._opacity_timer.setInterval(OPACITY_DEBOUNCE_MS)
        self._opacity_timer.timeout.connect(self._flush_opacity)

        self._pending_blur: int | None = None
        self._blur_timer = QTimer(self)
        self._blur_timer.setSingleShot(True)
        self._blur_timer.setInterval(OPACITY_DEBOUNCE_MS)
        self._blur_timer.timeout.connect(self._flush_blur)

        self.refresh()
        if library.get_active() is None:
            self.pages.setCurrentIndex(PAGE_LIBRARY)
        else:
            self._open_detail(library.get_active_id())

    # -- library page (outer) ------------------------------------------

    def _build_library_page(self):
        page = QDialog()
        layout = QVBoxLayout()
        layout.setContentsMargins(PAD, PAD, PAD, PAD)
        layout.setSpacing(GAP)
        page.setLayout(layout)

        layout.addWidget(QLabel("Themes"))

        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(PAD)
        layout.addLayout(content, 1)

        # Left: the theme list, plus a hint while only Default exists.
        list_col = QVBoxLayout()
        list_col.setContentsMargins(0, 0, 0, 0)
        list_col.setSpacing(GAP)
        content.addLayout(list_col, 1)
        # Search row: LIKE-filter the list, Clear resets it.
        search_row = QHBoxLayout()
        search_row.setContentsMargins(0, 0, 0, 0)
        search_row.setSpacing(GAP)
        list_col.addLayout(search_row)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search themes...")
        search_row.addWidget(self.search_box, 1)
        self.btn_search_clear = QPushButton("Clear")
        search_row.addWidget(self.btn_search_clear)
        self.search_box.textChanged.connect(self._on_search_changed)
        self.btn_search_clear.clicked.connect(self._on_search_clear)
        self.theme_list = QListWidget()
        self.theme_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        try:
            self.theme_list.setIconSize(QSize(STATUS_ICON_W, THUMB_SIZE))
        except Exception:
            pass
        # Fixed row height: don't let portrait/landscape images stretch rows.
        try:
            self.theme_list.setUniformItemSizes(True)
        except Exception:
            pass
        list_col.addWidget(self.theme_list, 1)
        self.empty_hint = QLabel(
            "No custom themes yet \u2014 click Add Theme... to create one."
        )
        self.empty_hint.setVisible(False)
        list_col.addWidget(self.empty_hint)
        self.theme_list.itemDoubleClicked.connect(self._on_library_activated)
        self.theme_list.currentRowChanged.connect(self._on_library_row_changed)
        # F2 renames the selected theme (same window as the Rename button).
        self._shortcut_rename = QShortcut(QKeySequence("F2"), self.theme_list)
        self._shortcut_rename.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self._shortcut_rename.activated.connect(self._on_rename)

        # Right: actions for the selected theme, then library + sharing.
        side_widget = QWidget()
        side = QVBoxLayout()
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(GAP)
        side_widget.setLayout(side)
        side_widget.setFixedWidth(210)
        content.addWidget(side_widget)

        self.btn_apply_list = QPushButton("Apply Theme")
        self.btn_customize = QPushButton("Customize...")
        self.btn_rename = QPushButton("Rename...")
        self.btn_duplicate = QPushButton("Duplicate...")
        self.btn_delete = QPushButton("Delete")
        for button in (
            self.btn_apply_list,
            self.btn_customize,
            self.btn_rename,
            self.btn_duplicate,
            self.btn_delete,
        ):
            button.setMinimumHeight(BUTTON_H)
            side.addWidget(button)

        self.btn_folder = QPushButton("Open Folder")
        self.btn_folder.setMinimumHeight(BUTTON_H)
        side.addWidget(self.btn_folder)

        side.addStretch(1)
        self.btn_add = QPushButton("Add Theme...")
        self.btn_import = QPushButton("Import...")
        self.btn_export = QPushButton("Export...")
        for button in (self.btn_add, self.btn_import, self.btn_export):
            button.setMinimumHeight(BUTTON_H)
            side.addWidget(button)

        # Footer holds entry points only; the version lives in About.
        self.btn_about, self.btn_support, self.btn_close = self._build_footer(
            layout
        )

        self.btn_add.clicked.connect(self._on_add)
        self.btn_customize.clicked.connect(self._on_customize)
        self.btn_apply_list.clicked.connect(self._on_apply_selected)
        self.btn_duplicate.clicked.connect(self._on_duplicate)
        self.btn_rename.clicked.connect(self._on_rename)
        self.btn_delete.clicked.connect(self._on_delete)
        self.btn_export.clicked.connect(self._on_export)
        self.btn_import.clicked.connect(self._on_import)
        self.btn_folder.clicked.connect(self._on_open_folder)
        return page

    def _build_footer(self, layout) -> tuple[QPushButton, QPushButton, QPushButton]:
        """Shared About / Support / Close footer row (fresh buttons per page)."""
        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(GAP)
        layout.addLayout(bottom)
        about = QPushButton("About")
        bottom.addWidget(about)
        support = _support_button()
        bottom.addWidget(support)
        bottom.addStretch(1)
        close = QPushButton("Close")
        bottom.addWidget(close)
        about.clicked.connect(self._show_about)
        support.clicked.connect(self._show_about)
        close.clicked.connect(self.accept)
        return about, support, close

    def _selected_id(self) -> str:
        row = self.theme_list.currentRow()
        if row <= 0 or row - 1 >= len(self._themes):
            return ""
        return self._themes[row - 1].id

    def _apply_search_filter(self) -> None:
        """LIKE-filter rows by name/id; keep the selection on a visible row."""
        query = self.search_box.text().strip().casefold()
        self.theme_list.blockSignals(True)
        try:
            for row in range(self.theme_list.count()):
                if row == 0:
                    label = DEFAULT_LABEL
                elif row - 1 < len(self._themes):
                    theme = self._themes[row - 1]
                    label = f"{theme.name} {theme.id}"
                else:
                    continue
                hide = bool(query) and query not in label.casefold()
                try:
                    self.theme_list.setRowHidden(row, hide)
                except Exception:
                    continue
            current = self.theme_list.currentRow()
            count = self.theme_list.count()
            if current < 0 or current >= count:
                current_hidden = True
            else:
                try:
                    current_hidden = self.theme_list.isRowHidden(current)
                except Exception:
                    current_hidden = False
            if current_hidden:
                first = next(
                    (
                        row
                        for row in range(count)
                        if not self.theme_list.isRowHidden(row)
                    ),
                    -1,
                )
                self.theme_list.setCurrentRow(first)
        finally:
            self.theme_list.blockSignals(False)
        self._on_library_row_changed()

    def _on_search_changed(self, _text: str = "") -> None:
        self._apply_search_filter()

    def _on_search_clear(self) -> None:
        self.search_box.clear()

    def _on_library_row_changed(self, _row: int = 0) -> None:
        """Single click only selects (enables actions); never navigates."""
        theme_id = self._selected_id()
        has_theme = bool(theme_id)
        self.btn_delete.setEnabled(has_theme)
        self.btn_customize.setEnabled(has_theme)
        self.btn_export.setEnabled(has_theme)
        self.btn_rename.setEnabled(has_theme)
        self.btn_duplicate.setEnabled(has_theme)
        if self.theme_list.currentRow() == 0:
            # Default row: the primary button becomes Restore Default and is
            # only active while a theme is applied (NOTES #6 — one button).
            self.btn_apply_list.setText("Restore Default")
            self.btn_apply_list.setEnabled(bool(library.get_active_id()))
        else:
            self.btn_apply_list.setText("Apply Theme")
            self.btn_apply_list.setEnabled(
                has_theme and theme_id != library.get_active_id()
            )

    def _on_library_activated(self, _item=None) -> None:
        theme_id = self._selected_id()
        if theme_id:
            self._open_detail(theme_id)

    def _on_customize(self) -> None:
        theme_id = self._selected_id()
        if theme_id:
            self._open_detail(theme_id)

    def _on_open_folder(self) -> None:
        self._run_modal(actions.open_theme_folder, self._selected_id())

    # -- detail page (inner) -------------------------------------------

    def _build_detail_page(self):
        page = QDialog()
        layout = QVBoxLayout()
        layout.setContentsMargins(PAD, PAD, PAD, PAD)
        layout.setSpacing(GAP)
        page.setLayout(layout)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(GAP)
        layout.addLayout(top)
        self.btn_back = QPushButton("\u2039 Themes")
        self.detail_name = QLabel("")
        self.detail_name.setMinimumWidth(0)
        self.detail_name.setMaximumWidth(NAME_MAX_W)
        top.addWidget(self.btn_back)
        top.addWidget(self.detail_name)
        top.addStretch(1)
        self.detail_status = QLabel("")
        top.addWidget(self.detail_status)
        self.btn_apply = QPushButton("Apply Theme")
        top.addWidget(self.btn_apply)
        self.btn_back.clicked.connect(self._on_back)
        self.btn_apply.clicked.connect(self._on_apply)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.tabs.addTab(self._build_images_tab(), "Images")
        self.tabs.addTab(self._build_css_tab(), "CSS")

        self.btn_about_detail, self.btn_support_detail, self.btn_detail_close = (
            self._build_footer(layout)
        )

        self.opacity_slider.valueChanged.connect(self._on_slider_changed)
        self.opacity_spin.valueChanged.connect(self._on_spin_changed)
        self.blur_slider.valueChanged.connect(self._on_blur_slider_changed)
        self.blur_spin.valueChanged.connect(self._on_blur_spin_changed)
        self.fit_combo.currentTextChanged.connect(self._on_fit_changed)
        self.areas_combo.currentTextChanged.connect(self._on_areas_changed)
        self.css_list.currentRowChanged.connect(self._on_css_row_changed)
        self.css_enable.toggled.connect(self._on_css_toggled)
        self.btn_css_edit.clicked.connect(self._on_css_edit)
        self.btn_css_delete.clicked.connect(self._on_css_delete)
        self.btn_css_folder.clicked.connect(self._on_css_folder)
        self.btn_css_reset.clicked.connect(self._on_css_reset)
        return page

    def _padded_tab(self):
        """A tab page using the window-wide padding/spacing scale."""
        tab = QDialog()
        tab_layout = QVBoxLayout()
        tab_layout.setContentsMargins(PAD, PAD, PAD, PAD)
        tab_layout.setSpacing(GAP)
        tab.setLayout(tab_layout)
        return tab, tab_layout

    def _button_row(self, parent_layout, *buttons):
        """An equal-width button row. Returns the row layout."""
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(GAP)
        parent_layout.addLayout(row)
        for button in buttons:
            row.addWidget(button, 1)
        return row

    def _build_image_section(
        self, layout, title: str, set_text: str, preview_w: int, preview_h: int
    ):
        """One image-slot section: enable-checkbox header -> preview -> [Set | Clear]."""
        enable = QCheckBox(title)
        layout.addWidget(enable)
        preview = QLabel()
        preview.setMinimumSize(preview_w, preview_h)
        preview.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        layout.addWidget(preview)
        set_button = QPushButton(set_text)
        clear_button = QPushButton("Clear")
        self._button_row(layout, set_button, clear_button)
        return enable, preview, set_button, clear_button

    def _build_toolbar_section(self, layout, area: str, title: str, set_text: str):
        """One per-toolbar image section, fully wired (NOTES #14).

        Returns (enable, preview, set, clear) like _build_image_section.
        New toolbar areas only add one call site — the three signal
        connections cannot be forgotten one by one.
        """
        section = self._build_image_section(
            layout, title, set_text,
            TOOLBAR_PREVIEW_W, TOOLBAR_PREVIEW_H,
        )
        enable, _preview, set_button, clear_button = section
        set_button.clicked.connect(partial(self._on_set_slot, area))
        clear_button.clicked.connect(partial(self._on_clear_slot, area))
        enable.toggled.connect(partial(self._on_slot_toggled, area))
        return section

    def _build_images_tab(self):
        img_tab, img_layout = self._padded_tab()
        # Section pattern is identical for every image slot (NOTES #9:
        # cover plugs in here too).
        self.bg_enable, self.preview, self.btn_set_bg, self.btn_clear_bg = (
            self._build_image_section(
                img_layout, "Background", "Set Background...",
                PREVIEW_W, PREVIEW_H,
            )
        )
        self.btn_set_bg.clicked.connect(partial(self._on_set_slot, "background"))
        self.btn_clear_bg.clicked.connect(
            partial(self._on_clear_slot, "background")
        )
        self.bg_enable.toggled.connect(partial(self._on_slot_toggled, "background"))
        img_layout.addWidget(QLabel("Opacity"))
        opacity_row = QHBoxLayout()
        opacity_row.setContentsMargins(0, 0, 0, 0)
        opacity_row.setSpacing(GAP)
        img_layout.addLayout(opacity_row)
        self.opacity_spin = QSpinBox()
        self.opacity_spin.setRange(0, 100)
        self.opacity_spin.setSuffix(" %")
        opacity_row.addWidget(self.opacity_spin)
        self.opacity_slider = JumpSlider()
        self.opacity_slider.setOrientation(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        opacity_row.addWidget(self.opacity_slider, 1)
        img_layout.addWidget(QLabel("Blur"))
        blur_row = QHBoxLayout()
        blur_row.setContentsMargins(0, 0, 0, 0)
        blur_row.setSpacing(GAP)
        img_layout.addLayout(blur_row)
        self.blur_spin = QSpinBox()
        self.blur_spin.setRange(BLUR_MIN_PX, BLUR_MAX_PX)
        self.blur_spin.setSuffix(" px")
        blur_row.addWidget(self.blur_spin)
        self.blur_slider = JumpSlider()
        self.blur_slider.setOrientation(Qt.Orientation.Horizontal)
        self.blur_slider.setRange(BLUR_MIN_PX, BLUR_MAX_PX)
        blur_row.addWidget(self.blur_slider, 1)
        fit_show_row = QHBoxLayout()
        fit_show_row.setContentsMargins(0, 0, 0, 0)
        fit_show_row.setSpacing(GAP)
        img_layout.addLayout(fit_show_row)
        fit_col = QVBoxLayout()
        fit_col.setContentsMargins(0, 0, 0, 0)
        fit_col.setSpacing(GAP)
        fit_show_row.addLayout(fit_col, 1)
        fit_col.addWidget(QLabel("Fit"))
        self.fit_combo = QComboBox()
        self.fit_combo.addItems(list(BACKGROUND_FITS))
        fit_col.addWidget(self.fit_combo)
        show_col = QVBoxLayout()
        show_col.setContentsMargins(0, 0, 0, 0)
        show_col.setSpacing(GAP)
        fit_show_row.addLayout(show_col, 1)
        show_col.addWidget(QLabel("Show on"))
        self.areas_combo = QComboBox()
        self.areas_combo.addItems(list(_AREA_LABELS.values()))
        show_col.addWidget(self.areas_combo)

        # Per-toolbar images (NOTES #14): each section may carry its own
        # image; unset/inherit means "use the main background".
        self.tb_enable, self.tb_preview, self.btn_set_tb, self.btn_clear_tb = (
            self._build_toolbar_section(
                img_layout, "toolbar",
                "Top toolbar image", "Set Top Toolbar...",
            )
        )
        self.tb_bottom_enable, self.tb_bottom_preview, self.btn_set_tb_bottom, self.btn_clear_tb_bottom = (
            self._build_toolbar_section(
                img_layout, "toolbar_bottom",
                "Bottom toolbar image", "Set Bottom Toolbar...",
            )
        )
        self.gear_enable, self.gear_preview, self.btn_set_gear, self.btn_clear_gear = (
            self._build_image_section(
                img_layout, "Gear icon (deck list)", "Set Gear...",
                GEAR_PREVIEW_SIZE, GEAR_PREVIEW_SIZE,
            )
        )
        self.btn_set_gear.clicked.connect(partial(self._on_set_slot, "gear"))
        self.btn_clear_gear.clicked.connect(partial(self._on_clear_slot, "gear"))
        self.gear_enable.toggled.connect(partial(self._on_slot_toggled, "gear"))
        # Keep the image controls grouped at the top; extra height (a
        # tall window) becomes empty space below, not gaps between widgets.
        img_layout.addStretch(1)
        return img_tab

    def _build_css_tab(self):
        css_tab, css_layout = self._padded_tab()
        self.css_enable = QCheckBox("Enable custom CSS")
        css_layout.addWidget(self.css_enable)
        self.css_list = QListWidget()
        css_layout.addWidget(self.css_list, 1)
        self.btn_css_edit = QPushButton("Edit...")
        self.btn_css_delete = QPushButton("Delete")
        self._button_row(css_layout, self.btn_css_edit, self.btn_css_delete)
        self.btn_css_folder = QPushButton("Open Folder")
        self.btn_css_reset = QPushButton("Reset")
        self._button_row(css_layout, self.btn_css_folder, self.btn_css_reset)
        return css_tab

    def _open_detail(self, theme_id: str) -> None:
        """Open a theme for viewing (does NOT apply it)."""
        if library.get_theme(theme_id) is None:
            return
        if theme_id != self._detail_id:
            self._flush_opacity()
            self._flush_blur()
        self._detail_id = theme_id
        self.refresh_detail()
        self.pages.setCurrentIndex(PAGE_DETAIL)

    def _on_apply(self) -> None:
        self._flush_opacity()
        self._flush_blur()
        self._run_modal(actions.apply_theme, self._detail_id)
        self.refresh_detail()

    def _on_back(self) -> None:
        self._flush_opacity()
        self._flush_blur()
        detail_id = self._detail_id
        self.pages.setCurrentIndex(PAGE_LIBRARY)
        self.refresh_library()
        # Stay on the theme we just came from, not the active one.
        if detail_id and library.get_theme(detail_id) is not None:
            self._select_theme(detail_id)

    def _show_about(self) -> None:
        AboutDialog(self).exec()

    def accept(self) -> None:
        self._flush_opacity()
        self._flush_blur()
        super().accept()

    def closeEvent(self, event) -> None:
        self._flush_opacity()
        self._flush_blur()
        super().closeEvent(event)

    def _run_modal(self, func, *args, **kwargs):
        """Run an action with this window as the dialog parent.

        Child dialogs (rename/delete/file pickers) then belong to this
        window, so clicking underneath cannot raise it over them and focus
        returns here when they close.
        """
        previous = actions._active_parent
        actions._active_parent = self
        try:
            return func(*args, **kwargs)
        finally:
            actions._active_parent = previous

    # -- refresh ---------------------------------------------------------

    def refresh(self) -> None:
        self.refresh_library()
        if self.pages.currentIndex() == PAGE_DETAIL:
            if library.get_theme(self._detail_id) is None:
                self.pages.setCurrentIndex(PAGE_LIBRARY)
                self.refresh_library()
            else:
                self.refresh_detail()

    def refresh_library(self) -> None:
        self._themes = library.list_themes()
        active = library.get_active_id()

        self.empty_hint.setVisible(not self._themes)
        self.theme_list.blockSignals(True)
        self.theme_list.clear()
        self.theme_list.addItem(DEFAULT_LABEL)
        for theme in self._themes:
            self.theme_list.addItem(theme.name)
        self._update_library_icons(active)
        try:
            selected = [t.id for t in self._themes].index(active) + 1
        except ValueError:
            selected = 0
        self.theme_list.setCurrentRow(selected)
        self.theme_list.blockSignals(False)
        self._apply_search_filter()

    def _update_library_icons(self, active: str = "") -> None:
        """NOTES #9 shortcut: uniform status icons (dot lane + thumbnail).

        Every row — including Default and imageless themes — gets the same
        {STATUS_ICON_W}x{THUMB_SIZE} icon, so all names align on the left.
        """
        if not active:
            try:
                active = library.get_active_id()
            except Exception:
                active = ""
        try:
            brush = self.theme_list.palette().highlight()
        except Exception:
            brush = None
        rows: list[tuple[int, QPixmap | None, bool]] = [(0, None, not active)]
        for row, theme in enumerate(self._themes, start=1):
            base: QPixmap | None = None
            img = theme.display_image_path
            if img is not None:
                try:
                    pixmap = QPixmap(str(img))
                except Exception:
                    pixmap = None
                if pixmap is not None and not pixmap.isNull():
                    base = pixmap
            rows.append((row, base, theme.id == active))
        for row, base, is_active in rows:
            try:
                item = self.theme_list.item(row)
                if item is not None:
                    item.setIcon(QIcon(_status_thumb(base, is_active, brush)))
            except Exception:
                continue

    def refresh_detail(self) -> None:
        theme = library.get_theme(self._detail_id)
        if theme is None:
            self.pages.setCurrentIndex(PAGE_LIBRARY)
            self.refresh_library()
            return
        self._apply_detail_name(theme.name)
        is_active = theme.id == library.get_active_id()
        self.detail_status.setText("● Active" if is_active else "○ Preview")
        self.btn_apply.setEnabled(not is_active)
        self._sync_opacity_widgets(int(theme.opacity * 100))
        self._sync_blur_widgets(theme.blur)
        self.fit_combo.blockSignals(True)
        self.fit_combo.setCurrentText(theme.background_fit)
        self.fit_combo.blockSignals(False)
        self.areas_combo.blockSignals(True)
        self.areas_combo.setCurrentText(_AREA_LABELS[theme.background_areas])
        self.areas_combo.blockSignals(False)
        has_bg = theme.background_path is not None
        bg_on = has_bg and theme.background_enabled
        self.bg_enable.blockSignals(True)
        self.bg_enable.setChecked(bg_on)
        self.bg_enable.setEnabled(has_bg)
        self.bg_enable.blockSignals(False)
        self.btn_clear_bg.setEnabled(has_bg)
        self.opacity_spin.setEnabled(bg_on)
        self.opacity_slider.setEnabled(bg_on)
        self.blur_spin.setEnabled(bg_on)
        self.blur_slider.setEnabled(bg_on)
        self.fit_combo.setEnabled(bg_on)
        self.areas_combo.setEnabled(bg_on)
        # Toolbar sections are always settable (NOTES #14): "Show on" only
        # controls whether the MAIN background spills into the toolbars.
        # An area's own image works even with "Show on = main".
        for area, enable, preview, set_btn, clear_btn in (
            (
                "toolbar",
                self.tb_enable,
                self.tb_preview,
                self.btn_set_tb,
                self.btn_clear_tb,
            ),
            (
                "toolbar_bottom",
                self.tb_bottom_enable,
                self.tb_bottom_preview,
                self.btn_set_tb_bottom,
                self.btn_clear_tb_bottom,
            ),
        ):
            has_own = bool(theme.area_rel(area))
            enable.blockSignals(True)
            enable.setChecked(theme.area_enabled(area))
            enable.setEnabled(has_own)
            enable.blockSignals(False)
            set_btn.setEnabled(True)
            clear_btn.setEnabled(has_own)
        self._update_toolbar_previews(theme)
        has_gear = theme.gear_path is not None
        gear_on = has_gear and theme.gear_enabled
        self.gear_enable.blockSignals(True)
        self.gear_enable.setChecked(gear_on)
        self.gear_enable.setEnabled(has_gear)
        self.gear_enable.blockSignals(False)
        self.btn_clear_gear.setEnabled(has_gear)
        self._update_preview()
        self._update_gear_preview()
        self.refresh_css_list()

    def _apply_detail_name(self, name: str) -> None:
        """Show a short, elided name so the header never grows with it."""
        self.detail_name.setToolTip(name)
        self.detail_name.setText(
            self.detail_name.fontMetrics().elidedText(
                name, Qt.TextElideMode.ElideRight, NAME_MAX_W
            )
        )

    def refresh_css_list(self) -> None:
        theme = library.get_theme(self._detail_id)
        customized = set(theme.assets.get("css", [])) if theme else set()
        self.css_enable.blockSignals(True)
        self.css_enable.setChecked(
            bool(theme) and library.css_enabled(theme)
        )
        self.css_enable.blockSignals(False)

        self.css_list.blockSignals(True)
        self.css_list.clear()
        for target in CSS_TARGETS:
            mark = " \u2713" if f"{target}.css" in customized else ""
            self.css_list.addItem(f"{target}{mark}")
        self.css_list.blockSignals(False)
        self._update_css_reset_button()

    def _on_css_row_changed(self, _row: int = 0) -> None:
        self._update_css_reset_button()

    # -- background tab callbacks -----------------------------------------

    def _on_slider_changed(self, value: int) -> None:
        self._sync_opacity_widgets(value)
        self._schedule_opacity(value)

    def _on_spin_changed(self, value: int) -> None:
        self._sync_opacity_widgets(value)
        self._schedule_opacity(value)

    def _schedule_opacity(self, value: int) -> None:
        """Remember the value; save + redraw once the user pauses."""
        self._pending_opacity = value
        self._opacity_timer.start()

    def _flush_opacity(self) -> None:
        """Apply the last pending opacity value now (no-op when idle)."""
        self._opacity_timer.stop()
        value = self._pending_opacity
        self._pending_opacity = None
        if value is None or not self._detail_id:
            return
        actions.set_opacity(self._detail_id, value / 100)

    def _on_blur_slider_changed(self, value: int) -> None:
        self._sync_blur_widgets(value)
        self._schedule_blur(value)

    def _on_blur_spin_changed(self, value: int) -> None:
        self._sync_blur_widgets(value)
        self._schedule_blur(value)

    def _schedule_blur(self, value: int) -> None:
        """Remember the value; save + redraw once the user pauses."""
        self._pending_blur = value
        self._blur_timer.start()

    def _flush_blur(self) -> None:
        """Apply the last pending blur value now (no-op when idle)."""
        self._blur_timer.stop()
        value = self._pending_blur
        self._pending_blur = None
        if value is None or not self._detail_id:
            return
        actions.set_blur(self._detail_id, value)

    def _on_fit_changed(self, fit: str) -> None:
        if not self._detail_id:
            return
        actions.set_background_fit(self._detail_id, fit)

    def _on_areas_changed(self, label: str) -> None:
        if not self._detail_id:
            return
        for value, text in _AREA_LABELS.items():
            if text == label:
                actions.set_background_areas(self._detail_id, value)
                # Toolbar sections enable/disable with this switch.
                self.refresh_detail()
                return

    def _on_set_slot(self, slot: str, _checked: bool = False) -> None:
        set_action = getattr(actions, f"set_theme_{slot}")
        if self._run_modal(set_action, self._detail_id) is not None:
            if slot == "background":
                # List thumbnails show the background: redraw the list too.
                self.refresh_library()
            self.refresh_detail()

    def _on_clear_slot(self, slot: str, _checked: bool = False) -> None:
        clear_action = getattr(actions, f"clear_theme_{slot}")
        if self._run_modal(clear_action, self._detail_id) is not None:
            if slot == "background":
                self.refresh_library()
            self.refresh_detail()

    def _on_slot_toggled(self, slot: str, checked: bool) -> None:
        actions.set_image_enabled(self._detail_id, slot, checked)
        self.refresh_detail()

    def _sync_opacity_widgets(self, value: int) -> None:
        self.opacity_slider.blockSignals(True)
        self.opacity_slider.setValue(value)
        self.opacity_slider.blockSignals(False)
        self.opacity_spin.blockSignals(True)
        self.opacity_spin.setValue(value)
        self.opacity_spin.blockSignals(False)

    def _sync_blur_widgets(self, value: int) -> None:
        self.blur_slider.blockSignals(True)
        self.blur_slider.setValue(value)
        self.blur_slider.blockSignals(False)
        self.blur_spin.blockSignals(True)
        self.blur_spin.setValue(value)
        self.blur_spin.blockSignals(False)

    def _update_preview(self) -> None:
        theme = library.get_theme(self._detail_id)
        if theme is None:
            _preview_text(self.preview, DEFAULT_LABEL)
            return
        # NOTES #9: cover wins when present, background is the fallback.
        img = theme.display_image_path
        if img is None:
            _preview_text(self.preview, "(no background image yet)")
            return
        if not theme.background_enabled:
            _preview_text(self.preview, "(background disabled)")
            return
        pixmap = QPixmap(str(img))
        if pixmap.isNull():
            _preview_text(self.preview, "(cannot load image)")
            return
        _preview_image(
            self.preview,
            pixmap.scaled(
                PREVIEW_W,
                PREVIEW_H,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ),
        )

    def _update_toolbar_previews(self, theme) -> None:
        """Toolbar previews: own image, else a note that main is inherited."""
        for area, preview in (
            ("toolbar", self.tb_preview),
            ("toolbar_bottom", self.tb_bottom_preview),
        ):
            rel = theme.area_rel(area)
            if not rel:
                if theme.background_areas == "all":
                    _preview_text(preview, "(uses the main background)")
                else:
                    _preview_text(preview, "(plain \u2014 set an image)")
                continue
            if not theme.area_enabled(area):
                _preview_text(preview, "(hidden)")
                continue
            path = theme.dir / rel
            pixmap = QPixmap(str(path))
            if pixmap.isNull():
                _preview_text(preview, "(cannot load image)")
                continue
            _preview_image(
                preview,
                pixmap.scaled(
                    TOOLBAR_PREVIEW_W,
                    TOOLBAR_PREVIEW_H,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                ),
            )

    def _update_gear_preview(self) -> None:
        theme = library.get_theme(self._detail_id)
        gear = theme.gear_path if theme else None
        if gear is None:
            _preview_text(self.gear_preview, "(default gear)")
            return
        if theme is not None and not theme.gear_enabled:
            _preview_text(self.gear_preview, "(gear disabled)")
            return
        pixmap = QPixmap(str(gear))
        if pixmap.isNull():
            _preview_text(self.gear_preview, "(cannot load image)")
            return
        _preview_image(
            self.gear_preview,
            pixmap.scaled(
                GEAR_PREVIEW_SIZE,
                GEAR_PREVIEW_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ),
        )

    # -- css tab callbacks --------------------------------------------------

    def _css_target_at_row(self, row: int) -> str:
        if 0 <= row < len(CSS_TARGETS):
            return CSS_TARGETS[row]
        return ""

    def _on_css_toggled(self, checked: bool) -> None:
        actions.set_css_enabled(self._detail_id, checked)

    def _on_css_edit(self) -> None:
        target = self._css_target_at_row(self.css_list.currentRow())
        if not target:
            return
        theme = library.get_theme(self._detail_id)
        if theme is None:
            return
        existing = library.css_path(theme, f"{target}.css")
        if existing is not None:
            try:
                initial = existing.read_text(encoding="utf-8")
            except OSError:
                initial = ""
        else:
            # Preview the starter without creating anything — the file is
            # only written when the user presses Save (Cancel = no-op).
            initial = library.CSS_STARTER.format(target=target)
        editor = CssEditorDialog(
            self, f"{target}.css", initial, lambda text: self._save_css(target, text)
        )
        editor.exec()

    def _save_css(self, target, text: str) -> None:
        path = library.add_css_file(self._detail_id, target)
        if path is None:
            return
        try:
            path.write_text(text, encoding="utf-8")
        except OSError:
            return
        actions.redraw()
        self.refresh_css_list()

    def _on_css_delete(self) -> None:
        target = self._css_target_at_row(self.css_list.currentRow())
        if not target:
            return
        if self._run_modal(
            actions.delete_css_file, self._detail_id, f"{target}.css"
        ):
            self.refresh_css_list()

    def _on_css_folder(self) -> None:
        actions.open_css_folder(self._detail_id)

    def _on_css_reset(self) -> None:
        target = self._css_target_at_row(self.css_list.currentRow())
        if not target:
            return
        if self._run_modal(
            actions.reset_css_file, self._detail_id, f"{target}.css"
        ):
            self.refresh_css_list()

    def _update_css_reset_button(self) -> None:
        row = self.css_list.currentRow()
        has_file = False
        if 0 <= row < len(CSS_TARGETS):
            theme = library.get_theme(self._detail_id)
            has_file = (
                theme is not None
                and f"{CSS_TARGETS[row]}.css" in theme.assets.get("css", [])
            )
        self.btn_css_reset.setEnabled(has_file)
        self.btn_css_delete.setEnabled(has_file)

    # -- library page callbacks ----------------------------------------------

    def _on_add(self) -> None:
        editor = TextInputDialog(
            self, "New Theme", "Theme name:", "My Theme"
        )
        if not editor.exec():
            return
        theme = self._run_modal(actions.add_theme_to, editor.value())
        if theme is not None:
            self.refresh_library()
            self._open_detail(theme.id)

    def _on_apply_selected(self) -> None:
        # NOTES #6: row 0 is Default — Apply here = Restore Default.
        if self.theme_list.currentRow() == 0:
            self._run_modal(actions.restore_default)
            self.refresh_library()
            return
        theme_id = self._selected_id()
        if theme_id:
            self._run_modal(actions.apply_theme, theme_id)
            self.refresh_library()

    def _on_rename(self) -> None:
        theme_id = self._selected_id()
        if not theme_id:
            return
        theme = library.get_theme(theme_id)
        if theme is None:
            return
        editor = TextInputDialog(
            self, "Rename Theme", "Theme name:", theme.name
        )
        if not editor.exec():
            return
        if self._run_modal(
            actions.rename_theme_to, theme_id, editor.value()
        ) is not None:
            self.refresh_library()

    def _on_duplicate(self) -> None:
        theme_id = self._selected_id()
        if not theme_id:
            return
        theme = library.get_theme(theme_id)
        if theme is None:
            return
        editor = TextInputDialog(
            self, "Duplicate Theme", "New theme name:", f"{theme.name} copy"
        )
        if not editor.exec():
            return
        clone = self._run_modal(actions.clone_theme, theme_id, editor.value())
        if clone is not None:
            self.refresh_library()
            self._select_theme(clone.id)

    def _select_theme(self, theme_id: str) -> None:
        """Select a theme's row (without firing navigation)."""
        try:
            row = [t.id for t in self._themes].index(theme_id) + 1
        except ValueError:
            return
        self.theme_list.setCurrentRow(row)

    def _on_delete(self) -> None:
        theme_id = self._selected_id()
        if not theme_id:
            return
        if self._run_modal(actions.delete_theme, theme_id):
            self.refresh_library()

    def _on_export(self) -> None:
        if self._run_modal(
            actions.export_theme_file, self._selected_id()
        ) is not None:
            self.refresh_library()

    def _on_import(self) -> None:
        if self._run_modal(actions.import_theme_file) is not None:
            self.refresh_library()


def _on_destroyed() -> None:
    global _instance
    _instance = None


def show_settings() -> SettingsDialog:
    """Open the settings window (single instance, refreshed on reopen)."""
    global _instance
    if _instance is None:
        _instance = SettingsDialog()
        _instance.destroyed.connect(_on_destroyed)
    else:
        _instance.refresh()
    _instance.show()
    _instance.raise_()
    _instance.activateWindow()
    return _instance
