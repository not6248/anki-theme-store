# Changelog

## Unreleased
- Changed: ดับเบิลคลิกเปิด theme ด้วยปุ่มซ้ายเท่านั้น (ปุ่มอื่นแค่เลือก), ปุ่ม `Delete` บนคีย์บอร์ดลบ theme ที่เลือกเหมือนปุ่ม Delete, ช่องไฟ sidebar ห้องสมุดเท่ากันทุกปุ่ม
- Fixed: กด ESC ปิดหน้าต่างเหมือนปุ่ม Close / `X` (flush ค่าที่ค้างเหมือนกันทุกทางปิด)
- Fixed: หน้า section เป็น `QWidget` แทน `QDialog` ที่ซ้อนกัน — เดิม ESC ไปตกที่ dialog ตัวในสุด ทำให้ซ่อนแค่หน้านั้นแล้วจอว่าง (refresh ไม่ซ่อม ต้องรีสตาร์ท) ตอนนี้ ESC ปิดทั้งหน้าต่าง
- Changed: `Import...` ติดตั้งโดยไม่เปิดใช้ theme นั้น — ดูตัวอย่างก่อนแล้วค่อยกด `Apply` (กติกาเดียวกับหน้า detail: ไม่อะไรใช้จนกว่าจะกด Apply)

## 0.7.2
- Fixed: กัน `theme.json` เสีย (`id`/`name` ผิด type กลับไปใช้ชื่อโฟลเดอร์ ไม่ล้มทั้งลิสต์), import เข้มเท่าโหลด (slot ไม่ใช่ bare filename ปัดตกตั้งแต่ import ไม่หายล่องหลังรีสตาร์ท), `background_path`/`slot_rel` ใช้เกณฑ์เดียวกับ `asset_path` + URL กัน `/` ใน id, เขียน effect ข้าม area ไม่ล้มเมื่อ `areas` เพี้ยน
- Changed: `get_active` จำค่าตาม id+mtime (วาดทุกหน้าไม่ต้องอ่านไฟล์ใหม่), ไอคอนห้องสมุด cache ตาม path+mtime (ล้างตัวที่ลบแล้ว), import สตรีมลง temp ทีละ chunk (peak เหลือไฟล์เดียว ไม่ใช่ทั้ง bundle), `clone` ข้าม symlink/hidden เหมือน export
- Moved (NOTES f1/f3): `addon_version` ไป `const.py` (`dialog_widgets` เลิกพึ่ง `bundle`), รวมทางเข้า `theme_manager` เป็น `_theme_manager()` ตัวเดียวใน `dialog_qss.py`

## 0.7.1
- หมายเหตุ: UI หลังแยก dialog ยังไม่ได้ทดสอบบน Anki จริง
- Fixed: กัน config ผิด type (`active_theme` ไม่ใช่ string ไม่ล้ม), export ชน directory แจ้งเตือนแทน crash, save CSS ล้มแจ้งเตือน (ไม่เงียบ), กัน traversal `theme_id`, bundle ข้าม symlink + กัน header ปลอมด้วยขนาดหลังแกะจริง, รับเฉพาะไฟล์รูปใน image slot, เขียนไฟล์แบบ atomic (tmp+replace), clone ล้มล้างโฟลเดอร์ครึ่งก้อน, ไม่ redraw เมื่อ slot ไม่รู้จัก, `moveToState` กันพัง, slot mapping ชัดเจน (`ValueError` แทน `AttributeError`)
- Changed (refactor: แยก dialog เป็นโมดูลย่อย, ลดโค้ดซ้ำ):
  - แยก `dialog.py` เป็น `dialog_consts/qss/widgets/main` + shim re-export (verbatim move ทีละไฟล์), แตกฟังก์ชันยาวทุกตัวให้ไม่เกิน 50 บรรทัด, รวมศูนย์เช็ก path ใน `utils` (`is_safe_filename/is_safe_rel`), จำกัด `except` เฉพาะที่ต้องใช้กับ fake/Anki
  - `README` ตรงโครงไฟล์ใหม่ + เตือน legacy `theme` + ชี้แจง CSS webview
  - รวมศูนย์รายการ `IMAGE_SLOTS` และ `KNOWN_SETTINGS` จาก `SLOT_DIRS`/`DEFAULT_SETTINGS` ใน `library.py` จุดเดียว — แก้ปัญหาที่ `bundle.py` เคยรายงาน `blur`, `background_fit`, `background_areas`, `toolbar_enabled`, `toolbar_bottom_enabled`, `areas` ว่าไม่รู้จักตอน import และตรวจไฟล์/ชื่อไฟล์ของทุก image slot (`toolbar`, `toolbar_bottom` ฯลฯ) ครบทั้งตอนโหลดและ import
  - ลดความซ้ำซ้อนใน `dialog.py` (รวมการผูก signal ของ image slot เข้า `_build_image_section`, แยก helper สร้าง slider+spin / dropdown / debounce timer / slot preview / elided label / name prompt / Anki color token), `library.py`, `styling.py` (ส่ง `theme` ให้ `build_gear_css` ไม่ต้องอ่านดิสก์ซ้ำใน `inject_css`), และ `actions.py`
  - อัปเดต `typings/` ให้ครบตาม API ของ Qt และ `aqt.theme` ที่ใช้งานจริง และลบโค้ด fake ที่ประกาศซ้ำใน `tests/test_dialog.py`

