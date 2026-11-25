# Changelog

## Unreleased
- Library: ปุ่ม `Duplicate` — ก็อป theme ที่เลือกทั้งโฟลเดอร์ (bg/css/slot อื่น) เป็น id ใหม่ ชื่อ `<ชื่อเดิม> copy` (ซ้ำอีกเป็น `copy 2`), ไม่ทับของเดิมและไม่ auto-apply
- Library: กด `Apply` ที่แถว `Default` = ล้างกลับพื้นหลังปกติ (เท่ากับ `Restore Default`); ปุ่มดับเมื่ออยู่ Default อยู่แล้ว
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
