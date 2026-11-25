# Settings window — Qt only, no business logic.
# State changes go through actions.* (tested), this module only wires widgets.
#
# Two pages: the theme LIBRARY (outer, start here when nothing is active)
# and the theme DETAIL (bg settings + css tab, start here otherwise).

from pathlib import Path

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QPixmap,
    Qt,
)

from . import actions, library
from .library import CSS_TARGETS, Theme

TITLE = "Theme Store Settings"
DEFAULT_LABEL = "Default (no background)"
PREVIEW_W, PREVIEW_H = 420, 260
PAGE_LIBRARY = 0
PAGE_DETAIL = 1

_instance: "SettingsDialog | None" = None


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


class SettingsDialog(QDialog):
    """Theme Store window: library list outside, theme detail inside."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent or mw)
        self.setWindowTitle(TITLE)
        self.resize(640, 480)
        self._themes: list[Theme] = []
        self._detail_id = ""

        root = QVBoxLayout()
        self.setLayout(root)
        self.pages = QStackedWidget()
        root.addWidget(self.pages)

        self.page_library = self._build_library_page()
        self.page_detail = self._build_detail_page()
        self.pages.addWidget(self.page_library)
        self.pages.addWidget(self.page_detail)

        self.refresh()
        if library.get_active() is None:
            self.pages.setCurrentIndex(PAGE_LIBRARY)
        else:
            self._open_detail(library.get_active_id())

    # -- library page (outer) ------------------------------------------

    def _build_library_page(self):
        page = QDialog()
        layout = QVBoxLayout()
        page.setLayout(layout)

        layout.addWidget(QLabel("Themes"))
        self.theme_list = QListWidget()
        layout.addWidget(self.theme_list)
        self.theme_list.itemDoubleClicked.connect(self._on_library_activated)
        self.theme_list.currentRowChanged.connect(self._on_library_row_changed)

        row1 = QHBoxLayout()
        layout.addLayout(row1)
        self.btn_add = QPushButton("Add Theme...")
        self.btn_customize = QPushButton("Customize...")
        self.btn_apply_list = QPushButton("Apply")
        self.btn_duplicate = QPushButton("Duplicate")
        self.btn_rename = QPushButton("Rename...")
        self.btn_delete = QPushButton("Delete")
        for button in (self.btn_add, self.btn_customize, self.btn_apply_list,
                       self.btn_duplicate, self.btn_rename, self.btn_delete):
            row1.addWidget(button)

        row2 = QHBoxLayout()
        layout.addLayout(row2)
        self.btn_restore = QPushButton("Restore Default")
        self.btn_folder = QPushButton("Open Folder")
        for button in (self.btn_restore, self.btn_folder):
            row2.addWidget(button)

        row3 = QHBoxLayout()
        layout.addLayout(row3)
        self.btn_export = QPushButton("Export...")
        self.btn_import = QPushButton("Import...")
        self.btn_close = QPushButton("Close")
        for button in (self.btn_export, self.btn_import, self.btn_close):
            row3.addWidget(button)

        self.btn_add.clicked.connect(self._on_add)
        self.btn_customize.clicked.connect(self._on_customize)
        self.btn_apply_list.clicked.connect(self._on_apply_selected)
        self.btn_duplicate.clicked.connect(self._on_duplicate)
        self.btn_rename.clicked.connect(self._on_rename)
        self.btn_delete.clicked.connect(self._on_delete)
        self.btn_restore.clicked.connect(self._on_restore)
        self.btn_export.clicked.connect(self._on_export)
        self.btn_import.clicked.connect(self._on_import)
        self.btn_folder.clicked.connect(actions.open_theme_folder)
        self.btn_close.clicked.connect(self.accept)
        return page

    def _selected_id(self) -> str:
        row = self.theme_list.currentRow()
        if row <= 0 or row - 1 >= len(self._themes):
            return ""
        return self._themes[row - 1].id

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
            # NOTES #6: Default row — Apply = Restore Default.
            # Enabled only when something is active (otherwise nothing to do).
            self.btn_apply_list.setEnabled(bool(library.get_active_id()))
        else:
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

    # -- detail page (inner) -------------------------------------------

    def _build_detail_page(self):
        page = QDialog()
        layout = QVBoxLayout()
        page.setLayout(layout)

        top = QHBoxLayout()
        layout.addLayout(top)
        self.btn_back = QPushButton("\u2039 Themes")
        self.detail_name = QLabel("")
        top.addWidget(self.btn_back)
        top.addWidget(self.detail_name, 1)
        self.detail_status = QLabel("")
        top.addWidget(self.detail_status)
        self.btn_apply = QPushButton("Apply Theme")
        top.addWidget(self.btn_apply)
        self.btn_back.clicked.connect(self._on_back)
        self.btn_apply.clicked.connect(self._on_apply)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        bg_tab = QDialog()
        bg_layout = QVBoxLayout()
        bg_tab.setLayout(bg_layout)
        bg_layout.addWidget(QLabel("Preview"))
        self.preview = QLabel()
        self.preview.setMinimumSize(PREVIEW_W, PREVIEW_H)
        bg_layout.addWidget(self.preview)
        self.btn_set_bg = QPushButton("Set Background...")
        bg_layout.addWidget(self.btn_set_bg)
        self.btn_set_bg.clicked.connect(self._on_set_background)
        bg_layout.addWidget(QLabel("Opacity"))
        opacity_row = QHBoxLayout()
        bg_layout.addLayout(opacity_row)
        self.opacity_spin = QSpinBox()
        self.opacity_spin.setRange(0, 100)
        self.opacity_spin.setSuffix(" %")
        opacity_row.addWidget(self.opacity_spin)
        self.opacity_slider = QSlider()
        self.opacity_slider.setOrientation(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        opacity_row.addWidget(self.opacity_slider, 1)
        self.tabs.addTab(bg_tab, "Background")

        css_tab = QDialog()
        css_layout = QVBoxLayout()
        css_tab.setLayout(css_layout)
        self.css_enable = QCheckBox("Enable custom CSS")
        css_layout.addWidget(self.css_enable)
        self.css_list = QListWidget()
        css_layout.addWidget(self.css_list)
        css_row = QHBoxLayout()
        css_layout.addLayout(css_row)
        self.btn_css_edit = QPushButton("Edit...")
        self.btn_css_delete = QPushButton("Delete")
        css_row.addWidget(self.btn_css_edit)
        css_row.addWidget(self.btn_css_delete)
        css_row2 = QHBoxLayout()
        css_layout.addLayout(css_row2)
        self.btn_css_folder = QPushButton("Open Folder")
        self.btn_css_reset = QPushButton("Reset")
        css_row2.addWidget(self.btn_css_folder)
        css_row2.addWidget(self.btn_css_reset)
        self.tabs.addTab(css_tab, "CSS")

        bottom = QHBoxLayout()
        layout.addLayout(bottom)
        self.btn_detail_close = QPushButton("Close")
        bottom.addWidget(self.btn_detail_close)

        self.opacity_slider.valueChanged.connect(self._on_slider_changed)
        self.opacity_spin.valueChanged.connect(self._on_spin_changed)
        self.css_list.currentRowChanged.connect(self._on_css_row_changed)
        self.css_enable.toggled.connect(self._on_css_toggled)
        self.btn_css_edit.clicked.connect(self._on_css_edit)
        self.btn_css_delete.clicked.connect(self._on_css_delete)
        self.btn_css_folder.clicked.connect(self._on_css_folder)
        self.btn_css_reset.clicked.connect(self._on_css_reset)
        self.btn_detail_close.clicked.connect(self.accept)
        return page

    def _open_detail(self, theme_id: str) -> None:
        """Open a theme for viewing (does NOT apply it)."""
        if library.get_theme(theme_id) is None:
            return
        self._detail_id = theme_id
        self.refresh_detail()
        self.pages.setCurrentIndex(PAGE_DETAIL)

    def _on_apply(self) -> None:
        actions.apply_theme(self._detail_id)
        self.refresh_detail()

    def _on_back(self) -> None:
        self.pages.setCurrentIndex(PAGE_LIBRARY)
        self.refresh_library()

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

        self.theme_list.blockSignals(True)
        self.theme_list.clear()
        self.theme_list.addItem(
            f"● {DEFAULT_LABEL}" if not active else DEFAULT_LABEL
        )
        for theme in self._themes:
            mark = "● " if theme.id == active else ""
            self.theme_list.addItem(f"{mark}{theme.name}")
        try:
            selected = [t.id for t in self._themes].index(active) + 1
        except ValueError:
            selected = 0
        self.theme_list.setCurrentRow(selected)
        self.theme_list.blockSignals(False)
        self._on_library_row_changed()

    def refresh_detail(self) -> None:
        theme = library.get_theme(self._detail_id)
        if theme is None:
            self.pages.setCurrentIndex(PAGE_LIBRARY)
            self.refresh_library()
            return
        self.detail_name.setText(theme.name)
        is_active = theme.id == library.get_active_id()
        self.detail_status.setText("● Active" if is_active else "○ Preview")
        self.btn_apply.setEnabled(not is_active)
        self._sync_opacity_widgets(int(theme.opacity * 100))
        self._update_preview()
        self.refresh_css_list()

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
        self._apply_opacity(value)

    def _on_spin_changed(self, value: int) -> None:
        self._apply_opacity(value)

    def _apply_opacity(self, value: int) -> None:
        actions.set_opacity(self._detail_id, value / 100)
        self._sync_opacity_widgets(value)

    def _on_set_background(self) -> None:
        if actions.set_theme_background(self._detail_id) is not None:
            self.refresh_detail()

    def _sync_opacity_widgets(self, value: int) -> None:
        self.opacity_slider.blockSignals(True)
        self.opacity_slider.setValue(value)
        self.opacity_slider.blockSignals(False)
        self.opacity_spin.blockSignals(True)
        self.opacity_spin.setValue(value)
        self.opacity_spin.blockSignals(False)

    def _update_preview(self) -> None:
        theme = library.get_theme(self._detail_id)
        if theme is None:
            self.preview.setText(DEFAULT_LABEL)
            return
        bg = theme.background_path
        if bg is None:
            self.preview.setText("(no background image yet)")
            return
        pixmap = QPixmap(str(bg))
        if pixmap.isNull():
            self.preview.setText("(cannot load image)")
            return
        self.preview.setPixmap(
            pixmap.scaled(
                PREVIEW_W,
                PREVIEW_H,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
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
        path = library.add_css_file(self._detail_id, target)
        if path is None:
            return
        try:
            initial = path.read_text(encoding="utf-8")
        except OSError:
            initial = ""
        editor = CssEditorDialog(
            self, f"{target}.css", initial, lambda text: self._save_css(path, text)
        )
        editor.exec()

    def _save_css(self, path, text: str) -> None:
        try:
            Path(path).write_text(text, encoding="utf-8")
        except OSError:
            return
        self.refresh_css_list()

    def _on_css_delete(self) -> None:
        target = self._css_target_at_row(self.css_list.currentRow())
        if not target:
            return
        if actions.delete_css_file(self._detail_id, f"{target}.css"):
            self.refresh_css_list()

    def _on_css_folder(self) -> None:
        actions.open_css_folder(self._detail_id)

    def _on_css_reset(self) -> None:
        target = self._css_target_at_row(self.css_list.currentRow())
        if not target:
            return
        if actions.reset_css_file(self._detail_id, f"{target}.css"):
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
        theme = actions.add_theme()
        if theme is not None:
            self.refresh_library()
            self._open_detail(theme.id)

    def _on_apply_selected(self) -> None:
        # NOTES #6: row 0 is Default — Apply here = Restore Default.
        if self.theme_list.currentRow() == 0:
            actions.restore_default()
            self.refresh_library()
            return
        theme_id = self._selected_id()
        if theme_id:
            actions.apply_theme(theme_id)
            self.refresh_library()

    def _on_rename(self) -> None:
        theme_id = self._selected_id()
        if theme_id and actions.rename_theme(theme_id) is not None:
            self.refresh_library()

    def _on_duplicate(self) -> None:
        theme_id = self._selected_id()
        if not theme_id:
            return
        clone = actions.clone_theme(theme_id)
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
        if actions.delete_theme(theme_id):
            self.refresh_library()

    def _on_restore(self) -> None:
        actions.restore_default()
        self.refresh_library()

    def _on_export(self) -> None:
        if actions.export_theme_file(self._selected_id()) is not None:
            self.refresh_library()

    def _on_import(self) -> None:
        if actions.import_theme_file() is not None:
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
