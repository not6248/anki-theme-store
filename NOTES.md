# NOTES — ฟีเจอร์อนาคต (ยังไม่ทำ)

> โพยกันลืมเฉยๆ หมายเลขข้อคงเดิมไว้กันอ้างอิงพัง — ดูลำดับทำก่อนหลังที่ "ลำดับแนะนำ" ข้างล่าง

## Known limitation — dialog_main.py 1551 บรรทัด (R1-P1-1, ตั้งใจไม่แยกเพิ่ม)
- UI หลังแยก dialog (4b-4c) ยังไม่ได้ทดสอบบน Anki จริง ทดสอบด้วย fake Qt เท่านั้น
- สถานะ: P1 คงค้าง (หักคะแนน Structure -0.5 ตามรูบริก) ไม่นับว่า converged ด้วยข้อนี้
- เหตุผลที่ไม่แยกเพิ่ม: SettingsDialog คือหน้าต่าง Qt เดียวที่แชร์ state/timer/parent เดียวกันทั้ง 5 section + library (`_detail_id`, `pages/stack`, debounce timers, search filter) แยกคลาสข้ามไฟล์ต้องใช้ mixin หรือ state ข้ามไฟล์ ทำให้ reload order สำหรับ fake Qt เปราะกว่าเดิม (ซ่อมไปแล้วใน 4b) ส่วนที่แยกได้อย่างปลอดภัย (consts/qss/widgets) แยกไปแล้ว ที่เหลือคือ cohesive window logic เดียว
- เงื่อนไขที่จะกลับมาแยก: หลังทดสอบบน Anki จริงผ่าน และมี test ครอบ layout เพิ่ม (ไม่ใช่แค่ fake) จนย้ายชิ้นส่วนโดยไม่เสี่ยง regression

## ลำดับแนะนำ (P0 = ทำก่อน)
- P0 (บั๊ก/กันพัง, เร็ว): 6. Default กด Apply ได้ → 10. เตือนไฟล์ >15MB
- P1 (workflow หลัก): 3. UX/UI ให้สร้าง theme แรกได้เอง → 1. Clone theme
- P2 (theme สวยขึ้น): 9. Thumbnail/ปก → 2. Gear icon
- P3 (ระบบ/แชร์, มี dep): 7. Default Addon (locked) → 8. สร้างให้เลือก Base + Settings → 4. เลขเวอร์ชัน
- P4 (ทีหลังสุด): 5. Donate
- เหตุผล: เก็บงานเล็กตัดรำคาญก่อน (6, 10), แล้วปลดล็อกทางเดินหลัก (3) ก่อนเร่งความเร็ว (1), ของสวย (9, 2) ไว้หลังทางเดินนิ่ง, ของระบบ (7→8, 4) ไว้ตอนจะแชร์จริง, donate หลังสุด

## 1. Clone theme [P1 - ทำแล้ว]
- ทำแล้ว: ปุ่ม `Duplicate` บนหน้า Library เปิดช่องตั้งชื่อก่อน (ตั้งต้น `<ชื่อเดิม> copy`) แล้วค่อยก็อป (`library.clone_theme` + `actions.clone_theme`)
- ก็อปทั้งโฟลเดอร์ (bg/css/preview/slot อนาคต) -> id ใหม่ `<id>-copy`, ชื่อตามที่ตั้ง (ซ้ำโดนเติม `2` ให้)
- ไม่ทับของเดิม, ไม่ auto-apply, เขียน manifest ใหม่เฉพาะ id/name (key แปลกๆ คงไว้)

## 2. Custom gear icon [P2 - ทำแล้ว]
- ทำแล้ว: slot `gear` -> โฟลเดอร์ `gear/` (filename-only เหมือน slot อื่น)
- `library.set_gear/clear_gear` + `gear_path/gear_rel`, dialog มี `Set Gear.../Clear` + preview, active theme ฉีด `img.gears { content: url(...) }` ทับไอคอนหน้า deck list
- Export ห่อ `gear/` ไปด้วย, import รองรับ theme ที่ไม่มี background (gear-only / CSS-only)

