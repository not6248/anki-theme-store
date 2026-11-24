# Simple Theme

ระบบธีมพื้นหลังสำหรับ Anki — เลือกรูปพื้นหลังจากเมนู เพิ่มรูปใหม่ได้ เปลี่ยนใจก็ Restore กลับค่าเริ่มต้นได้ในคลิกเดียว

> เก็บรูปไว้ใน `themes/` ไฟล์ละ 1 ธีม ไม่แตะ CSS / การ์ดของผู้ใช้ ลบ addon แล้วกลับปกติทันที

## วิธีติดตั้ง (dev / sandbox)

```bash
# โคลนแล้วลิงก์เข้า sandbox
git clone <repo-url> simple_theme
ln -s "$PWD/simple_theme" ~/anki-sandbox/data/addons21/simple_theme
# หรือ copy ทั้งโฟลเดอร์ไปวางที่ ~/anki-sandbox/data/addons21/simple_theme
```

แล้วรีสตาร์ท Anki (`~/anki-sandbox/run.sh`)

## วิธีใช้

`Tools > Simple Theme...` เปิดหน้าต่าง Settings แยกทันที (ไม่มีเมนูย่อยแล้ว):

- คลิกรายชื่อเพื่อสลับธีม (มี preview ให้ดูก่อน)
- Opacity: ช่องกรอกตัวเลขซ้าย + สไลด์แนวนอนขวา ซิงก์กันสองทาง เห็นผลทันที
- ปุ่ม `Add Image...` / `Delete` (ถามยืนยันก่อนลบ) / `Restore Default` / `Open Folder` / `Close`

ตั้งค่าละเอียด (ความทึบ) ที่ `Tools > Add-ons > Simple Theme > Config`:

```json
{
  "theme": "Milkyway.png",
  "opacity": 1.0
}
```

| key | ค่า | หมายถึง |
| --- | --- | --- |
| `theme` | ชื่อไฟล์ใน `themes/` หรือ `""` | `""` = ไม่ใส่พื้นหลัง |
| `opacity` | `0.0 – 1.0` | ความทึบของรูป (1 = ชัดสุด) |

## โครงสร้าง

```
simple_theme/
├── __init__.py      # entry point (web exports + CSS hook + menu)
├── dialog.py        # Settings window (Qt only, logic lives in actions.*)
├── const.py         # ADDON id, paths, image extensions
├── utils.py         # pure helpers (testable without Anki)
├── config_store.py  # read/write config (only module touching Anki config)
├── themes.py        # discovery + import of theme images
├── styling.py       # background CSS generation + injection
├── actions.py       # user actions (apply/restore/add/folder/settings)
├── menu.py          # single Tools-menu entry opening the settings window
├── manifest.json    # ชื่อ/เวอร์ชัน addon
├── config.json      # ค่า default (theme ว่าง + opacity 1.0)
├── config.md        # คำอธิบายหน้า config ใน Anki
├── themes/          # รูปพื้นหลัง (ไฟล์ละ 1 ธีม, ไม่ commit รูปส่วนตัว)
├── tests/           # pytest, ไม่ต้องลง Anki (stub aqt ใน conftest)
├── typings/         # stub ของ aqt ให้ editor (ไม่ต้องลง Anki)
├── README.md        # ไฟล์นี้
├── LICENSE          # MIT
└── .gitignore
```

## หลักการทำงาน

1. `setWebExports("simple_theme", r"themes/.*")` ให้ Anki เสิร์ฟรูปผ่าน `/_addons/simple_theme/themes/<ชื่อไฟล์>`
2. `gui_hooks.webview_will_set_content` ฉีด CSS `body::before { background-image: ... }` ลงทุกหน้า (Deck list / Overview / Reviewer / Congrats)
3. ใช้ `z-index: -99` + `pointer-events: none` เลยไม่บังปุ่ม ไม่พัง layout
4. เปลี่ยนธีม = เขียน `config.json` + `moveToState("deckBrowser")` วาดใหม่ทันที

## Dev

```bash
python3 -m py_compile const.py utils.py config_store.py themes.py styling.py actions.py menu.py
python3 -m pytest tests/ -q   # unit tests, no Anki install needed (aqt is stubbed)
```

แก้โค้ดแล้วรีสตาร์ท Anki ทุกครั้ง (Anki โหลด addon แค่ตอนเปิด)

### Editor setup (no Anki needed)

`from aqt import ...` จะขึ้น warning ใน editor เพราะ `aqt` มีแค่ในตัว Anki
repo นี้เลยมี stub ไว้ที่ `typings/aqt/*.pyi` + `pyrightconfig.json` —
เปิดโฟลเดอร์นี้ใน VS Code แล้ว warning จะหายโดยไม่ต้องลง Anki
ถ้าใช้ Anki API ตัวใหม่ที่ยังไม่มีใน stub ให้เพิ่มลง `.pyi` ก่อนใช้

## License

MIT — ดู [LICENSE](LICENSE)
