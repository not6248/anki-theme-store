# Simple Theme — ระบบธีมพื้นหลังสำหรับ Anki
#
# โครงสร้าง:
#   themes/       รูปพื้นหลังแต่ละธีม (ไฟล์ละ 1 ธีม)
#   config.json   theme ที่เลือก + opacity
#
# เมนู: Tools > Simple Theme
#   - เพิ่มรูปธีม...
#   - รายชื่อธีม (คลิกเพื่อสลับ)
#   - คืนค่าเริ่มต้น (Restore default)
#   - เปิดโฟลเดอร์ธีม
#
# หลักการ: ฉีด CSS body::before ที่มีรูปเป็นพื้นหลังลงในหน้าที่ Anki จะแสดง
#          -> ไม่แตะ CSS/การ์ดของผู้ใช้เลย ลบ addon แล้วกลับปกติทันที

import shutil
from pathlib import Path
from urllib.parse import quote

from aqt import gui_hooks, mw
from aqt.qt import QAction, QFileDialog
from aqt.utils import openFolder, showInfo

ADDON = "simple_theme"
ADDON_DIR = Path(__file__).parent
THEME_DIR = ADDON_DIR / "themes"

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg")

# ให้ Anki เสิร์ฟรูปใน themes/ ผ่าน /_addons/simple_theme/themes/<ชื่อไฟล์>
mw.addonManager.setWebExports(ADDON, r"themes/.*")


# ---------------------------------------------------------------- config

def get_cfg() -> dict:
    return mw.addonManager.getConfig(ADDON) or {}


def set_cfg(**updates) -> None:
    cfg = get_cfg()
    cfg.update(updates)
    mw.addonManager.writeConfig(ADDON, cfg)


def current_theme() -> str:
    name = (get_cfg().get("theme") or "").strip()
    return name if (THEME_DIR / name).is_file() else ""


def theme_files() -> list[Path]:
    if not THEME_DIR.is_dir():
        return []
    return sorted(
        (p for p in THEME_DIR.iterdir()
         if p.is_file() and p.suffix.lower() in IMAGE_EXTS and not p.name.startswith(".")),
        key=lambda p: p.name.lower(),
    )


# ---------------------------------------------------------------- CSS

def build_css() -> str:
    name = current_theme()
    if not name:
        return ""

    try:
        opacity = float(get_cfg().get("opacity", 1.0))
    except (TypeError, ValueError):
        opacity = 1.0
    opacity = max(0.0, min(1.0, opacity))

    url = f"/_addons/{ADDON}/themes/{quote(name)}"
    return f"""
    body::before {{
        content: "";
        position: fixed;
        top: 0; left: 0; bottom: 0; right: 0;
        background-image: url("{url}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
        opacity: {opacity};
        z-index: -99;
        pointer-events: none;
    }}
    """


def inject_css(web_content, context) -> None:
    css = build_css()
    if css:
        web_content.head += f"<style>{css}</style>"


gui_hooks.webview_will_set_content.append(inject_css)


# ---------------------------------------------------------------- actions

def redraw() -> None:
    """วาดหน้าใหม่ทันทีหลังเปลี่ยนธีม"""
    mw.moveToState("deckBrowser")
    try:
        mw.toolbar.draw()
    except Exception:
        pass


def apply_theme(name: str) -> None:
    set_cfg(theme=name)
    redraw()
    showInfo(f"ใช้ธีม: {Path(name).stem}", parent=mw)


def restore_default() -> None:
    set_cfg(theme="")
    redraw()
    showInfo("คืนค่าเริ่มต้นแล้ว (ไม่มีพื้นหลัง)", parent=mw)


def add_theme_image() -> None:
    path, _ = QFileDialog.getOpenFileName(
        mw,
        "เลือกรูปสำหรับธีมใหม่",
        str(Path.home()),
        "Images (*.png *.jpg *.jpeg *.webp *.gif *.bmp *.svg)",
    )
    if not path:
        return

    src = Path(path)
    THEME_DIR.mkdir(parents=True, exist_ok=True)

    dest = THEME_DIR / src.name
    i = 2
    while dest.exists():
        dest = THEME_DIR / f"{src.stem} ({i}){src.suffix.lower()}"
        i += 1

    shutil.copyfile(src, dest)
    apply_theme(dest.name)


def open_theme_folder() -> None:
    THEME_DIR.mkdir(parents=True, exist_ok=True)
    openFolder(str(THEME_DIR))


# ---------------------------------------------------------------- menu

menu = mw.form.menuTools.addMenu("Simple Theme")


def rebuild_menu() -> None:
    """สร้างเมนูใหม่ทุกครั้งที่เปิด เพื่อให้รายชื่อธีมตรงกับไฟล์จริง"""
    menu.clear()

    act_add = QAction("เพิ่มรูปธีม…", menu)
    act_add.triggered.connect(add_theme_image)
    menu.addAction(act_add)

    menu.addSeparator()

    files = theme_files()
    if not files:
        empty = QAction("(ยังไม่มีธีม)", menu)
        empty.setEnabled(False)
        menu.addAction(empty)

    active = current_theme()
    for f in files:
        act = QAction(f.stem, menu)
        act.setCheckable(True)
        act.setChecked(f.name == active)
        act.triggered.connect(lambda _=False, n=f.name: apply_theme(n))
        menu.addAction(act)

    menu.addSeparator()

    act_restore = QAction("คืนค่าเริ่มต้น (Restore default)", menu)
    act_restore.setEnabled(bool(active))
    act_restore.triggered.connect(restore_default)
    menu.addAction(act_restore)

    act_folder = QAction("เปิดโฟลเดอร์ธีม", menu)
    act_folder.triggered.connect(open_theme_folder)
    menu.addAction(act_folder)


menu.aboutToShow.connect(rebuild_menu)