## 3. ปรับปรุง UX/UI ให้ใช้ง่ายขึ้น [P1 - ทำแล้ว]
- ทำแล้ว (โครงตาม mockup): หน้า Library = แถบบน (search + Clear + Add + Import + Export) + กริดการ์ด theme ด้านซ้าย (`Active` badge / `No background` placeholder, คลิก = เลือกเฉยๆ, ดับเบิลคลิก/Customize เข้าหน้าใน) + แถบขวา (พรีวิวใหญ่ + ชื่อ + Apply/Customize/Rename+Duplicate/Open Folder/Delete); หน้า Detail = header (‹ Themes + ชื่อ elide + Active/Preview + Apply) + เมนูซ้าย 5 section (Background/Top toolbar/Bottom toolbar/Gear icon/CSS มีจุดสถานะน้ำเงิน/เทา) + การ์ดตั้งค่าทีละ section (ฟีเจอร์ Top/Bottom เท่าเดิม)
- ทำแล้ว: หน้าตาอิงธีมแอป Anki (เลิกบังคับ dark skin) — หน้าต่าง/ปุ่ม/input ของระบบ, เส้น + การ์ดใช้สี Anki เอง (`BORDER_SUBTLE` + `CANVAS_ELEVATED` ผ่าน `theme_manager.var`, fallback palette, resolve ใหม่ทุกครั้งที่เปิด) — ปุ่มเมนูซ้ายล็อกขนาด 34px + ปัก pseudo-state ครบทุกตัว + ปิด auto-default กันกฎ global ของ Anki มาดันปุ่มตอนกด, จุดสถานะขาวบนปุ่มที่เลือก (ธีมขาวตกกลับ highlight), การ์ดที่เลือกเหลือขอบ highlight 1px + tint ไม่ขยายกรอบ, gap การ์ด 8px เท่า gap ปุ่ม
- ปุ่มหลักตัวเดียว: `Apply Theme` เปลี่ยนเป็น `Restore Default` อัตโนมัติเมื่อเลือกแถว Default (ปุ่ม Restore แยกถูกเอาออกแล้ว)
- `Close` มุมขวาล่าง, empty state ชวนกด `+ Add` เมื่อยังไม่มี theme ของตัวเอง
- Rename ใช้ dialog ของ addon: ล็อกความสูง ปรับได้เฉพาะความกว้าง, จำกัดชื่อ 60 ตัวอักษร, เป็น modal ของหน้าต่าง Theme Store
- ชื่อ theme ถูกจำกัด 60 ตัวอักษรทั้งตอนสร้าง/rename/clone/import; ข้อความยืนยันถูกย่อด้วย `…`
- เกณฑ์ผ่าน: คนไม่เคยใช้ เปิดมาแล้วสร้าง theme แรกได้โดยไม่อ่าน README (รอทดสอบจริงใน Anki)

## 4. เลขเวอร์ชัน [P3 - ทำแล้ว]
- ทำแล้ว: footer ของ dialog โชว์แค่เลขเวอร์ชัน addon (`v0.7.0`) ทั้งหน้า Library และ Detail
- `created_by` = ลายเซ็นว่า theme/bundle นี้มาจาก addon เวอร์ชันไหน — export เขียนทั้งหัว manifest ใหญ่และราย theme (`theme.created_by or theme-store <ปัจจุบัน>`), import เก็บค่าต่อลง theme.json
- theme.json มี `version` ของตัว theme เอง (default `1.0`) — import เจอ id ซ้ำแต่เนื้อต่าง + เวอร์ชันใหม่กว่า จะเตือนแล้วลงเป็นก๊อปแยก (ไม่เคยทับของเดิม)

## 5. ช่องทาง donate (แบบ AnKing) [P4 - ทำแล้ว]
- footer ทั้งสองหน้า: ปุ่ม `About` + ปุ่ม `Support` (ไอคอนถ้วยกาแฟวาดในโค้ด `_coffee_icon`, ไม่มีไฟล์รูป) — สองปุ่มเปิด `AboutDialog` (modal), เลขเวอร์ชันอยู่ใน About อย่างเดียว
- About มี: ชื่อ + เวอร์ชัน, ปุ่ม `☕ Support` ตัวเดียวกับ footer (factory `_support_button` + style `SUPPORT_BUTTON_STYLE` อันเดียวกัน), เครดิต `not6248 · MIT`, ลิงก์ GitHub (`const.REPO_URL`)
- `const.SUPPORT_URL = https://ko-fi.com/A8T22BBACQ` — ปุ่ม Support นอก/ในเปิดเบราว์เซอร์ผ่าน `QDesktopServices`; ไอคอนถ้วย official (`icons/kofi_symbol.png`, fallback วาดในโค้ด `_coffee_icon`); README สองภาษาติด badge Ko-fi แล้ว
- อย่าผูกกับฟีเจอร์ (donate แล้วได้อะไรเพิ่ม = อย่าทำ)

