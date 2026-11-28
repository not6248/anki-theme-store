# Theme Store

> [English](README.md) | **ภาษาไทย**

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/A8T22BBACQ)

ระบบธีมพื้นหลังสำหรับ Anki — เลือกรูปพื้นหลังจากเมนู เพิ่มรูปใหม่ได้ เปลี่ยนใจก็ Restore กลับค่าเริ่มต้นได้ในคลิกเดียว

> เก็บรูปไว้ใน `user_files/library/<theme-id>/bg/` ไฟล์ละ 1 ธีม ไม่แก้ card template (CSS เสริมฉีดเข้า webview อย่างเดียว เช่น หน้า reviewer) ลบ addon แล้วกลับปกติทันที

## วิธีติดตั้ง (dev / sandbox)

```bash
# โคลนแล้วลิงก์เข้า sandbox
git clone https://github.com/not6248/anki-theme-store.git theme_store
ln -s "$PWD/theme_store" ~/anki-sandbox/data/addons21/theme_store
# หรือ copy ทั้งโฟลเดอร์ไปวางที่ ~/anki-sandbox/data/addons21/theme_store
```

แล้วรีสตาร์ท Anki (`~/anki-sandbox/run.sh`)

## วิธีใช้

`Tools > Theme Store...` เปิดหน้าต่างแยกทันที (ไม่มีเมนูย่อยแล้ว) — หน้าต่างหลักปรับขนาดได้ทั้งกว้าง/สูง; dialog ย่อย (Rename / Delete / เลือกไฟล์) เป็นของหน้าต่างนี้ จึงคลิกหน้าต่างหลักเพื่อเด้งมาบังไม่ได้:

**หน้า Library (นอก)** — แถบบนมีช่อง search (ปุ่ม `Clear` ล้าง) + ปุ่ม `+ Add` / `Import...` / `Export...`; การ์ด theme เรียงเป็นกริดด้านซ้าย (ป้าย `Active` = theme ที่ใช้อยู่, `No background` = ยังไม่มีรูป): **คลิก = เลือกเฉยๆ** (เปิดปุ่มของ theme นั้น) ยังไม่ทำอะไรทั้งนั้น, ดับเบิลคลิก/`Customize...` ถึงเข้าหน้าใน:
- แถบขวา: พรีวิวใหญ่ + ชื่อ theme ที่เลือก แล้วปุ่ม `Apply Theme` (ใช้ theme ที่เลือก — ถ้าเลือกการ์ด `Default` ปุ่มนี้จะเปลี่ยนเป็น `Restore Default` = ล้างกลับพื้นหลังปกติ) / `Customize...` / `Rename...` (หรือกด `F2`; หน้าต่างแก้ชื่อล็อกความสูง ปรับได้เฉพาะความกว้าง และจำกัด 60 ตัวอักษร) คู่กับ `Duplicate...` (ถามชื่อก่อน ตั้งต้น `<ชื่อ> copy` — ก็อปเป็นชุดใหม่ ไม่ทับของเดิม, ไม่ auto-apply) / `Open Folder` (เปิดโฟลเดอร์ของ theme นั้น ถ้าเลือก `Default` เปิดโฟลเดอร์ library) / `Delete` ด้านล่าง
- ด้านล่าง: `About` / `Support` / `Close`; ถ้ายังไม่มี theme ของตัวเองจะเห็นข้อความชวนกด `+ Add`
- แชร์ theme เป็นไฟล์ `.atheme` ด้วยปุ่ม `Import...` / `Export...` (ดูหัวข้อ Import / Export)

