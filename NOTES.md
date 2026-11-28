UI หลังแยก dialog ยังไม่ได้ทดสอบบน Anki จริง

## Backlog
- a: ลบ dialog.py shim (ย้าย re-export กลับเข้า dialog_main/dialog_widgets)
- f1: ย้าย addon_version จาก bundle.py ไป const.py (dialog_widgets เลิกพึ่ง bundle)
- f3: รวมการอ่าน night_mode ใน dialog_qss.py ผ่าน helper เดียว