## 0.7.0
- UI ใหม่ทั้งหน้าต่าง: หน้า Library เป็นแถบบน (search + Clear + Add + Import + Export) + กริดการ์ด theme (ป้าย `Active`, ช่อง `No background`) + แถบขวา (พรีวิวใหญ่ ชื่อ theme, Apply/Customize/Rename/Duplicate/Open Folder/Delete); หน้า Detail เป็น header (‹ Themes + ชื่อ + Active/Preview + Apply) + เมนูซ้าย 5 section (Background/Top toolbar/Bottom toolbar/Gear icon/CSS มีจุดสถานะ) + การ์ดตั้งค่าทีละ section — ฟีเจอร์ Top/Bottom toolbar เท่าเดิม
- UI อิงธีมของแอป Anki (ขาว/ดำ): เลิกบังคับพื้นหลังเข้มเอง ใช้ปุ่ม/หน้าต่างของระบบ เส้นกับการ์ดใช้สี `BORDER_SUBTLE`/`CANVAS_ELEVATED` ของ Anki ผ่าน `theme_manager` (มี fallback เป็น palette ของระบบ) สลับธีม Anki แล้วเปิดหน้าต่างใหม่สีตามโดยไม่ต้องรีสตาร์ท
- ปุ่มเมนูซ้ายล็อกขนาด + ปัก pseudo-state ครบ (`hover/pressed/focus/default/checked`) กันกฎ global ของ Anki มาดัน layout ตอนกด, ปิด auto-default (กดแล้วไม่มีกรอบ default โผล่), จุดสถานะใช้สีขาวบนปุ่มที่เลือก (ธีมขาวตกกลับเป็นสี highlight)
- Library: การ์ดที่เลือกเหลือแค่ขอบ highlight 1px + tint พื้น (`alternate-base`) ไม่ขยายกรอบแล้ว; gap ระหว่างการ์ด = 8px เท่า gap ปุ่ม; sidebar กว้างขึ้นให้ `Rename...`/`Duplicate...` แถวคู่ไม่ตัดข้อความ
- Images: section รูปของ `Top toolbar` / `Bottom toolbar` แยกหน้ากัน (Set/Clear + Enable รายแถบ, ใช้ได้เสมอไม่ผูกกับ `Show on`); ไม่ตั้งรูปเอง = ใช้รูป background หลักเมื่อ `Show on = All areas` (ถ้า `Main area only` แถบนั้นเรียบ), ปิด Enable = ซ่อนแถบนั้น
- โครง per-area: แต่ละ area มีค่า opacity/blur/fit ของตัวเองได้ (ยังไม่มี UI แยก) — ไม่ตั้งไว้จะสืบทอดจาก main อัตโนมัติ เพิ่ม area ใหม่ = เพิ่มใน `const` จุดเดียว
- Images: `Show on` เลือก `All areas` (ทั้ง 3 จอ บน/กลาง/ล่าง) หรือ `Main area only` (แค่จอกลาง toolbar เรียบ) — แก้แถบยืดบนล่างเพราะแต่ละ webview คำนวณ cover ของตัวเอง; default กลางอย่างเดียว ต่อ theme (`background_areas`); จับ toolbar จากชื่อ stylesheet จริงของ Anki (`toolbar.css`/`toolbar-bottom.css`) ไม่ใช่แค่ context object; `Fit`/`Show on` วางคู่กันซ้ายขวา; แถบที่มีรูปของตัวเองใช้รูปนั้นเสมอแม้ `Show on = Main area only`
- Images: ปรับ Blur พื้นหลัง (`filter: blur()` 0–20px, slider+spin แบบเดียวกับ Opacity บันทึกหลังหยุด 250ms) + เลือก Fit `cover`/`contain`/`fill` (dropdown `background-size`); เก็บใน theme.json ต่อ theme (`blur`, `background_fit`) ค่าไม่รู้จักย้อนกลับเป็น default
- Refactor (no behavior change): image-slot sections (Background/Gear) share one builder + slot dispatch — Cover plugs in the same way; both footers share one builder
- Library: `Open Folder` เปิดโฟลเดอร์ของ theme ที่เลือก (การ์ด `Default` เปิดโฟลเดอร์ library เหมือนเดิม)
- Library: แถบบนรวม search + `Clear` / `+ Add` / `Import...` / `Export...` ไว้แถวเดียว (ปุ่ม `+ Add` ชื่อสั้นลงจาก `Add Theme...`)
- Library: `Duplicate...` เติม `...` ให้ครบตาม convention (ปุ่มที่เปิด dialog ต่อต้องมี …)
- Library: กด `F2` เปิดหน้าต่าง Rename ของ theme ที่เลือก (เหมือนปุ่ม `Rename...`)
- Library: ช่อง Search กรองรายชื่อตามชื่อ/id แบบ LIKE (ไม่สนตัวพิมพ์เล็กใหญ่) + ปุ่ม Clear; การ์ดที่ถูกซ่อนแล้ว selection ขยับไปใบที่เห็น ถ้าไม่เหลือเลยปุ่ม action ดับ
- About: footer ทั้งสองหน้ามีปุ่ม `About` + `Support` (ไอคอนถ้วย Ko-fi official) เปิดกล่อง About; ปุ่ม Support เปิด https://ko-fi.com/A8T22BBACQ ในเบราว์เซอร์; ไม่ผูก donate กับฟีเจอร์
- About: จัดกลางสไตล์ About box มาตรฐาน (ไอคอน 64px + ชื่อใหญ่ + เวอร์ชัน + คำอธิบาย + ปุ่ม Support + เครดิต + ลิงก์ repo) ขนาดตายตัว (`ABOUT_WIDTH` กว้างคงที่ สูงตามเนื้อหา) ปรับขนาดเองไม่ได้
- CSS editor: กด `Edit...` แล้วกด `Cancel` จะไม่สร้างไฟล์ `.css` ทิ้งไว้แล้ว (สร้างไฟล์และขึ้น `✓` เฉพาะตอนกด `Save` และวาดหน้าจอใหม่ทันที)
- ถังขยะ `.trash/` ล้างของเกิน 30 วันอัตโนมัติตอนเปิด Anki (และประทับเวลา `mtime` ตอนลบจริง ทำให้ธีมเก่าที่เพิ่งลบไม่ถูกล้างทันที)
- Import & Load: ตรวจชนิดข้อมูลของทุก slot (`background`, `gear`, `cover`, `css`) อย่างเข้มงวดทั้งตอน import และตอนโหลด `theme.json`
- ปุ่ม `+ Add` ใช้ dialog เดียวกับ Rename/Duplicate (ล็อกความสูง + จำกัด 60 ตัวอักษร)
- แก้ redraw: อยู่หน้า overview/review ให้รีเฟรชหน้านั้น (ไม่เด้งกลับ deck list แล้ว)
- ข้อมูลผู้ใช้ย้ายเข้า `user_files/` (รอดตอนอัปเดต addon): `user_files/library/`, `.trash/` และ URL `/_addons/.../user_files/library/...`; ย้ายของเดิมให้อัตโนมัติ
- เลขเวอร์ชัน (ข้อ 4): footer dialog โชว์แค่ `vX.Y.Z`, export เขียน `created_by` ครบทุกระดับ, theme.json มี `version` ของตัวเอง — import เจอเวอร์ชันใหม่กว่าเตือนแล้วลงแยกก๊อป (ไม่ทับของเดิมเสมอ แม้เจอโฟลเดอร์ชื่อซ้ำค้างอยู่)
- Library: theme ที่ใช้อยู่มีป้าย `Active` บนการ์ด (วาดใน icon เดียวกับรูปย่อ)
- Duplicate: เปิดช่องตั้งชื่อก่อนก็อป (ตั้งต้น `<ชื่อเดิม> copy`) แทนก็อปเงียบๆ
- Section รูป (Background/Gear/Top toolbar/Bottom toolbar) ใช้ layout เดียวกัน — พรีวิวจตุรัสซ้าย + Enable checkbox และปุ่ม `[Set... | Clear]` ขวา; ปิด Enable เก็บไฟล์ไว้แต่ไม่แสดงผล (Opacity/Blur ใช้ได้เฉพาะตอนเปิด), Clear ถามยืนยันก่อนลบไฟล์ทิ้ง; เลือกรูปใหม่ = กลับมา Enable ให้เอง
- Gear: ยกเลิก `filter: invert` ของ Anki ใน night mode ไอคอนที่ใส่จะไม่โดนกลับสีแล้ว; ไอคอนสว่างเต็มที่ (`opacity: 1` ทับค่า `.5` ของ Anki ที่ลดแสง gear ทุกอัน)
- Library: กด ‹ Themes กลับจาก Detail แล้ว focus ค้างที่ theme เดิม (ไม่ใช่เด้งไปตัว active)
- Library: กริดการ์ดขนาดคงที่ (`setUniformItemSizes` + `setGridSize` + ปัก pseudo-state กันขยับ) + รูปย่อครอปกลางเป็นจตุรัส 112px ไม่ยืดตามรูป (cover > background); การ์ด placeholder เมื่อไม่มีรูป
- Gear icon ต่อ theme: `Set Gear...`/`Clear` + preview ใน section Gear, ฉีด `img.gears { content: url(...) }` เมื่อ theme นั้น active; เก็บแบบ filename-only ใน `gear/`
- Import: รองรับ theme ไม่มี background (gear-only / CSS-only), เช็คว่าไฟล์ `gear`/`cover` ที่ประกาศต้องอยู่ใน bundle; `css_enabled` ถือเป็น setting ที่รู้จักแล้ว
- Import: เทียบซ้ำทั้งแพ็กเกจ + settings (รูปพื้นหลังเหมือนกันแต่ CSS/gear/opacity ต่าง = ลงก๊อปใหม่ ไม่ข้าม)
- หน้าต่าง Rename: ใช้ dialog ของ addon (ไม่ใช่ getText ของ Anki) — ล็อกความสูง ปรับได้เฉพาะความกว้าง, จำกัดชื่อ 60 ตัวอักษรในช่องกรอก, และเป็น modal ของหน้าต่าง Theme Store (คลิกข้างหลังมาบังไม่ได้)
- dialog ย่อยทุกตัว (Delete / Apply / เลือกไฟล์ ฯลฯ) ถูก parent กับหน้าต่าง Theme Store ทำให้โฟกัสกลับมาที่เดิมและไม่ถูกหน้าต่างหลักบัง
- จำกัดชื่อ theme ที่บันทึกไว้ 60 ตัวอักษร; ชื่อยาวใน header ถูก elide และข้อความยืนยัน (Delete/Apply/Export) ถูกย่อด้วย `…` ไม่ทำกล่องข้อความกว้างเกินจอ
- หน้า Theme: ชื่อ theme ยาวถูกตัดด้วย `…` (hover ดูชื่อเต็ม) และจำกัดความกว้างไม่ให้ดันปุ่ม/ขยายหน้าต่าง
- หน้าต่างสูง: คอนโทรลในแต่ละ section ชิดบนและเว้นที่ว่างด้านล่างแทนการกระจายช่องว่างระหว่าง widget
- Slider ความทึบ: คลิกตรงตำแหน่งไหนบนหลอดแล้วหัวเลื่อนไปจุดนั้นทันที (ลากต่อได้ปกติ), บันทึก/วาดใหม่หลังหยุดปรับ 250ms (ตัวเลขยังอัปเดตสด)
- จัด spacing ทั้งหน้าต่างเป็นระบบเดียว: padding 12px, ระยะระหว่าง widget 8px, ปุ่มสูงเท่ากัน 30px — หัวข้อกับปุ่มตรงแนวเดียวกัน และหน้า Detail ใช้ค่าเดียวกัน
- ยุบ `Restore Default` เข้าปุ่มหลัก: เลือกการ์ด `Default` แล้วปุ่มเปลี่ยนชื่อเป็น `Restore Default` (ไม่มีปุ่มแยกแล้ว)
- Empty state: ยังไม่มี theme ของตัวเอง -> แสดงข้อความชวนกด `+ Add`
- Library: ปุ่ม `Duplicate...` เปิดช่องตั้งชื่อก่อน (ตั้งต้น `<ชื่อเดิม> copy`) แล้วก็อป theme ที่เลือกทั้งโฟลเดอร์ (bg/css/slot อื่น) เป็น id ใหม่, ไม่ทับของเดิมและไม่ auto-apply
- Library: กด `Apply` ที่การ์ด `Default` = ล้างกลับพื้นหลังปกติ (เท่ากับ `Restore Default`); ปุ่มดับเมื่ออยู่ Default อยู่แล้ว
- `Set Background...`: ไฟล์ >15MB โชว์คำเตือน (เก็บ original ไม่ย่อ/ไม่แปลง)

