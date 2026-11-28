# MANUAL TEST — ตรวจด้วย Anki จริง (fake Qt จับ layout/QSS ไม่ได้)

> ทำหลัง 4b–4c ก่อนเริ่ม 4d (ST-03). ติ๊กทีละข้อใน Anki จริง (`~/anki-sandbox/run.sh`)
>
> กรอกก่อนติ๊ก (ห้ามติ๊กโดยไม่มีหลักฐาน):
> - Anki version:
> - OS:
> - วันที่:
> - ผู้ทดสอบ:
> สถานะ: ยังไม่ยืนยัน (รอผมติ๊กหลังทดสอบจริง ห้ามติ๊กเองแทน)

## เปิด dialog
- [ ] `Tools > Theme Store...` เปิดหน้าต่างได้ (800x560, ปรับขนาดได้ทั้ง 2 มิติ)
- [ ] ไม่มี active theme → เปิดหน้า Library (แถว Default), มี active → เปิดหน้า Detail ตรง theme นั้น
- [ ] ปิด/เปิดใหม่ singleton ยังทำงาน (ไม่ค้าง, refresh ครบ)

## Library ( outer )
- [ ] แถบบน: search + Clear, `+ Add`, `Import...`, `Export...` ครบ
- [ ] กริดการ์ด: `Active` badge ตรง theme ที่ใช้, `No background` ตรงที่ไม่มีรูป
- [ ] คลิก = เลือกเฉยๆ (ไม่ apply), ดับเบิลคลิก/Customize → เข้า Detail
- [ ] `F2` / Rename / Duplicate (ตั้งชื่อก่อน, default `<ชื่อ> copy`) / Open Folder / Delete (ลง .trash)
- [ ] `Apply Theme` / `Restore Default` (แถว Default) ทำงาน + ปุ่มดับถูกต้อง
- [ ] Search กรอง LIKE ไม่สน case, Clear ล้าง, ไม่มีผลลัพธ์ปุ่มดับ

## Detail ( inner, 5 section )
- [ ] Header: `‹ Themes` กลับแล้ว focus ค้าง theme เดิม, ชื่อยาว elide + tooltip, `● Active` / `○ Preview`, `Apply Theme` ดับเมื่อ active แล้ว
- [ ] Background: preview จตุรัส, Enable + Set/Clear, Opacity/Blur slider+spin (หยุด 250ms ค่อย save), Fit (cover/contain/fill), Show on (All/Main)
- [ ] Top toolbar / Bottom toolbar: Set/Clear + Enable แยกกัน, รูปตัวเองชนะเสมอ, ไม่มีรูป + Show all = สืบทอด main, Main only = เรียบ
- [ ] Gear icon: Set/Clear + preview, night mode ไม่กลับสี, สว่างเต็ม (`opacity:1`)
- [ ] CSS: Enable, 7 ไฟล์มี ✓, Edit (Cancel ไม่สร้างไฟล์), Delete (ถามก่อน), Open Folder, Reset (ถามก่อน)

## Import / Export
- [ ] Export เลือก theme → ได้ `.atheme`, Import กลับ → active ทันที + สรุป
- [ ] Import ซ้ำเนื้อหาเดิม → skip, เนื้อหาต่าง → ลงก๊อปใหม่ไม่ทับ

## Opacity / Blur / Fit
- [ ] ลาก slider ตัวเลขตามทันที, save หลังหยุด, อยู่ overview/review รีเฟรชคาที่ (ไม่เด้ง deck list)

## Light / Dark
- [ ] สลับธีม Anki ขาว/ดำ → เปิดหน้าต่างใหม่ สีเส้น/การ์ด/ปุ่มตาม (`BORDER_SUBTLE`/`CANVAS_ELEVATED`), จุด nav อ่านชัดทั้ง 2 ธีม

## ผ่าน = ติ๊กครบทุกข้อโดยไม่มี regression vs 0.7.0
