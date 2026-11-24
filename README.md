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

`Tools > Simple Theme` :

| เมนู | ทำอะไร |
| --- | --- |
| เพิ่มรูปธีม… | เลือกรูปจากเครื่อง → ก็อปเข้า `themes/` แล้วใช้ทันที |
| ชื่อธีม (ติ๊กถูก = ใช้อยู่) | คลิกเพื่อสลับธีม |
| คืนค่าเริ่มต้น (Restore default) | ล้างพื้นหลัง กลับเป็น Anki ปกติ |
| เปิดโฟลเดอร์ธีม | เปิด `themes/` เพื่อจัดการไฟล์เอง |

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
├── __init__.py      # โค้ดหลัก (เมนู + ฉีด CSS + อ่าน config)
├── manifest.json    # ชื่อ/เวอร์ชัน addon
├── config.json      # ค่า default (theme ว่าง + opacity 1.0)
├── config.md        # คำอธิบายหน้า config ใน Anki
├── themes/          # รูปพื้นหลัง (ไฟล์ละ 1 ธีม, ไม่ commit รูปส่วนตัว)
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