## 0.4.0 — custom CSS per Anki page + view-before-apply

- Theme is a package: `library/<id>/` with `theme.json` + categorized
  asset folders (`bg/`, `gear/`, `css/`, `preview/`); assets referenced
  by filename only, unknown keys preserved (forward compat)
- View-before-apply: clicking selects only; detail page shows
  `● Active` / `○ Preview`; nothing applies until Apply is pressed
- Add Theme creates an empty package (name prompt); background is
  picked inside the detail page (old file cleaned up on replace)
- Library list marks the active theme with `●`; Apply button on the list
- Rename button (display name only, id stays stable); per-file CSS
  Delete button with confirmation
- Settings window rebuilt: outer Library page + inner detail page
  (Background tab + CSS tab with Edit / Open Folder / Reset per file)
- Theme CSS files (`css/*.css`) injected after matching stock Anki CSS
  (webview, deckbrowser, overview, reviewer, reviewer-bottom,
  toolbar, toolbar-bottom)

## 0.3.1 — renamed to Theme Store

- Package id `simple_theme` -> `theme_store`, display name -> "Theme Store"
- Bundle extension `.simpletheme` -> `.atheme` (still a zip inside)
- Bundle format id -> `theme-store-bundle` (v1, no migration needed)
- Note: Anki keys addon config by folder name, so the active theme
  resets once after this rename — just pick your theme again

