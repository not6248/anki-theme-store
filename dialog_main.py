# Main settings window (verbatim move from dialog.py, 4b-4).
# No behavior change. dialog.py re-exports for backward compat.

from __future__ import annotations

from functools import partial

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QIcon,
    QKeySequence,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QShortcut,
    QSize,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTimer,
    QVBoxLayout,
    QWidget,
    QPixmap,
    Qt,
)
from aqt.utils import showInfo

from . import actions, library
from .const import (
    BACKGROUND_FITS,
    BLUR_MAX_PX,
    BLUR_MIN_PX,
)
from .dialog_consts import (
    BUTTON_H,
    CARD_H,
    CARD_W,
    DETAIL_BG,
    DETAIL_BOTTOM_TOOLBAR,
    DETAIL_CSS,
    DETAIL_GEAR,
    DETAIL_TOP_TOOLBAR,
    GAP,
    GEAR_PREVIEW_SIZE,
    LIBRARY_PREVIEW_SIZE,
    NAME_MAX_W,
    NAV_W,
    OPACITY_DEBOUNCE_MS,
    PAD,
    PAGE_DETAIL,
    PAGE_LIBRARY,
    PREVIEW_H,
    PREVIEW_W,
    SIDE_W,
    STATUS_ICON_W,
    THUMB_SIZE,
    TITLE,
    TOOLBAR_PREVIEW_H,
    TOOLBAR_PREVIEW_W,
    WINDOW_H,
    WINDOW_W,
    _AREA_LABELS,
    DEFAULT_LABEL,
)
from .dialog_qss import (
    NAV_ACTIVE_STYLE,
    NAV_IDLE_STYLE,
    PRIMARY_BUTTON_STYLE,
    SECONDARY_BUTTON_STYLE,
    _apply_card_shadow,
    _card_style,
    _dialog_style,
    _divider_style,
    _dot_on_color,
    _library_preview_style,
    _library_separator_style,
    _nav_separator_style,
    _preview_box_style,
    _set_fixed_size,
    _set_object_name,
    _set_style,
)
from .dialog_widgets import (
    AboutDialog,
    CssEditorDialog,
    JumpSlider,
    TextInputDialog,
    _preview_text,
    _render_slot_preview,
    _set_elided_text,
    _status_thumb,
    _support_button,
)
from .library import CSS_TARGETS, Theme
from .utils import atomic_write_text

# Explicit slot -> action mapping (F-06). No getattr(f"set_theme_{slot}"):
# unsupported slots (e.g. "cover", library-only, no UI per instruction)
# raise ValueError instead of AttributeError. Lambdas defer attribute lookup
# so tests can monkeypatch actions.* as before.
_SLOT_SET_ACTIONS = {
    "background": lambda tid: actions.set_theme_background(tid),
    "toolbar": lambda tid: actions.set_theme_toolbar(tid),
    "toolbar_bottom": lambda tid: actions.set_theme_toolbar_bottom(tid),
    "gear": lambda tid: actions.set_theme_gear(tid),
}
_SLOT_CLEAR_ACTIONS = {
    "background": lambda tid: actions.clear_theme_background(tid),
    "toolbar": lambda tid: actions.clear_theme_toolbar(tid),
    "toolbar_bottom": lambda tid: actions.clear_theme_toolbar_bottom(tid),
    "gear": lambda tid: actions.clear_theme_gear(tid),
}

_instance: "SettingsDialog | None" = None

__all__ = [
    "AboutDialog",
    "CssEditorDialog",
    "JumpSlider",
    "SettingsDialog",
    "TextInputDialog",
    "show_settings",
    "_preview_text",
    "_render_slot_preview",
    "_set_elided_text",
    "_status_thumb",
    "_support_button",
    "_SLOT_SET_ACTIONS",
    "_SLOT_CLEAR_ACTIONS",
]


