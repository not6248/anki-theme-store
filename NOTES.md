# NOTES — ฟีเจอร์อนาคต (ยังไม่ทำ)

> โพยกันลืมเฉยๆ เรียงตามที่คุยไว้ ไม่ใช่ลำดับความสำคัญ

## 1. Clone theme
- ปุ่ม Duplicate บน theme ที่เลือก → ก็อปทั้งโฟลเดอร์เป็น id ใหม่ (ใช้ `unique_dest_name` แนวเดียวกับรูป)
- ห้าม clone ทับตัวเดิม, ชื่อตั้งต้น = `"<ชื่อเดิม> copy"`

## 2. Custom gear icon
- slot ใหม่ `gear` -> โฟลเดอร์ `gear/` (แทนที่ icon ฟันเฟืองหน้า deck list)
- เก็บ path แบบ filename-only เหมือน slot อื่น, preview ใน dialog ได้เลย

## 3. ปรับปรุง UX/UI ให้ใช้ง่ายขึ้น
- เปิด dialog ครั้งแรกต้องรู้ทันทีว่าอยู่หน้าไหน / กดอะไรต่อ (ตอนนี้ต้องเดา)
- ทบทวนคำบนปุ่มให้เป็นภาษาคน (เช่น Add Image -> Add Theme ที่ทำไปแล้ว ทำแบบนี้กับที่เหลือ)
- เกณฑ์ผ่าน: คนไม่เคยใช้ เปิดมาแล้วสร้าง theme แรกได้โดยไม่อ่าน README

## 4. เลขเวอร์ชัน
- โชว์เวอร์ชัน addon ใน dialog (footer) + บันทึก `created_by` ลง bundle ให้ครบ
- theme.json มี `version` ของตัว theme เอง — import เจอเวอร์ชันใหม่กว่าให้เตือนก่อนทับ

## 5. ช่องทาง donate (แบบ AnKing)
- ส่วน "Support" ใน dialog + README: ปุ่ม/ลิงก์ donate, เครดิตคนทำ
- อย่าผูกกับฟีเจอร์ (donate แล้วได้อะไรเพิ่ม = อย่าทำ)

## 6. แถว Default ต้องกด Apply ได้
- ปัจจุบันแถว Default เลือกได้อย่างเดียว ปุ่ม Apply ไม่ติด
- ที่ควรเป็น: กด Apply ที่แถว Default = ทำงานเหมือนปุ่ม Restore Default (ล้าง theme กลับเป็นปกติ)
- ระวัง: อย่าให้สับสนกับปุ่ม Restore Default (อาจยุบเหลือปุ่มเดียว)

## 7. Theme ประจำ addon ("Default Addon", ลบ/แก้ไม่ได้)
- แถม theme มาตรฐานติดมากับ addon 1 ตัว (เหมือน Default ของระบบ แต่เป็นของเรา)
- ล็อกไว้: ห้ามลบ ห้ามแก้ไข (Edit/Reset/Delete ไม่ active ตอนเลือกตัวนี้)
- ใช้เป็นต้นแบบเวลาสร้าง theme ใหม่ (ดูข้อ 8)

## 8. ตอนสร้างให้เลือก Base + หน้า Settings
- กด New Theme แล้วถามก่อน: สร้างจาก **ว่างเปล่า (Default)** หรือ **ก๊อปจาก Default Addon**
- เผื่ออนาคตมี base เพิ่ม (ตั้งชื่ออื่นได้) — ออกแบบ dropdown ไว้ ไม่ hardcode 2 ค่า
- เพิ่ม tab/ปุ่ม Settings สำหรับค่าเริ่มต้นพวกนี้ (เช่น "สร้างแล้วถามทุกครั้ง" vs "สร้างจาก xx เลย") คาดว่า setting อื่นๆ จะตามมาอีก

## 9. Thumbnail / ปก theme (optional)
- ใช้ slot `cover` -> โฟลเดอร์ `preview/` (มีใน `SLOT_DIRS` แล้ว, ยังไม่มี UI)
- กติกาเดียวกับ slot อื่น: เก็บแบบ filename-only, ไม่บังคับมีก็ได้
- ลำดับโชว์: `cover` (ถ้ามี) -> `background` (fallback) -> placeholder (CSS-only / ยังไม่มีรูป)
- ใช้ที่: รูปเล็กในหน้า Library + รูปใหญ่ในหน้า Detail (ตอนนี้ Detail ย่อจาก background ตรงๆ ไปก่อน)
- UI ที่ต้องเพิ่ม (ยังไม่ทำ): `Set Cover...` / `Clear` ในหน้า Detail, export/import ห่อไฟล์ใน `preview/` ไปด้วย (export ปัจจุบันห่อทั้งโฟลเดอร์อยู่แล้ว)
- เผื่อคนทำปก / ภาพรวม theme (เช่น theme CSS-only ไม่มี bg, หรืออยากทำปกแยกจาก bg จริง)

## 10. แจ้งเตือนไฟล์ใหญ่ (ไม่ย่อ / ไม่แปลง)
- มติ: เก็บ original ตรงๆ ไม่ย่อ ไม่แปลง webp (กันเสีย quality, GIF ตาย, SVG พัง, ไม่อยากลาก Pillow มาเป็น dep)
- แค่เตือนตอน `Set Background...` ถ้าไฟล์ > **15MB**: แจ้งว่าเปลืองที่ + Export (`.atheme`) ใหญ่ + อาจหน่วง แต่ให้ไปต่อได้ (warn-only, ไม่บล็อก)
- เกณฑ์ 15MB มาจาก bundle guard (`MAX_TOTAL_BYTES 200MB`) — 1 รูปไม่ควรเกิน ~1/10 ของเพดาน