## 0.3.0 — import / export bundles

- Share a theme as one `.atheme` file (zip: manifest + assets)
- Export selected theme / import with a result summary; imported theme activates immediately
- Non-destructive import: identical content skips as duplicate, new content installs under a fresh id
- Forward compat: unknown fields preserved + reported; newer bundles import best-effort with warnings
- Safety: sha256 per file, zip-bomb guards, path-traversal rejection
- `bundle.py` fully covered by `tests/test_bundle.py`

## 0.2.0 — Theme Store model

- Themes are now **packages**: `library/<id>/` with `theme.json` + categorized
  asset folders (`bg/`, `gear/`, `css/`, `preview/`)
- Assets referenced by **filename only** — the slot fixes the folder, so a
  manifest can never point outside its theme
- Per-theme settings (opacity) stored in each `theme.json`
- Deletes move to `.trash/` (recoverable) instead of unlinking
- Legacy flat `themes/*.png` auto-migrated once on startup
- Unknown asset/setting keys are preserved, never dropped (forward compat)

## 0.1.0 — first commit

- Simple theme system: set background image, restore default
- Standalone settings window (live preview + opacity slider)
- Direct `Tools > Theme Store...` menu entry (no submenu)
- pytest suite (aqt stubbed) + pyright-clean via vendored stubs
