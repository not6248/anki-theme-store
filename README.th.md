# Theme Store

> [English](README.md) | **ภาษาไทย**

ระบบจัดการธีมสำหรับ Anki — ติดตั้ง ปรับแต่ง และแชร์ธีมทั้งชุด (พื้นหลัง แถบเครื่องมือ ไอคอน CSS)

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/A8T22BBACQ)

> เก็บรูปไว้ใน `user_files/library/<theme-id>/bg/` ไฟล์ละ 1 ธีม ไม่แก้ card template ลบ addon แล้วกลับปกติทันที

## วิธีติดตั้ง

ต้องใช้ Anki 2.1.50 ขึ้นไป โหลดไฟล์ `theme_store.ankiaddon` จาก
[release ล่าสุด](https://github.com/not6248/anki-theme-store/releases)
ดับเบิลคลิกเพื่อติดตั้งเข้า Anki แล้วรีสตาร์ท Anki

### วิธีติดตั้ง (dev / sandbox)

```bash
git clone https://github.com/not6248/anki-theme-store.git theme_store
ln -s "$PWD/theme_store" ~/anki-sandbox/data/addons21/theme_store
```

แล้วรีสตาร์ท Anki (`~/anki-sandbox/run.sh`)

## วิธีใช้

`Tools > Theme Store...` เปิดหน้าต่างจัดการ: หน้า Library แสดงธีมทั้งหมด (คลิก = เลือก, ดับเบิลคลิก = แก้ไข), หน้า theme แก้ไข Background / toolbar / Gear / CSS กด `Apply Theme` แล้วถึงเปลี่ยนจริง

## Import / Export (ไฟล์ `.atheme`)

`Export...` บันทึก theme ที่เลือกเป็นไฟล์เดียว; `Import...` ติดตั้งไฟล์โดยยังไม่เปิดใช้ — กดดูตัวอย่างก่อนแล้วค่อยกด `Apply` ไม่เขียนทับของเดิม — เนื้อต่างกันลงเป็นตัวใหม่แยกให้

## ภาพหน้าจอ

<table>
  <tr>
    <td>ห้องสมุด<br><img src="screenshots/library.png" alt="ห้องสมุด Theme Store"></td>
    <td>Background<br><img src="screenshots/detail-background.png" alt="ส่วน Background"></td>
    <td>Top toolbar<br><img src="screenshots/detail-top-toolbar.png" alt="ส่วน Top toolbar"></td>
  </tr>
  <tr>
    <td>Bottom toolbar<br><img src="screenshots/detail-bottom-toolbar.png" alt="ส่วน Bottom toolbar"></td>
    <td>Gear icon<br><img src="screenshots/detail-gear.png" alt="ส่วน Gear icon"></td>
    <td>CSS<br><img src="screenshots/detail-css.png" alt="ส่วน CSS"></td>
  </tr>
</table>

## Config

ตั้งค่าที่ `Tools > Add-ons > Theme Store > Config`: `active_theme` (`""` = ไม่ใส่พื้นหลัง), `opacity` (ความทึบตั้งต้นของ theme ใหม่)

```json
{
  "active_theme": "",
  "opacity": 1.0
}
```

## การพัฒนา

`python3 -m pytest` รันเทสทั้งหมด (ไม่ต้องมี Anki — `aqt` ถูก stub ไว้แล้ว)

### ทำไฟล์ release (`.ankiaddon`)

AnkiWeb กับการดับเบิลคลิกติดตั้งต้องการ zip แบบ **flat**: `__init__.py`
อยู่ root ไม่มีโฟลเดอร์ชั้นนอก ([docs](https://docs.ankiweb.net/addons/sharing))
รันจาก root ของ repo (โฟลเดอร์ `theme_store` นั่นเอง):

```bash
rm -rf /tmp/ankiaddon && mkdir -p /tmp/ankiaddon/user_files/library
cp *.py manifest.json config.json config.md LICENSE README.md README.th.md /tmp/ankiaddon/
cp -r icons /tmp/ankiaddon/
cd /tmp/ankiaddon && zip -qr theme_store.ankiaddon * && unzip -l theme_store.ankiaddon
```

แพ็กเฉพาะไฟล์รันไทม์: ไม่เอา `tests/`, `typings/`, notes, caches, `__pycache__`
และของใต้ `user_files/` (ข้อมูลผู้ใช้) กับ `themes/` (legacy)
`user_files/` (ข้อมูลผู้ใช้) กับ `themes/` (legacy)

## License

MIT — ดู [LICENSE](LICENSE)
