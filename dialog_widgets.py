# Widgets / small dialogs / preview helpers (verbatim move from dialog.py, 4b-3).
# No behavior change. Imported and re-exported by dialog.py.

from __future__ import annotations

from pathlib import Path

from aqt.qt import (
    QColor,
    QDesktopServices,
    QDialog,
    QHBoxLayout,
    QIcon,
    QLabel,
    QLineEdit,
    QPainter,
    QPixmap,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QStyle,
    QStyleOptionSlider,
    QUrl,
    QVBoxLayout,
    Qt,
)
from aqt.utils import showInfo

from .bundle import addon_version
from .const import KOFI_SYMBOL, MAX_NAME_LEN, REPO_URL, SUPPORT_URL
from .dialog_consts import (
    ABOUT_WIDTH,
    BUTTON_H,
    GAP,
    INDICATOR_W,
    PAD,
    PILL_H,
    PILL_RADIUS,
    PILL_W,
    STATUS_ICON_W,
    THUMB_SIZE,
)
from .dialog_qss import (
    SUPPORT_BUTTON_STYLE,
    SUPPORT_ICON_PX,
    _preview_box_style,
    _preview_image_style,
    _set_style,
)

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

    def _build_header(self, layout) -> None:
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
        except (AttributeError, RuntimeError, TypeError):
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

    def _build_body(self, layout) -> None:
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

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About Theme Store")
        layout = QVBoxLayout()
        layout.setContentsMargins(PAD * 2, PAD * 2, PAD * 2, PAD)
        layout.setSpacing(GAP)
        self.setLayout(layout)
        self._build_header(layout)
        self._build_body(layout)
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
    button.setMinimumHeight(BUTTON_H)
    return button


def _rounded_pixmap(pixmap: QPixmap, radius: int = 8) -> QPixmap:
    """Clip a square pixmap to rounded corners in real Qt; no-op on fakes."""
    if not hasattr(pixmap, "devicePixelRatio") or pixmap.isNull():
        return pixmap
    try:
        from aqt.qt import QPainterPath

        w, h = pixmap.width(), pixmap.height()
        out = QPixmap(w, h)
        out.fill(Qt.GlobalColor.transparent)
        painter = QPainter(out)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setRenderHint(
                QPainter.RenderHint.SmoothPixmapTransform, True
            )
            path = QPainterPath()
            path.addRoundedRect(0.0, 0.0, float(w), float(h), float(radius), float(radius))
            painter.setClipPath(path)
            painter.drawPixmap(0, 0, pixmap)
        finally:
            painter.end()
        return out
    except (ImportError, AttributeError, RuntimeError, TypeError):
        return pixmap


def _preview_text(label: QLabel, text: str) -> None:
    """Show a placeholder note (must clear first: setPixmap clears text)."""
    label.clear()
    _set_style(label, _preview_box_style())
    label.setText(text)


def _preview_image(label: QLabel, pixmap: QPixmap, radius: int = 8) -> None:
    """Show an image (clear() first so a previous note is dropped)."""
    label.clear()
    _set_style(label, _preview_image_style())
    label.setPixmap(_rounded_pixmap(pixmap, radius))


def _render_slot_preview(
    label: QLabel,
    path: Path | None,
    enabled: bool,
    size: int,
    empty_text: str,
    disabled_text: str,
) -> None:
    """Render an image slot preview or the appropriate placeholder note."""
    if path is None:
        _preview_text(label, empty_text)
        return
    if not enabled:
        _preview_text(label, disabled_text)
        return
    try:
        pixmap = QPixmap(str(path))
    except MemoryError:
        # Giant image decode OOM: file size does not predict decode size,
        # so catch at load (precise) instead of pre-checking size.
        _preview_text(label, "(cannot load image)")
        return
    if pixmap.isNull():
        _preview_text(label, "(cannot load image)")
        return
    try:
        _preview_image(label, _square_thumb(pixmap, size))
    except MemoryError:
        _preview_text(label, "(cannot load image)")


def _set_elided_text(label: QLabel, text: str, max_width: int) -> None:
    """Show `text` elided to `max_width` with the full string in the tooltip."""
    label.setToolTip(text)
    label.setText(
        label.fontMetrics().elidedText(
            text, Qt.TextElideMode.ElideRight, max_width
        )
    )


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
    except (AttributeError, RuntimeError, TypeError, MemoryError):
        return pixmap.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )


def _draw_thumb_base(painter, base, real_qt) -> None:
    """Draw thumbnail or 'No background' placeholder onto the canvas."""
    if base is not None:
        painter.drawPixmap(
            INDICATOR_W,
            0,
            _rounded_pixmap(_square_thumb(base, THUMB_SIZE), 6),
        )
    elif real_qt:
        # No custom background: let the Anki palette show through.
        # Neutral gray text stays readable in light and dark mode.
        painter.setPen(QColor("#888888"))
        painter.drawText(
            INDICATOR_W,
            0,
            THUMB_SIZE,
            THUMB_SIZE,
            int(Qt.AlignmentFlag.AlignCenter),
            "No background",
        )


def _draw_active_badge(painter, brush, real_qt) -> None:
    """Draw the green Active pill (real Qt) or lane pill (fakes)."""
    if real_qt:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#22c55e"))
        painter.drawRoundedRect(INDICATOR_W + 6, 6, 48, 20, 10, 10)
        painter.setPen(QColor("#052e16"))
        font = painter.font()
        font.setPixelSize(11)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(
            INDICATOR_W + 6,
            6,
            48,
            20,
            int(Qt.AlignmentFlag.AlignCenter),
            "Active",
        )
    else:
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


def _status_thumb(base: QPixmap | None, active: bool, brush) -> QPixmap:
    """Square card thumbnail with an Active badge when active.

    Every item gets the same {STATUS_ICON_W}x{THUMB_SIZE} icon. `base` is
    None for items without an image (e.g. Default).
    """
    try:
        canvas = QPixmap(STATUS_ICON_W, THUMB_SIZE)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        try:
            real_qt = hasattr(painter, "drawText")
            _draw_thumb_base(painter, base, real_qt)
            if active:
                _draw_active_badge(painter, brush, real_qt)
        finally:
            painter.end()
        return canvas
    except (AttributeError, RuntimeError, TypeError, MemoryError):
        # Fall back: thumbnail alone (or nothing) without the lane.
        if base is not None:
            return _square_thumb(base, THUMB_SIZE)
        return QPixmap()