## 6. แถว Default ต้องกด Apply ได้ [P0 - ทำแล้ว]
- ทำแล้ว: แถว Default กดปุ่มหลัก = `restore_default()`; ปุ่มเปลี่ยนชื่อเป็น `Restore Default` อัตโนมัติ และปุ่ม Restore แยกถูกเอาออกแล้ว (ยุบเหลือปุ่มเดียว)

## 7. Theme ประจำ addon ("Default Addon", ลบ/แก้ไม่ได้) [P3 - ต้องก่อนข้อ 8]
- แถม theme มาตรฐานติดมากับ addon 1 ตัว (เหมือน Default ของระบบ แต่เป็นของเรา)
- ล็อกไว้: ห้ามลบ ห้ามแก้ไข (Edit/Reset/Delete ไม่ active ตอนเลือกตัวนี้)
- ใช้เป็นต้นแบบเวลาสร้าง theme ใหม่ (ดูข้อ 8)

## 8. ตอนสร้างให้เลือก Base + หน้า Settings [P3 - หลังข้อ 7]
- กด New Theme แล้วถามก่อน: สร้างจาก **ว่างเปล่า (Default)** หรือ **ก๊อปจาก Default Addon**
- เผื่ออนาคตมี base เพิ่ม (ตั้งชื่ออื่นได้) — ออกแบบ dropdown ไว้ ไม่ hardcode 2 ค่า
- เพิ่ม tab/ปุ่ม Settings สำหรับค่าเริ่มต้นพวกนี้ (เช่น "สร้างแล้วถามทุกครั้ง" vs "สร้างจาก xx เลย") คาดว่า setting อื่นๆ จะตามมาอีก

## 9. Thumbnail / ปก theme (optional) [P2 - ทางลัดทำแล้ว, เต็มยังไม่ทำ]
- ใช้ slot `cover` -> โฟลเดอร์ `preview/` (มีใน `SLOT_DIRS` แล้ว, ยังไม่มี UI)
- กติกาเดียวกับ slot อื่น: เก็บแบบ filename-only, ไม่บังคับมีก็ได้
- ลำดับโชว์: `cover` (ถ้ามี) -> `background` (fallback) -> placeholder (CSS-only / ยังไม่มีรูป)
- ใช้ที่: รูปเล็กในหน้า Library + รูปใหญ่ในหน้า Detail (ตอนนี้ Detail ย่อจาก background ตรงๆ ไปก่อน)
- UI ที่ต้องเพิ่ม (ยังไม่ทำ): `Set Cover...` / `Clear` ในหน้า Detail, export/import ห่อไฟล์ใน `preview/` ไปด้วย (export ปัจจุบันห่อทั้งโฟลเดอร์อยู่แล้ว)
- เผื่อคนทำปก / ภาพรวม theme (เช่น theme CSS-only ไม่มี bg, หรืออยากทำปกแยกจาก bg จริง)
- **ทางลัดก่อนทำเต็ม (ทำแล้ว):** ใส่ icon รูปย่อจาก `display_image_path` (cover > background) ใน `QListWidget` เลย (`QIcon` + `QPixmap.scaled`) — ไม่เก็บไฟล์เพิ่ม ไม่มี UI เพิ่ม ไม่กี่บรรทัด, ช่วยแยก theme ที่ชื่อเป็น id (`5vqvah3i6xb1`) ได้ทันที; `library.cover_path/display_image_path` + `set_cover/clear_cover` มีแล้ว (รอ UI `Set Cover...` เต็ม) — ปัจจุบันอัปเกรดเป็นกริดการ์ดแล้ว (ป้าย `Active` วาดใน icon, placeholder `No background`, การ์ดที่เลือก = ขอบ highlight 1px + tint ไม่ขยายกรอบ, gap 8px)