**หน้า Theme (ใน)** — เปิดมาหน้านี้ก่อนถ้ามี theme ใช้อยู่, ปุ่ม `‹ Themes` กลับออกไป:
- แถบบนโชว์ชื่อ theme (ยาวเกิน 240px จะถูกตัดด้วย `…` ไม่ดันปุ่ม — เอาเมาส์ชี้เพื่อดูชื่อเต็ม; ชื่อที่บันทึกจำกัด 60 ตัวอักษร), สถานะ `● Active` (กำลังใช้) หรือ `○ Preview` (แค่ดูอยู่) + ปุ่ม **`Apply Theme`** — กดแล้วถึงจะเปลี่ยนจริง
- เมนูซ้ายสลับ section — `Background` / `Top toolbar` / `Bottom toolbar` / `Gear icon` / `CSS` — มีจุดสถานะกำกับ (ตั้งค่า/เปิดใช้แล้ว = สีสว่าง, ยังไม่ตั้ง = สีเทา; จุดของ CSS โผล่เมื่อมี custom แล้วเท่านั้น); ปุ่มเมนูขนาดคงที่ กดแล้วไม่ขยับ/ไม่มีกรอบเพิ่ม
- แต่ละ section เป็นการ์ดสไตล์ Anki ใบเดียว: พรีวิวจตุรัสซ้าย + checkbox `Enable ...` และปุ่ม `[Set... | Clear]` ขวา; การ์ด `Background` มีเพิ่มคือสไลเดอร์คู่ `Opacity` / `Blur` พร้อมช่องตัวเลข (ปรับได้เฉพาะตอน background เปิดใช้อยู่ เลื่อนแล้วเห็นทันที บันทึกหลังหยุด 250ms; Blur ใช้ `filter: blur()` 0–20px) กับ dropdown `Fit` (`cover`/`contain`/`fill` = `background-size`) และ `Show on` (ทั้งจอ = พื้นหลังทุก webview, แค่จอกลาง = main view อย่างเดียว แถบที่ไม่มีรูปของตัวเองจะเรียบ); หน้า toolbar มีรูปประจำแถบเหมือนเดิม (แต่ละแถบมีรูปเองได้ รูปนั้นชนะเสมอ ไม่ตั้ง = ใช้ background หลักเมื่อโชว์ทั้งจอ); ปิด Enable = ซ่อนไว้แต่ไฟล์ยังอยู่, Clear = ลบไฟล์ทิ้ง
- การ์ดหน้า Library โชว์รูปย่อ (cover > background) ช่วยแยก theme ที่ชื่อเป็น id; การ์ดที่เลือกมีแค่ขอบ highlight บางๆ (ขนาดไม่เปลี่ยน)
- section `CSS`: ติ๊ก `Enable custom CSS`, ลิสต์ไฟล์ครบ 7 หน้าของ Anki (✓ = มี custom แล้ว), `Edit...` เปิด editor ในตัว, `Delete` (ถามยืนยันก่อนลบ), `Open Folder`, `Reset` (คืนไฟล์ที่เลือกเป็น template เดิม)
- หน้าตาทั้งหมดอิงธีมของแอป Anki (ขาว/ดำ): หน้าต่าง ปุ่ม และช่องกรอกใช้ของระบบ, เส้น/การ์ดใช้สีเส้นจางกับสีพื้นยกของ Anki เอง สลับธีม Anki แล้วเปิดหน้าต่างใหม่ก็ได้สีถูกโดยไม่ต้องรีสตาร์ท

## Import / Export (ไฟล์ `.atheme`)

ไฟล์ก้อนเดียวจบ: `theme.json` + รูป/asset ทั้งหมดของ theme นั้น

- **Export** — เลือก theme ในลิสต์แล้วกด `Export...` เลือกที่เซฟ (default `~/<theme-id>.atheme`)
- **Import** — กด `Import...` เลือกไฟล์ คน import ได้ของครบเหมือนต้นฉบับ
- นำเข้าแล้ว**เปิดใช้ theme นั้นให้ทันที** พร้อมกล่องสรุปว่าได้อะไรมาบ้าง
- กติกา: ไม่เขียนทับของเดิม (ซ้ำแบบไฟล์เหมือนกัน = ข้าม, เนื้อต่าง = ลงเป็นตัวใหม่), ไฟล์เสีย/พาธอันตรายโดนข้ามเป็นรายตัวไม่ล้มทั้งก้อน, ของจากเวอร์ชันใหม่กว่าอ่านเท่าที่เข้าใจแล้วรายงานส่วนที่ข้าม

ตั้งค่าละเอียด (ความทึบตั้งต้นของ theme ที่สร้างใหม่) ที่ `Tools > Add-ons > Theme Store > Config`:

```json
{
  "active_theme": "",
  "opacity": 1.0
}
```

| key | ค่า | หมายถึง |
| --- | --- | --- |
| `active_theme` | id ของ theme ใน `user_files/library/` หรือ `""` | `""` = ไม่ใส่พื้นหลัง |
| `opacity` | `0.0 – 1.0` | ความทึบตั้งต้นของ theme ที่สร้างใหม่ |

## โครงสร้าง

