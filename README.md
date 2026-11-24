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
- ปุ่ม `Export...` / `Import...` แถวล่าง — แชร์ theme เป็นไฟล์ `.simpletheme` (ดูหัวข้อ Import / Export)

## Import / Export (ไฟล์ `.simpletheme`)

ไฟล์ก้อนเดียวจบ: `theme.json` + รูป/asset ทั้งหมดของ theme นั้น

- **Export** — เลือก theme ในลิสต์แล้วกด `Export...` เลือกที่เซฟ (default `~/<theme-id>.simpletheme`)
- **Import** — กด `Import...` เลือกไฟล์ คน import ได้ของครบเหมือนต้นฉบับ
- นำเข้าแล้ว**เปิดใช้ theme นั้นให้ทันที** พร้อมกล่องสรุปว่าได้อะไรมาบ้าง
- กติกา: ไม่เขียนทับของเดิม (ซ้ำแบบไฟล์เหมือนกัน = ข้าม, เนื้อต่าง = ลงเป็นตัวใหม่), ไฟล์เสีย/พาธอันตรายโดนข้ามเป็นรายตัวไม่ล้มทั้งก้อน, ของจากเวอร์ชันใหม่กว่าอ่านเท่าที่เข้าใจแล้วรายงานส่วนที่ข้าม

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
├── *.py             # code only — never writes outside library/ (except Anki's own config)
│   ├── __init__.py     # entry point (migrate -> web exports -> CSS hook -> menu)
│   ├── const.py        # ADDON id, paths, category slots
│   ├── library.py      # Theme Store model: packages, active theme, migrate, trash
│   ├── styling.py      # background CSS generation + injection
│   ├── actions.py      # user actions (apply/restore/add/delete/folder/settings)
│   ├── dialog.py       # settings window (Qt only)
│   ├── menu.py         # single Tools-menu entry opening the settings window
│   ├── config_store.py # read/write Anki config (active_theme id + defaults)
│   └── utils.py        # pure helpers (clamp, unique names)
├── library/            # USER DATA, gitignored — one folder per theme:
│   └── <theme-id>/     #   theme.json + bg/ + gear/ + css/ + preview/
├── themes/             # legacy v0.1 loose images, auto-migrated once
├── .trash/             # deleted themes rest here (recoverable), gitignored
├── tests/              # pytest, no Anki install needed (aqt stubbed in conftest)
├── typings/            # aqt stubs for the editor (no Anki needed)
├── manifest.json / config.json / config.md
├── README.md / CHANGELOG.md / LICENSE
└── .gitignore / pyrightconfig.json
```

Storage rules: assets are referenced by **filename only** — the folder is
fixed by the slot (`background` -> `bg/`, `gear` -> `gear/`, ...), so a
manifest can never point outside its theme. Unknown asset/setting keys are
preserved, never dropped. Deletes move to `.trash/` instead of unlinking.

## หลักการทำงาน

1. `setWebExports("simple_theme", r"library/.*")` ให้ Anki เสิร์ฟไฟล์ธีมผ่าน `/_addons/simple_theme/library/<id>/bg/<ไฟล์>`
2. `gui_hooks.webview_will_set_content` ฉีด CSS `body::before { background-image: ... }` ลงทุกหน้า (Deck list / Overview / Reviewer / Congrats)
3. ใช้ `z-index: -99` + `pointer-events: none` เลยไม่บังปุ่ม ไม่พัง layout
4. เปลี่ยนธีม = เขียน `active_theme` + `moveToState("deckBrowser")` วาดใหม่ทันที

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