## 10. แจ้งเตือนไฟล์ใหญ่ (ไม่ย่อ / ไม่แปลง) [P0 - ทำแล้ว]
- ทำแล้ว: เก็บ original ตรงๆ ไม่ย่อ ไม่แปลง webp
- `const.LARGE_IMAGE_WARN_BYTES = 15MB`, เตือนใน `actions.set_theme_background()` ด้วย `showInfo` (warn-only ไปต่อได้) — ข้อความบอกขนาด + ว่าเก็บตามเดิม + Export จะใหญ่
- เกณฑ์ 15MB มาจาก bundle guard (`MAX_TOTAL_BYTES 200MB`) — 1 รูปไม่ควรเกิน ~1/10 ของเพดาน

## 12. เอฟเฟกต์พื้นหลัง: blur + fit [ทำแล้ว]
- Blur 0–20px (`filter: blur()`) ผ่าน slider+spin + debounce แบบเดียวกับ Opacity; Fit dropdown `cover`/`contain`/`fill` (`background-size`, `fill` = ยืดเต็มจอ `100% 100%`)
- เก็บต่อ theme ใน `theme.json` (`blur`, `background_fit`), ค่าแปลกย้อนเป็น default; ปิด Enable เก็บไฟล์ไว้แต่ไม่แสดงผลเหมือนเดิม
- เกณฑ์ผ่าน: ปรับ blur/fit แล้วเห็นผลใน Anki ทันทีหลังหยุดลาก (redraw เฉพาะ theme ที่ active)

## 13. พื้นหลังแสดงตรงไหน: ทั้งจอ vs แค่จอกลาง [ทำแล้ว]
- Toolbar บน/ล่างเป็น webview แยก (`aqt.toolbar.Toolbar`/`BottomBar`) แต่ละอันคำนวณ cover ของตัวเองเลยเป็นแถบยืด — `Show on` เลือก `All areas` (คงพฤติกรรมเดิมทั้ง 3 จอ) หรือ `Main area only` (toolbar เรียบ, default)
- ต่อ theme ใน `theme.json` (`background_areas`), ค่าแปลกย้อนเป็น `main`; เกณฑ์ผ่าน: เลือกกลางอย่างเดียวแล้วแถบบนล่างกลับเรียบปกติ

## 14. รูปรายพื้นที่ (per-area) + เผื่อขยาย [ทำแล้ว]
- `const.AREA_MAIN/AREA_TOOLBAR/AREA_TOOLBAR_BOTTOM` + `AREA_SLOTS` + `AREA_SETTING_DEFAULTS`: เพิ่มพื้นที่ใหม่ = เพิ่ม 1 slot + 1 บรรทัดใน `AREA_SLOTS` + section ใน UI
- แต่ละ area มีรูปของตัวเองได้ (slot `toolbar`/`toolbar_bottom` เก็บใน `bg/` แบบ filename-only, รูปนั้นชนะเสมอแม้ `show on = main`); ไม่มีรูป = ใช้ background หลักเมื่อโชว์ทั้งจอ, ไม่มีรูป + `show on = main` = แถบนั้นเรียบ
- effect ต่อ area: `theme.settings["areas"][area] = {opacity, blur, fit}`; ค่าที่ไม่ตั้งสืบทอดจาก main (legacy top-level keys) — เผื่อทำ UI แยกทีหลังโดยไม่ต้องย้ายข้อมูล
- UI: หน้า section `Top toolbar` / `Bottom toolbar` แยกกัน (พรีวิวจตุรัส + Enable + Set/Clear); ฟีเจอร์เท่าเดิม ไม่ผูกกับ `Show on` แล้ว (รูปประจำแถบใช้ได้แม้ main-only)
- หมายเหตุ: ยังไม่มี UI แยก opacity/blur/fit ต่อ area (model รองรับแล้ว)

## 11. ค้นหา theme ใน Library [ทำแล้ว]
- ช่อง search เหนือรายชื่อ + ปุ่ม Clear: กรองแบบ LIKE ตามชื่อ/id (case-insensitive), พิมพ์แล้วซ่อนแถวทันที
- selection ขยับไปแถวที่ยังเห็นเสมอ; ถ้าไม่เหลือแถวเลยปุ่ม action ดับ; ล้างช่อง (ปุ่ม Clear) กลับมาเลือกแถวแรกที่เห็น
- `refresh_library` คงคำค้นไว้ (rename/add/delete แล้ว filter ไม่หาย)