```
theme_store/
├── *.py             # code only — never writes outside user_files/ (except Anki's own config)
│   ├── __init__.py     # entry point (migrate -> web exports -> CSS hook -> menu)
│   ├── const.py        # ADDON id, paths, category slots
│   ├── library.py      # Theme Store model: packages, active theme, migrate, trash
│   ├── bundle.py       # .atheme export / import bundles
│   ├── styling.py      # background CSS generation + injection
│   ├── actions.py      # user actions (apply/restore/add/delete/folder/settings)
│   ├── dialog.py       # shim re-export (real code in dialog_* below)
│   ├── dialog_consts.py  # UI sizes/pages/spacing (no Qt)
│   ├── dialog_qss.py     # QSS/style helpers (Anki theme colors)
│   ├── dialog_widgets.py # small dialogs + preview/thumb helpers
│   ├── dialog_main.py    # SettingsDialog (library/detail pages)
│   ├── menu.py         # single Tools-menu entry opening the settings window
│   ├── config_store.py # read/write Anki config (active_theme id + defaults)
│   └── utils.py        # pure helpers (clamp, unique names, atomic write, path checks)
├── icons/              # bundled UI icons (e.g. Ko-fi symbol)
├── user_files/        # USER DATA, gitignored — survives add-on updates:
│   ├── library/        #   one folder per theme:
│   │   └── <theme-id>/ #     theme.json + bg/ + gear/ + css/ + preview/
│   └── .trash/         #   deleted themes rest here (recoverable)
├── themes/             # legacy v0.1 loose images, auto-migrated once
├── tests/              # pytest, no Anki install needed (aqt stubbed in conftest)
├── typings/            # aqt stubs for the editor (no Anki needed)
├── manifest.json / config.json / config.md
├── README.md / README.th.md / CHANGELOG.md / LICENSE
└── .gitignore / pyrightconfig.json
```

Storage rules: assets are referenced by **filename only** — the folder is
fixed by the slot (`background` -> `bg/`, `gear` -> `gear/`, ...), so a
manifest can never point outside its theme. Unknown asset/setting keys are
preserved, never dropped. Deletes move to `.trash/` instead of unlinking.

## หลักการทำงาน

1. `setWebExports("theme_store", r"user_files/library/.*")` ให้ Anki เสิร์ฟไฟล์ธีมผ่าน `/_addons/theme_store/user_files/library/<id>/bg/<ไฟล์>` (เก็บใต้ `user_files/` ธีมผู้ใช้จึงไม่หายตอนอัปเดต addon)
2. `gui_hooks.webview_will_set_content` ฉีด CSS `body::before { background-image: ... }` ลงทุกหน้า (Deck list / Overview / Reviewer / Congrats)
3. ใช้ `z-index: -99` + `pointer-events: none` เลยไม่บังปุ่ม ไม่พัง layout
4. เปลี่ยนธีม = เขียน `active_theme` แล้ววาดใหม่ทันที (อยู่หน้า overview/review ให้รีเฟรชหน้านั้น ไม่เด้งกลับ deck list)

## Dev

```bash
python3 -m py_compile const.py utils.py config_store.py library.py bundle.py styling.py actions.py menu.py dialog.py dialog_consts.py dialog_qss.py dialog_widgets.py dialog_main.py
python3 -m pytest tests/ -q   # unit tests, no Anki install needed (aqt is stubbed)
```
เช็กลิสต์ UI ตัวจริง (Anki จริง, fake Qt จับ layout ไม่ได้): `MANUAL_TEST.md`

แก้โค้ดแล้วรีสตาร์ท Anki ทุกครั้ง (Anki โหลด addon แค่ตอนเปิด)

### Editor setup (no Anki needed)

`from aqt import ...` จะขึ้น warning ใน editor เพราะ `aqt` มีแค่ในตัว Anki
repo นี้เลยมี stub ไว้ที่ `typings/aqt/*.pyi` + `pyrightconfig.json` —
เปิดโฟลเดอร์นี้ใน VS Code แล้ว warning จะหายโดยไม่ต้องลง Anki
ถ้าใช้ Anki API ตัวใหม่ที่ยังไม่มีใน stub ให้เพิ่มลง `.pyi` ก่อนใช้

## License

MIT — ดู [LICENSE](LICENSE)

## Support

footer ทุกหน้ามีปุ่ม `About` กับ `Support` (ไอคอนถ้วย Ko-fi) กดเปิดกล่อง About (เวอร์ชัน, ปุ่ม Support ลิงก์ไป https://ko-fi.com/A8T22BBACQ, เครดิต) ไม่ผูก donate กับฟีเจอร์ใดๆ
