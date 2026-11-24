# Changelog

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
- Direct `Tools > Simple Theme...` menu entry (no submenu)
- pytest suite (aqt stubbed) + pyright-clean via vendored stubs