class SettingsDialog(QDialog):
    """Theme Store window: library list outside, theme detail inside."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent or mw)
        self.setWindowTitle(TITLE)
        self.resize(WINDOW_W, WINDOW_H)
        _set_style(self, _dialog_style())
        self._themes: list[Theme] = []
        self._detail_id = ""
        self._icon_cache: dict = {}
        # Anki-theme-dependent chrome re-applied in refresh() so a day/night
        # switch is picked up when the window is reopened.
        self._section_cards: list = []
        self._nav_widget: QWidget | None = None
        self._library_side_widget: QWidget | None = None
        self._bg_divider: QWidget | None = None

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
        self._opacity_timer = self._make_debounce_timer(self._flush_opacity)

        self._pending_blur: int | None = None
        self._blur_timer = self._make_debounce_timer(self._flush_blur)

        self.refresh()
        if library.get_active() is None:
            self.pages.setCurrentIndex(PAGE_LIBRARY)
        else:
            self._open_detail(library.get_active_id())

    def _make_debounce_timer(self, callback) -> QTimer:
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.setInterval(OPACITY_DEBOUNCE_MS)
        timer.timeout.connect(callback)
        return timer

    # -- library page (outer) ------------------------------------------

    def _build_library_topbar(self, layout) -> None:
        """Top bar: search + Clear on the left, Add/Import/Export on the right."""
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(GAP)
        layout.addLayout(top_row)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search themes...")
        top_row.addWidget(self.search_box, 1)
        self.btn_search_clear = QPushButton("Clear")
        self.btn_add = QPushButton("+ Add")
        self.btn_import = QPushButton("Import...")
        self.btn_export = QPushButton("Export...")
        for button in (
            self.btn_search_clear,
            self.btn_add,
            self.btn_import,
            self.btn_export,
        ):
            button.setMinimumHeight(BUTTON_H)
            _set_style(button, SECONDARY_BUTTON_STYLE)
            top_row.addWidget(button)
        _set_style(self.btn_add, PRIMARY_BUTTON_STYLE)
        self.search_box.textChanged.connect(self._on_search_changed)
        self.btn_search_clear.clicked.connect(self._on_search_clear)

    def _build_library_list(self, content) -> None:
        """Left: theme card grid plus empty hint (fixed row size)."""
        list_col = QVBoxLayout()
        list_col.setContentsMargins(0, 0, 0, 0)
        list_col.setSpacing(GAP)
        content.addLayout(list_col, 1)
        self.theme_list = QListWidget()
        _set_object_name(self.theme_list, "themeGrid")
        self.theme_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        try:
            self.theme_list.setIconSize(QSize(STATUS_ICON_W, THUMB_SIZE))
        except (AttributeError, RuntimeError, TypeError):
            pass
        # Fixed row/card size: don't let portrait/landscape images stretch items.
        try:
            self.theme_list.setUniformItemSizes(True)
        except (AttributeError, RuntimeError, TypeError):
            pass
        try:
            self.theme_list.setViewMode(QListWidget.ViewMode.IconMode)
            self.theme_list.setResizeMode(QListWidget.ResizeMode.Adjust)
            self.theme_list.setMovement(QListWidget.Movement.Static)
            self.theme_list.setWrapping(True)
            self.theme_list.setWordWrap(False)
            self.theme_list.setSpacing(GAP)
            self.theme_list.setGridSize(QSize(CARD_W + GAP, CARD_H + GAP))
        except (AttributeError, RuntimeError, TypeError):
            pass
        list_col.addWidget(self.theme_list, 1)
        self.empty_hint = QLabel(
            "No custom themes yet \u2014 click + Add to create one."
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
        # Delete removes the selected theme (same window as the Delete button).
        self._shortcut_delete = QShortcut(
            QKeySequence("Delete"), self.theme_list
        )
        self._shortcut_delete.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )
        self._shortcut_delete.activated.connect(self._on_delete)

    def _build_library_preview(self, side) -> None:
        """Right sidebar top: large preview + selected theme name."""
        self.library_preview = QLabel()
        self.library_preview.setMinimumSize(
            LIBRARY_PREVIEW_SIZE, LIBRARY_PREVIEW_SIZE
        )
        _set_fixed_size(
            self.library_preview, LIBRARY_PREVIEW_SIZE, LIBRARY_PREVIEW_SIZE
        )
        self.library_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.library_preview.setWordWrap(True)
        _set_style(self.library_preview, _library_preview_style())
        side.addWidget(self.library_preview)

        self.library_selected_name = QLabel("")
        _set_style(
            self.library_selected_name,
            "QLabel { font-weight: 700; font-size: 13px; "
            "border: none; padding: 2px 0; }",
        )
        side.addWidget(self.library_selected_name)

    def _build_library_actions(self, side) -> None:
        """Right sidebar buttons: Apply/Customize/Rename/Duplicate/Folder/Delete."""
        self.btn_apply_list = QPushButton("Apply Theme")
        self.btn_customize = QPushButton("Customize...")
        self.btn_rename = QPushButton("Rename...")
        self.btn_duplicate = QPushButton("Duplicate...")
        self.btn_folder = QPushButton("Open Folder")
        self.btn_delete = QPushButton("Delete")
        for button in (
            self.btn_apply_list,
            self.btn_customize,
            self.btn_rename,
            self.btn_duplicate,
            self.btn_folder,
            self.btn_delete,
        ):
            button.setMinimumHeight(BUTTON_H)
            _set_style(button, SECONDARY_BUTTON_STYLE)
        _set_style(self.btn_apply_list, PRIMARY_BUTTON_STYLE)

        side.addWidget(self.btn_apply_list)
        side.addWidget(self.btn_customize)
        self._button_row(side, self.btn_rename, self.btn_duplicate)
        side.addWidget(self.btn_folder)
        side.addWidget(self.btn_delete)

    def _build_library_side(self, content) -> QVBoxLayout:
        """Right: preview + actions for the selected theme."""
        side_widget = QWidget()
        _set_object_name(side_widget, "librarySide")
        _set_style(side_widget, _library_separator_style())
        self._library_side_widget = side_widget
        side = QVBoxLayout()
        # Left margin compensates the 2.5px border (Qt margins are ints,
        # so +3): keeps 12px whitespace on both sides of the buttons.
        side.setContentsMargins(PAD + 3, 0, 0, 0)
        side.setSpacing(GAP)
        side_widget.setLayout(side)
        side_widget.setFixedWidth(SIDE_W + 3)
        content.addWidget(side_widget)
        self._build_library_preview(side)
        self._build_library_actions(side)
        side.addStretch(1)
        return side

    def _wire_library_signals(self, layout) -> None:
        """Footer + button wiring for the library page."""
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

    def _build_library_page(self):
        # Plain widget: a nested QDialog would reject ESC itself and hide
        # only this page, leaving a blank window refresh() never repairs.
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(PAD, PAD, PAD, PAD)
        layout.setSpacing(PAD)
        page.setLayout(layout)

        self._build_library_topbar(layout)

        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(PAD)
        layout.addLayout(content, 1)

        self._build_library_list(content)
        self._build_library_side(content)
        self._wire_library_signals(layout)
        return page

    def _build_footer(self, layout) -> tuple[QPushButton, QPushButton, QPushButton]:
        """Shared About / Support / Close footer row (fresh buttons per page)."""
        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(GAP)
        layout.addLayout(bottom)
        about = QPushButton("About")
        about.setMinimumHeight(BUTTON_H)
        _set_style(about, SECONDARY_BUTTON_STYLE)
        bottom.addWidget(about)
        support = _support_button()
        bottom.addWidget(support)
        bottom.addStretch(1)
        close = QPushButton("Close")
        close.setMinimumHeight(BUTTON_H)
        _set_style(close, SECONDARY_BUTTON_STYLE)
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
                except (AttributeError, RuntimeError, TypeError):
                    continue
            current = self.theme_list.currentRow()
            count = self.theme_list.count()
            if current < 0 or current >= count:
                current_hidden = True
            else:
                try:
                    current_hidden = self.theme_list.isRowHidden(current)
                except (AttributeError, RuntimeError, TypeError):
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
            # only active while a theme is applied (NOTES — one button).
            self.btn_apply_list.setText("Restore Default")
            self.btn_apply_list.setEnabled(bool(library.get_active_id()))
        else:
            self.btn_apply_list.setText("Apply Theme")
            self.btn_apply_list.setEnabled(
                has_theme and theme_id != library.get_active_id()
            )
        self._update_library_selection_preview(theme_id)

    def _update_library_selection_preview(self, theme_id: str) -> None:
        row = self.theme_list.currentRow()
        if row < 0:
            self.library_selected_name.setText("")
            _preview_text(self.library_preview, "No background")
            return
        if row == 0 or not theme_id:
            _set_elided_text(
                self.library_selected_name, DEFAULT_LABEL, LIBRARY_PREVIEW_SIZE
            )
            _preview_text(self.library_preview, "No background")
            return
        theme = library.get_theme(theme_id)
        if theme is None:
            self.library_selected_name.setText("")
            _preview_text(self.library_preview, "No background")
            return
        _set_elided_text(
            self.library_selected_name, theme.name, LIBRARY_PREVIEW_SIZE
        )
        _render_slot_preview(
            self.library_preview,
            theme.display_image_path,
            True,
            LIBRARY_PREVIEW_SIZE,
            "No background",
            "No background",
        )

    def _on_library_activated(self, _item=None) -> None:
        # Double-click opens with the left button only; other buttons merely
        # select (QApplication is absent in unit tests: then allow as before).
        try:
            from aqt.qt import QApplication

            if not (QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
                return
        except (ImportError, AttributeError, RuntimeError, TypeError):
            pass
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

    def _build_detail_header(self, layout) -> None:
        """Top row: back + name + status + Apply."""
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(GAP)
        layout.addLayout(top)
        self.btn_back = QPushButton("\u2039 Themes")
        self.btn_back.setMinimumHeight(BUTTON_H)
        _set_style(self.btn_back, SECONDARY_BUTTON_STYLE)
        self.detail_name = QLabel("")
        self.detail_name.setMinimumWidth(0)
        self.detail_name.setMaximumWidth(NAME_MAX_W)
        _set_style(
            self.detail_name,
            "QLabel { font-weight: 700; font-size: 14px; }",
        )
        top.addWidget(self.btn_back)
        top.addWidget(self.detail_name)
        top.addStretch(1)
        self.detail_status = QLabel("")
        top.addWidget(self.detail_status)
        self.btn_apply = QPushButton("Apply Theme")
        self.btn_apply.setMinimumHeight(BUTTON_H)
        _set_style(self.btn_apply, PRIMARY_BUTTON_STYLE)
        top.addWidget(self.btn_apply)
        self.btn_back.clicked.connect(self._on_back)
        self.btn_apply.clicked.connect(self._on_apply)

    def _make_nav_button(self, index: int, label: str):
        """One fixed-height nav button with right-aligned status dot."""
        # Fixed button height + identical active/idle metrics so switching
        # sections never changes the button size. The status dot is a child
        # of the button (right-aligned) so it renders inside it.
        NAV_ROW_H = 34
        btn = QPushButton(label)
        try:
            btn.setFixedHeight(NAV_ROW_H)
        except (AttributeError, RuntimeError, TypeError):
            try:
                btn.setMinimumHeight(NAV_ROW_H)
                btn.setMaximumHeight(NAV_ROW_H)
            except (AttributeError, RuntimeError, TypeError):
                pass
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        # Nav buttons only switch sections: they must never become the
        # dialog's default button, otherwise the clicked button gains
        # the default frame (looks bigger/shifted) and the frame jumps
        # to whichever button was clicked last.
        try:
            btn.setAutoDefault(False)
            btn.setDefault(False)
        except (AttributeError, RuntimeError, TypeError):
            pass
        dot = QLabel("\u25cf")
        _set_style(
            dot,
            "QLabel { color: #888888; font-size: 10px; border: none; "
            "background: transparent; }",
        )
        try:
            inner = QHBoxLayout()
            inner.setContentsMargins(0, 0, 8, 0)
            inner.setSpacing(0)
            inner.addStretch(1)
            inner.addWidget(dot)
            btn.setLayout(inner)
        except (AttributeError, RuntimeError, TypeError):
            pass
        btn.clicked.connect(partial(self._select_detail_section, index))
        return btn, dot

    def _build_detail_nav(self, body) -> QVBoxLayout:
        """Left: vertical section navigation with status dots."""
        nav_widget = QWidget()
        nav_widget.setFixedWidth(NAV_W)
        _set_style(nav_widget, _nav_separator_style())
        self._nav_widget = nav_widget
        nav_layout = QVBoxLayout()
        nav_layout.setContentsMargins(0, 0, PAD, 0)
        nav_layout.setSpacing(4)
        nav_widget.setLayout(nav_layout)
        body.addWidget(nav_widget)

        self.detail_nav_buttons: list[QPushButton] = []
        self.detail_nav_dots: list[QLabel] = []
        nav_specs = (
            (DETAIL_BG, "\U0001f5bc  Background"),
            (DETAIL_TOP_TOOLBAR, "\u2b06  Top toolbar"),
            (DETAIL_BOTTOM_TOOLBAR, "\u2b07  Bottom toolbar"),
            (DETAIL_GEAR, "\u2699  Gear icon"),
            (DETAIL_CSS, "{ }  CSS"),
        )
        for index, label in nav_specs:
            btn, dot = self._make_nav_button(index, label)
            nav_layout.addWidget(btn)
            self.detail_nav_buttons.append(btn)
            self.detail_nav_dots.append(dot)
        nav_layout.addStretch(1)
        return nav_layout

    def _build_detail_stack(self, body) -> None:
        """Right: stacked section pages (Background/Toolbars/Gear/CSS)."""
        self.detail_stack = QStackedWidget()
        body.addWidget(self.detail_stack, 1)
        self.detail_stack.addWidget(self._build_bg_section_page())
        self.detail_stack.addWidget(self._build_top_toolbar_section_page())
        self.detail_stack.addWidget(self._build_bottom_toolbar_section_page())
        self.detail_stack.addWidget(self._build_gear_section_page())
        self.detail_stack.addWidget(self._build_css_section_page())
        self._select_detail_section(DETAIL_BG)

    def _wire_detail_signals(self, layout) -> None:
        """Footer + control wiring for the detail page."""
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

    def _build_detail_page(self):
        # Plain widget (see _build_library_page): never a nested QDialog.
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(PAD, PAD, PAD, PAD)
        layout.setSpacing(PAD)
        page.setLayout(layout)

        self._build_detail_header(layout)

        # Middle split: left vertical section navigation + right stacked pages.
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(PAD)
        layout.addLayout(body, 1)

        self._build_detail_nav(body)
        self._build_detail_stack(body)
        self._wire_detail_signals(layout)
        return page

    def _select_detail_section(self, index: int) -> None:
        self.detail_stack.setCurrentIndex(index)
        for i, btn in enumerate(self.detail_nav_buttons):
            _set_style(
                btn,
                NAV_ACTIVE_STYLE if i == index else NAV_IDLE_STYLE,
            )
        # Dots depend on the selected section too (contrast colors differ
        # on the active blue button), so refresh them on every switch.
        if self._detail_id:
            theme = library.get_theme(self._detail_id)
            if theme is not None:
                self._update_detail_nav_dots(theme)

    def _build_section_card_page(self, title: str):
        """A detail section page: bold section title + rounded card + bottom stretch."""
        # Plain widget (see _build_library_page): never a nested QDialog.
        page = QWidget()
        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(GAP)
        page.setLayout(page_layout)

        heading = QLabel(title)
        _set_style(
            heading,
            "QLabel { font-weight: 700; font-size: 14px; }",
        )
        page_layout.addWidget(heading)

        card = QWidget()
        _set_object_name(card, "sectionCard")
        _set_style(card, _card_style())
        _apply_card_shadow(card)
        self._section_cards.append(card)
        card_layout = QVBoxLayout()
        # Anki container padding (deck-browser table: 1rem ≈ 16px).
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(PAD)
        card.setLayout(card_layout)
        page_layout.addWidget(card)
        return page, page_layout, card_layout

    def _button_row(self, parent_layout, *buttons):
        """An equal-width button row. Returns the row layout."""
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(GAP)
        parent_layout.addLayout(row)
        for button in buttons:
            row.addWidget(button, 1)
        return row

    @staticmethod
    def _make_image_preview(preview_w: int, preview_h: int):
        """Square preview label on the left (Anki-style dotted box)."""
        preview = QLabel()
        preview.setMinimumSize(preview_w, preview_h)
        _set_fixed_size(preview, preview_w, preview_h)
        preview.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        )
        preview.setWordWrap(True)
        _set_style(preview, _preview_box_style())
        return preview

    def _build_image_section(
        self,
        layout,
        title: str,
        set_text: str,
        preview_w: int,
        preview_h: int,
        slot: str = "",
    ):
        """One image-slot section: square preview on the left, enable + [Set | Clear] on the right."""
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(PAD)
        layout.addLayout(row)

        preview = self._make_image_preview(preview_w, preview_h)
        row.addWidget(preview)

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 4, 0, 0)
        right_col.setSpacing(GAP)
        row.addLayout(right_col, 1)

        enable = QCheckBox(title)
        right_col.addWidget(enable)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(GAP)
        right_col.addLayout(btn_row)
        set_button = QPushButton(set_text)
        set_button.setMinimumHeight(BUTTON_H)
        _set_style(set_button, PRIMARY_BUTTON_STYLE)
        clear_button = QPushButton("Clear")
        clear_button.setMinimumHeight(BUTTON_H)
        _set_style(clear_button, SECONDARY_BUTTON_STYLE)
        btn_row.addWidget(set_button)
        btn_row.addWidget(clear_button)
        btn_row.addStretch(1)
        right_col.addStretch(1)
        if slot:
            set_button.clicked.connect(partial(self._on_set_slot, slot))
            clear_button.clicked.connect(partial(self._on_clear_slot, slot))
            enable.toggled.connect(partial(self._on_slot_toggled, slot))
        return enable, preview, set_button, clear_button

    def _build_toolbar_section(self, layout, area: str, title: str, set_text: str):
        """One per-toolbar image section, fully wired (NOTES)."""
        return self._build_image_section(
            layout,
            title,
            set_text,
            TOOLBAR_PREVIEW_W,
            TOOLBAR_PREVIEW_H,
            slot=area,
        )

    def _build_slider_spin_col(
        self, parent_row, title: str, lo: int, hi: int, suffix: str
    ) -> tuple[JumpSlider, QSpinBox]:
        """Labeled horizontal JumpSlider + buttonless QSpinBox column."""
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(GAP)
        parent_row.addLayout(col, 1)
        label = QLabel(title)
        _set_style(label, "QLabel { font-size: 12px; }")
        col.addWidget(label)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(GAP)
        col.addLayout(row)
        slider = JumpSlider()
        slider.setOrientation(Qt.Orientation.Horizontal)
        slider.setRange(lo, hi)
        row.addWidget(slider, 1)
        spin = QSpinBox()
        spin.setRange(lo, hi)
        spin.setSuffix(suffix)
        try:
            spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        except (AttributeError, RuntimeError, TypeError):
            pass
        row.addWidget(spin)
        return slider, spin

    def _build_combo_col(
        self, parent_row, title: str, items: list[str]
    ) -> QComboBox:
        """Labeled QComboBox column."""
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(GAP)
        parent_row.addLayout(col, 1)
        label = QLabel(title)
        _set_style(label, "QLabel { font-size: 12px; }")
        col.addWidget(label)
        combo = QComboBox()
        combo.addItems(items)
        col.addWidget(combo)
        return combo

    def _build_bg_section_page(self):
        page, page_layout, card_layout = self._build_section_card_page(
            "Background"
        )
        self.bg_enable, self.preview, self.btn_set_bg, self.btn_clear_bg = (
            self._build_image_section(
                card_layout,
                "Enable background",
                "Set Background...",
                PREVIEW_W,
                PREVIEW_H,
                slot="background",
            )
        )

        divider = QWidget()
        try:
            divider.setFixedHeight(1)
        except (AttributeError, RuntimeError, TypeError):
            pass
        _set_style(divider, _divider_style())
        self._bg_divider = divider
        card_layout.addWidget(divider)

        sliders_row = QHBoxLayout()
        sliders_row.setContentsMargins(0, 0, 0, 0)
        sliders_row.setSpacing(PAD)
        card_layout.addLayout(sliders_row)
        self.opacity_slider, self.opacity_spin = self._build_slider_spin_col(
            sliders_row, "Opacity", 0, 100, " %"
        )
        self.blur_slider, self.blur_spin = self._build_slider_spin_col(
            sliders_row, "Blur", BLUR_MIN_PX, BLUR_MAX_PX, " px"
        )

        fit_show_row = QHBoxLayout()
        fit_show_row.setContentsMargins(0, 0, 0, 0)
        fit_show_row.setSpacing(PAD)
        card_layout.addLayout(fit_show_row)
        self.fit_combo = self._build_combo_col(
            fit_show_row, "Fit", list(BACKGROUND_FITS)
        )
        self.areas_combo = self._build_combo_col(
            fit_show_row, "Show on", list(_AREA_LABELS.values())
        )

        page_layout.addStretch(1)
        return page

    def _build_top_toolbar_section_page(self):
        page, page_layout, card_layout = self._build_section_card_page(
            "Top toolbar"
        )
        self.tb_enable, self.tb_preview, self.btn_set_tb, self.btn_clear_tb = (
            self._build_toolbar_section(
                card_layout,
                "toolbar",
                "Enable top toolbar",
                "Set Top Toolbar...",
            )
        )
        page_layout.addStretch(1)
        return page

    def _build_bottom_toolbar_section_page(self):
        page, page_layout, card_layout = self._build_section_card_page(
            "Bottom toolbar"
        )
        (
            self.tb_bottom_enable,
            self.tb_bottom_preview,
            self.btn_set_tb_bottom,
            self.btn_clear_tb_bottom,
        ) = self._build_toolbar_section(
            card_layout,
            "toolbar_bottom",
            "Enable bottom toolbar",
            "Set Bottom Toolbar...",
        )
        page_layout.addStretch(1)
        return page

    def _build_gear_section_page(self):
        page, page_layout, card_layout = self._build_section_card_page(
            "Gear icon"
        )
        self.gear_enable, self.gear_preview, self.btn_set_gear, self.btn_clear_gear = (
            self._build_image_section(
                card_layout,
                "Enable gear icon",
                "Set Gear...",
                GEAR_PREVIEW_SIZE,
                GEAR_PREVIEW_SIZE,
                slot="gear",
            )
        )
        page_layout.addStretch(1)
        return page

    def _build_css_section_page(self):
        page, _page_layout, card_layout = self._build_section_card_page("CSS")
        self.css_enable = QCheckBox("Enable custom CSS")
        card_layout.addWidget(self.css_enable)
        self.css_list = QListWidget()
        _set_object_name(self.css_list, "cssList")
        card_layout.addWidget(self.css_list, 1)
        self.btn_css_edit = QPushButton("Edit...")
        self.btn_css_delete = QPushButton("Delete")
        self.btn_css_folder = QPushButton("Open Folder")
        self.btn_css_reset = QPushButton("Reset")
        for button in (
            self.btn_css_edit,
            self.btn_css_delete,
            self.btn_css_folder,
            self.btn_css_reset,
        ):
            button.setMinimumHeight(BUTTON_H)
            _set_style(button, SECONDARY_BUTTON_STYLE)
        _set_style(self.btn_css_edit, PRIMARY_BUTTON_STYLE)
        self._button_row(card_layout, self.btn_css_edit, self.btn_css_delete)
        self._button_row(card_layout, self.btn_css_folder, self.btn_css_reset)
        return page

    def _flush_pending(self) -> None:
        self._flush_opacity()
        self._flush_blur()

    def _open_detail(self, theme_id: str) -> None:
        """Open a theme for viewing (does NOT apply it)."""
        if library.get_theme(theme_id) is None:
            return
        if theme_id != self._detail_id:
            self._flush_pending()
        self._detail_id = theme_id
        self.refresh_detail()
        self.pages.setCurrentIndex(PAGE_DETAIL)

    def _on_apply(self) -> None:
        self._flush_pending()
        self._run_modal(actions.apply_theme, self._detail_id)
        self.refresh_detail()

    def _on_back(self) -> None:
        self._flush_pending()
        detail_id = self._detail_id
        self.pages.setCurrentIndex(PAGE_LIBRARY)
        self.refresh_library()
        # Stay on the theme we just came from, not the active one.
        if detail_id and library.get_theme(detail_id) is not None:
            self._select_theme(detail_id)

    def _show_about(self) -> None:
        AboutDialog(self).exec()

    def accept(self) -> None:
        self._flush_pending()
        super().accept()

    def reject(self) -> None:
        # ESC closes through here (not closeEvent): same flush-then-hide.
        self._flush_pending()
        super().reject()

    def closeEvent(self, event) -> None:
        self._flush_pending()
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
        self._restyle_chrome()
        self.refresh_library()
        if self.pages.currentIndex() == PAGE_DETAIL:
            if library.get_theme(self._detail_id) is None:
                self.pages.setCurrentIndex(PAGE_LIBRARY)
                self.refresh_library()
            else:
                self.refresh_detail()

    def _restyle_chrome(self) -> None:
        """Re-apply Anki-theme-dependent borders (follows day/night switch).

        Colors are resolved live from Anki's theme manager, so reopening
        the window after switching between white and dark themes shows the
        matching faint lines without an Anki restart.
        """
        _set_style(self, _dialog_style())
        nav = getattr(self, "_nav_widget", None)
        if nav is not None:
            _set_style(nav, _nav_separator_style())
        side = getattr(self, "_library_side_widget", None)
        if side is not None:
            _set_style(side, _library_separator_style())
        for card in getattr(self, "_section_cards", []):
            _set_style(card, _card_style())
        divider = getattr(self, "_bg_divider", None)
        if divider is not None:
            _set_style(divider, _divider_style())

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

    def _cached_thumb(self, img) -> QPixmap | None:
        """Decoded image source, cached by path + mtime (refresh decodes all)."""
        key = str(img)
        try:
            mtime = img.stat().st_mtime_ns
        except OSError:
            return None
        hit = self._icon_cache.get(key)
        if hit is not None and hit[0] == mtime:
            return hit[1]
        try:
            pixmap = QPixmap(key)
        except (AttributeError, RuntimeError, TypeError, MemoryError):
            pixmap = None
        if pixmap is not None and pixmap.isNull():
            pixmap = None
        self._icon_cache[key] = (mtime, pixmap)
        return pixmap

    def _prune_icon_cache(self) -> None:
        """Drop cached images for themes no longer in the list."""
        keep = {
            str(t.display_image_path)
            for t in self._themes
            if t.display_image_path is not None
        }
        self._icon_cache = {
            k: v for k, v in self._icon_cache.items() if k in keep
        }

    def _update_library_icons(self, active: str = "") -> None:
        """NOTES shortcut: uniform status icons (dot lane + thumbnail).

        Every row — including Default and imageless themes — gets the same
        {STATUS_ICON_W}x{THUMB_SIZE} icon, so all names align on the left.
        """
        if not active:
            try:
                active = library.get_active_id()
            except (AttributeError, RuntimeError, OSError):
                active = ""
        try:
            brush = self.theme_list.palette().highlight()
        except (AttributeError, RuntimeError, TypeError):
            brush = None
        rows: list[tuple[int, QPixmap | None, bool]] = [(0, None, not active)]
        for row, theme in enumerate(self._themes, start=1):
            img = theme.display_image_path
            base = self._cached_thumb(img) if img is not None else None
            rows.append((row, base, theme.id == active))
        self._prune_icon_cache()
        for row, base, is_active in rows:
            try:
                item = self.theme_list.item(row)
                if item is not None:
                    item.setIcon(QIcon(_status_thumb(base, is_active, brush)))
            except (AttributeError, RuntimeError, TypeError):
                continue

    @staticmethod
    def _sync_slot_controls(
        enable: QCheckBox,
        clear_btn: QPushButton,
        has_file: bool,
        is_enabled: bool,
        set_btn: QPushButton | None = None,
    ) -> None:
        enable.blockSignals(True)
        enable.setChecked(has_file and is_enabled)
        enable.setEnabled(has_file)
        enable.blockSignals(False)
        if set_btn is not None:
            set_btn.setEnabled(True)
        clear_btn.setEnabled(has_file)

    def _refresh_detail_header(self, theme) -> None:
        """Header: name + Active/Preview status + Apply button state."""
        self._apply_detail_name(theme.name)
        is_active = theme.id == library.get_active_id()
        self.detail_status.setText("● Active" if is_active else "○ Preview")
        _set_style(
            self.detail_status,
            "QLabel { color: #22c55e; font-size: 12px; font-weight: 500; }"
            if is_active
            else "QLabel { font-size: 12px; }",
        )
        self.btn_apply.setEnabled(not is_active)

    def _refresh_detail_effects(self, theme) -> bool:
        """Background effects + slot switch. Returns bg_on for widgets."""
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
        self._sync_slot_controls(
            self.bg_enable, self.btn_clear_bg, has_bg, theme.background_enabled
        )
        for widget in (
            self.opacity_spin,
            self.opacity_slider,
            self.blur_spin,
            self.blur_slider,
            self.fit_combo,
            self.areas_combo,
        ):
            widget.setEnabled(bg_on)
        return bg_on

    def _refresh_detail_sections(self, theme) -> None:
        """Toolbar/gear sections + previews + CSS + nav dots."""
        # Toolbar sections are always settable (NOTES): "Show on" only
        # controls whether the MAIN background spills into the toolbars.
        # An area's own image works even with "Show on = main".
        for area, enable, set_btn, clear_btn in (
            ("toolbar", self.tb_enable, self.btn_set_tb, self.btn_clear_tb),
            (
                "toolbar_bottom",
                self.tb_bottom_enable,
                self.btn_set_tb_bottom,
                self.btn_clear_tb_bottom,
            ),
        ):
            self._sync_slot_controls(
                enable,
                clear_btn,
                bool(theme.area_rel(area)),
                theme.area_enabled(area),
                set_btn=set_btn,
            )
        self._update_toolbar_previews(theme)
        self._sync_slot_controls(
            self.gear_enable,
            self.btn_clear_gear,
            theme.gear_path is not None,
            theme.gear_enabled,
        )
        self._update_preview()
        self._update_gear_preview()
        self.refresh_css_list()
        self._update_detail_nav_dots(theme)

    def refresh_detail(self) -> None:
        theme = library.get_theme(self._detail_id)
        if theme is None:
            self.pages.setCurrentIndex(PAGE_LIBRARY)
            self.refresh_library()
            return
        self._refresh_detail_header(theme)
        self._refresh_detail_effects(theme)
        self._refresh_detail_sections(theme)

    def _update_detail_nav_dots(self, theme: Theme) -> None:
        bg_on = theme.background_path is not None and theme.background_enabled
        tb_on = bool(theme.area_rel("toolbar")) and theme.area_enabled("toolbar")
        tb_bottom_on = bool(theme.area_rel("toolbar_bottom")) and theme.area_enabled(
            "toolbar_bottom"
        )
        gear_on = theme.gear_path is not None and theme.gear_enabled
        css_on = bool(theme.assets.get("css")) and library.css_enabled(theme)
        states = (
            (DETAIL_BG, bg_on, True),
            (DETAIL_TOP_TOOLBAR, tb_on, True),
            (DETAIL_BOTTOM_TOOLBAR, tb_bottom_on, True),
            (DETAIL_GEAR, gear_on, True),
            (DETAIL_CSS, css_on, css_on),
        )
        for index, active_dot, show_dot in states:
            if index >= len(self.detail_nav_dots):
                continue
            dot = self.detail_nav_dots[index]
            dot.setText("\u25cf" if show_dot else "")
            # Dots on the selected (blue) button need light colors to stay
            # readable; elsewhere white (dark theme) / blue (light theme)
            # reads well on the window.
            selected = index == self.detail_stack.currentIndex()
            if active_dot:
                color = _dot_on_color(selected)
            else:
                color = "#b0b0b0" if selected else "#888888"
            _set_style(
                dot,
                f"QLabel {{ color: {color}; font-size: 10px; border: none; "
                "background: transparent; }",
            )

    def _apply_detail_name(self, name: str) -> None:
        """Show a short, elided name so the header never grows with it."""
        _set_elided_text(self.detail_name, name, NAME_MAX_W)

    def refresh_css_list(self) -> None:
        theme = library.get_theme(self._detail_id)
        customized = set(theme.assets.get("css", [])) if theme else set()
        self.css_enable.blockSignals(True)
        self.css_enable.setChecked(
            theme is not None and library.css_enabled(theme)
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
        try:
            set_action = _SLOT_SET_ACTIONS[slot]
        except KeyError:
            raise ValueError(f"Unsupported slot: {slot}")
        if self._run_modal(set_action, self._detail_id) is not None:
            if slot == "background":
                # List thumbnails show the background: redraw the list too.
                self.refresh_library()
            self.refresh_detail()

    def _on_clear_slot(self, slot: str, _checked: bool = False) -> None:
        try:
            clear_action = _SLOT_CLEAR_ACTIONS[slot]
        except KeyError:
            raise ValueError(f"Unsupported slot: {slot}")
        if self._run_modal(clear_action, self._detail_id) is not None:
            if slot == "background":
                self.refresh_library()
            self.refresh_detail()

    def _on_slot_toggled(self, slot: str, checked: bool) -> None:
        actions.set_image_enabled(self._detail_id, slot, checked)
        self.refresh_detail()

    @staticmethod
    def _sync_slider_spin(slider: QSlider, spin: QSpinBox, value: int) -> None:
        for widget in (slider, spin):
            widget.blockSignals(True)
            widget.setValue(value)
            widget.blockSignals(False)

    def _sync_opacity_widgets(self, value: int) -> None:
        self._sync_slider_spin(self.opacity_slider, self.opacity_spin, value)

    def _sync_blur_widgets(self, value: int) -> None:
        self._sync_slider_spin(self.blur_slider, self.blur_spin, value)

    def _update_preview(self) -> None:
        theme = library.get_theme(self._detail_id)
        if theme is None:
            _preview_text(self.preview, DEFAULT_LABEL)
            return
        # NOTES: cover wins when present, background is the fallback.
        _render_slot_preview(
            self.preview,
            theme.display_image_path,
            theme.background_enabled,
            PREVIEW_W,
            "(no background image yet)",
            "(background disabled)",
        )

    def _update_toolbar_previews(self, theme) -> None:
        """Toolbar previews: own image, else a note that main is inherited."""
        empty_note = (
            "(uses the main background)"
            if theme.background_areas == "all"
            else "(plain \u2014 set an image)"
        )
        for area, preview in (
            ("toolbar", self.tb_preview),
            ("toolbar_bottom", self.tb_bottom_preview),
        ):
            rel = theme.area_rel(area)
            _render_slot_preview(
                preview,
                (theme.dir / rel) if rel else None,
                theme.area_enabled(area),
                TOOLBAR_PREVIEW_W,
                empty_note,
                "(hidden)",
            )

    def _update_gear_preview(self) -> None:
        theme = library.get_theme(self._detail_id)
        _render_slot_preview(
            self.gear_preview,
            theme.gear_path if theme else None,
            theme.gear_enabled if theme else True,
            GEAR_PREVIEW_SIZE,
            "(default gear)",
            "(gear disabled)",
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
            showInfo(f"Could not save {target}.css", parent=self)
            return
        try:
            atomic_write_text(path, text)
        except OSError as exc:
            showInfo(f"Could not save {target}.css: {exc}", parent=self)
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

    def _prompt_name(self, title: str, label: str, initial: str) -> str | None:
        editor = TextInputDialog(self, title, label, initial)
        if not editor.exec():
            return None
        return editor.value()

    def _on_add(self) -> None:
        name = self._prompt_name("New Theme", "Theme name:", "My Theme")
        if name is None:
            return
        theme = self._run_modal(actions.add_theme_to, name)
        if theme is not None:
            self.refresh_library()
            self._open_detail(theme.id)

    def _on_apply_selected(self) -> None:
        # NOTES: row 0 is Default — Apply here = Restore Default.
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
        name = self._prompt_name("Rename Theme", "Theme name:", theme.name)
        if name is None:
            return
        if self._run_modal(actions.rename_theme_to, theme_id, name) is not None:
            self.refresh_library()

    def _on_duplicate(self) -> None:
        theme_id = self._selected_id()
        if not theme_id:
            return
        theme = library.get_theme(theme_id)
        if theme is None:
            return
        name = self._prompt_name(
            "Duplicate Theme", "New theme name:", f"{theme.name} copy"
        )
        if name is None:
            return
        clone = self._run_modal(actions.clone_theme, theme_id, name)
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
