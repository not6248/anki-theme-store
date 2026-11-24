# Settings window — Qt only, no business logic.
# State changes go through actions.* (tested), this module only wires widgets.

from aqt import mw
from aqt.qt import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QPixmap,
    Qt,
)

from . import actions, library
from .library import Theme

TITLE = "Simple Theme Settings"
DEFAULT_LABEL = "Default (no background)"
PREVIEW_W, PREVIEW_H = 420, 260

_instance: "SettingsDialog | None" = None


class SettingsDialog(QDialog):
    """Standalone settings window: pick a theme, preview it, tune opacity."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent or mw)
        self.setWindowTitle(TITLE)
        self.resize(620, 420)
        self._themes: list[Theme] = []

        root = QHBoxLayout()
        self.setLayout(root)

        left = QVBoxLayout()
        root.addLayout(left)
        left.addWidget(QLabel("Themes"))
        self.theme_list = QListWidget()
        left.addWidget(self.theme_list)

        right = QVBoxLayout()
        root.addLayout(right)
        right.addWidget(QLabel("Preview"))
        self.preview = QLabel()
        self.preview.setMinimumSize(PREVIEW_W, PREVIEW_H)
        right.addWidget(self.preview)

        right.addWidget(QLabel("Opacity"))
        opacity_row = QHBoxLayout()
        right.addLayout(opacity_row)
        self.opacity_spin = QSpinBox()
        self.opacity_spin.setRange(0, 100)
        self.opacity_spin.setSuffix(" %")
        opacity_row.addWidget(self.opacity_spin)
        self.opacity_slider = QSlider()
        self.opacity_slider.setOrientation(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        opacity_row.addWidget(self.opacity_slider, 1)

        buttons = QHBoxLayout()
        right.addLayout(buttons)
        self.btn_add = QPushButton("Add Image...")
        self.btn_delete = QPushButton("Delete")
        self.btn_restore = QPushButton("Restore Default")
        self.btn_folder = QPushButton("Open Folder")
        self.btn_close = QPushButton("Close")
        for button in (
            self.btn_add,
            self.btn_delete,
            self.btn_restore,
            self.btn_folder,
            self.btn_close,
        ):
            buttons.addWidget(button)

        share_row = QHBoxLayout()
        right.addLayout(share_row)
        self.btn_export = QPushButton("Export...")
        self.btn_import = QPushButton("Import...")
        for button in (self.btn_export, self.btn_import):
            share_row.addWidget(button)

        self.theme_list.currentRowChanged.connect(self._on_row_changed)
        self.opacity_slider.valueChanged.connect(self._on_slider_changed)
        self.opacity_spin.valueChanged.connect(self._on_spin_changed)
        self.btn_add.clicked.connect(self._on_add)
        self.btn_delete.clicked.connect(self._on_delete)
        self.btn_restore.clicked.connect(self._on_restore)
        self.btn_export.clicked.connect(self._on_export)
        self.btn_import.clicked.connect(self._on_import)
        self.btn_folder.clicked.connect(actions.open_theme_folder)
        self.btn_close.clicked.connect(self.accept)

        self.refresh()

    # -- state ---------------------------------------------------------

    def refresh(self) -> None:
        """Rebuild the list from the library and sync widgets with config."""
        self._themes = library.list_themes()
        active = library.get_active_id()

        self.theme_list.blockSignals(True)
        self.theme_list.clear()
        self.theme_list.addItem(DEFAULT_LABEL)
        for theme in self._themes:
            self.theme_list.addItem(theme.name)
        try:
            selected = [t.id for t in self._themes].index(active) + 1
        except ValueError:
            selected = 0
        self.theme_list.setCurrentRow(selected)
        self.theme_list.blockSignals(False)

        current = library.get_active()
        opacity = current.opacity if current else 1.0
        self._sync_opacity_widgets(int(opacity * 100))
        self.btn_delete.setEnabled(selected > 0)
        self._update_preview()

    # -- widget callbacks -----------------------------------------------

    def _on_row_changed(self, row: int) -> None:
        if row <= 0:
            actions.set_theme("")
        else:
            actions.set_theme(self._themes[row - 1].id)
        self.btn_delete.setEnabled(row > 0)
        self._update_preview()

    def _on_slider_changed(self, value: int) -> None:
        self._apply_opacity(value)

    def _on_spin_changed(self, value: int) -> None:
        self._apply_opacity(value)

    def _apply_opacity(self, value: int) -> None:
        actions.set_opacity(value / 100)
        self._sync_opacity_widgets(value)

    def _sync_opacity_widgets(self, value: int) -> None:
        self.opacity_slider.blockSignals(True)
        self.opacity_slider.setValue(value)
        self.opacity_slider.blockSignals(False)
        self.opacity_spin.blockSignals(True)
        self.opacity_spin.setValue(value)
        self.opacity_spin.blockSignals(False)

    def _on_add(self) -> None:
        actions.add_theme_image()
        self.refresh()

    def _on_delete(self) -> None:
        row = self.theme_list.currentRow()
        if row <= 0:
            return
        if actions.delete_theme(self._themes[row - 1].id):
            self.refresh()

    def _on_restore(self) -> None:
        actions.restore_default()
        self.refresh()

    def _on_export(self) -> None:
        row = self.theme_list.currentRow()
        if row <= 0:
            actions.export_theme_file("")
            return
        if actions.export_theme_file(self._themes[row - 1].id) is not None:
            self.refresh()

    def _on_import(self) -> None:
        if actions.import_theme_file() is not None:
            self.refresh()

    def _update_preview(self) -> None:
        row = self.theme_list.currentRow()
        if row <= 0:
            self.preview.setText(DEFAULT_LABEL)
            return
        pixmap = QPixmap(str(self._themes[row - 1].background_path))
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
