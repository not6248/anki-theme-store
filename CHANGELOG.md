# Changelog

## Unreleased
- Fixed: library sidebar sticks to the top — preview and buttons stay packed under the theme name, leftover space goes below Delete
- Changed: library sidebar has the same 2.5px left divider as the detail page (follows day/night); padding adjusted so whitespace stays even on both sides

## 1.0.1
- Fixed: `ADDON` no longer hardcoded to `"theme_store"` — it now follows the installed folder name (`ADDON_DIR.name`), so AnkiWeb installs (numeric folder like `831568612`) can save config (`writeConfig`/`getConfig`), register web exports, and build `/_addons/...` URLs; previously pressing Apply crashed with `FileNotFoundError: .../theme_store/meta.json`

## 1.0.0
- Changed: double-click opens a theme with the left button only (other buttons just select), keyboard `Delete` removes the selected theme like the Delete button, even sidebar gaps in the library
- Fixed: ESC closes the window like the Close / `X` button (pending values flushed on every close path)
- Fixed: section pages are `QWidget` instead of nested `QDialog`s — ESC used to land on the innermost dialog, hiding only that page and leaving a blank window (`refresh` never repaired it, restart required); now ESC closes the whole window
- Changed: `Import...` installs without applying the theme — preview first, then press `Apply` (same rule as the detail page: nothing applies until Apply)

## 0.7.2
- Fixed: guard against broken `theme.json` (non-string `id`/`name` falls back to the folder name, the whole list no longer crashes), import is as strict as load (slots that are not bare filenames are rejected at import instead of vanishing after restart), `background_path`/`slot_rel` use the same rules as `asset_path` + `/`-safe URLs for ids, cross-area effect writes no longer crash on malformed `areas`
- Changed: `get_active` caches by id+mtime (no file re-read per rendered page), library icons cached by path+mtime (removed entries pruned), import streams to temp chunk by chunk (peak memory is one file, not the whole bundle), `clone` skips symlinks/hidden files like export
- Moved (NOTES f1/f3): `addon_version` to `const.py` (`dialog_widgets` no longer depends on `bundle`), single `theme_manager` entry point `_theme_manager()` in `dialog_qss.py`

## 0.7.1
- Note: UI after the dialog split has not been tested on real Anki yet
- Fixed: tolerate wrong-type config (`active_theme` as non-string no longer crashes), exporting onto a directory notifies instead of crashing, CSS save failures notify (no longer silent), `theme_id` traversal guard, bundles skip symlinks + forged headers rejected by post-extract size, image slots accept image files only, atomic writes (tmp+replace), failed clones clean up the half-written folder, no redraw for unknown slots, `moveToState` crash guard, explicit slot mapping (`ValueError` instead of `AttributeError`)
- Changed (refactor: split dialog into submodules, less duplication):
  - Split `dialog.py` into `dialog_consts/qss/widgets/main` + shim re-export (verbatim move file by file), broke every long function under 50 lines, centralized path checks in `utils` (`is_safe_filename`/`is_safe_rel`), narrowed `except` to fake/Anki use only
  - `README` matches the new file layout + legacy `theme` warning + CSS webview notes
  - Centralized `IMAGE_SLOTS` and `KNOWN_SETTINGS` derived from `SLOT_DIRS`/`DEFAULT_SETTINGS` in one place in `library.py` — fixes `bundle.py` reporting `blur`, `background_fit`, `background_areas`, `toolbar_enabled`, `toolbar_bottom_enabled`, `areas` as unknown on import, and checks files/filenames of every image slot (`toolbar`, `toolbar_bottom`, etc.) both on load and import
  - Less duplication in `dialog.py` (merged image-slot signal wiring into `_build_image_section`, split helpers for slider+spin / dropdown / debounce timer / slot preview / elided label / name prompt / Anki color token), `library.py`, `styling.py` (passing `theme` to `build_gear_css` avoids re-reading disk in `inject_css`), and `actions.py`
  - Updated `typings/` to the Qt and `aqt.theme` APIs actually used, and removed doubly-declared fakes in `tests/test_dialog.py`

## 0.7.0
- New window-wide UI: Library page has a top bar (search + Clear + Add + Import + Export) + theme card grid (`Active` badge, `No background` slot) + right sidebar (large preview, theme name, Apply/Customize/Rename/Duplicate/Open Folder/Delete); Detail page has a header (‹ Themes + name + Active/Preview + Apply) + left menu with 5 sections (Background/Top toolbar/Bottom toolbar/Gear icon/CSS with status dots) + one settings card per section — Top/Bottom toolbar features unchanged
- UI follows Anki's own theme (light/dark): no more forced dark background, uses system buttons/windows; lines and cards use Anki's `BORDER_SUBTLE`/`CANVAS_ELEVATED` via `theme_manager` (falls back to the system palette); switching Anki's theme recolors on next open without restart
- Left nav buttons have locked sizes + pinned pseudo-states (`hover/pressed/focus/default/checked`) so Anki's global rules can't shift the layout on press; auto-default off (no default frame popping in); status dots are white on the selected button (falls back to highlight color on the light theme)
- Library: selected card keeps a 1px highlight border + background tint (`alternate-base`) without growing; card gap = 8px like button gaps; wider sidebar so `Rename...`/`Duplicate...` two-button rows no longer clip text
- Images: `Top toolbar` / `Bottom toolbar` image sections live on separate pages (per-bar Set/Clear + Enable, always available regardless of `Show on`); no image of its own = main background is reused when `Show on = All areas` (plain bar with `Main area only`); disabling Enable hides that bar
- Per-area model: each area can carry its own opacity/blur/fit (no separate UI yet) — unset values inherit from main automatically; adding an area is one line in `const`
- Images: `Show on` picks `All areas` (all 3 views: top/center/bottom) or `Main area only` (center view only, plain toolbars) — fixes stretched bars since each webview computes cover on its own; per-theme default is center-only (`background_areas`); toolbars are detected from Anki's real stylesheet names (`toolbar.css`/`toolbar-bottom.css`), not just the context object; `Fit`/`Show on` sit side by side; a bar with its own image always uses it even with `Show on = Main area only`
- Images: background Blur (`filter: blur()`, 0–20px, slider+spin like Opacity, saved 250ms after stopping) + Fit picker `cover`/`contain`/`fill` (`background-size` dropdown); stored per theme in theme.json (`blur`, `background_fit`); unknown values fall back to defaults
- Refactor (no behavior change): image-slot sections (Background/Gear) share one builder + slot dispatch — Cover plugs in the same way; both footers share one builder
- Library: `Open Folder` opens the selected theme's folder (the `Default` card opens the library folder as before)
- Library: one top row with search + `Clear` / `+ Add` / `Import...` / `Export...` (`+ Add` shortened from `Add Theme...`)
- Library: `Duplicate...` gains `...` per convention (buttons opening a dialog must have one)
- Library: `F2` opens the Rename window for the selected theme (same as `Rename...`)
- Library: search filters by name/id LIKE (case-insensitive) + Clear button; hidden cards move the selection to a visible one, action buttons disable when nothing is visible
- About: both footers have `About` + `Support` (official Ko-fi cup icon) opening the About box; Support opens https://ko-fi.com/A8T22BBACQ in a browser; donations are not tied to features
- About: centered standard About-box style (64px icon + big name + version + description + Support button + credits + repo link) with fixed width and content-driven height; not resizable
- CSS editor: `Edit...` then `Cancel` no longer leaves a `.css` file behind (file is created and `✓` shown only on `Save`, with an immediate redraw)
- Trash: `.trash/` auto-prunes entries older than 30 days on Anki start (deletion stamps `mtime`, so a just-deleted theme is never pruned immediately)
- Import & Load: strict type checks for every slot (`background`, `gear`, `cover`, `css`) both on import and on `theme.json` load
- `+ Add` uses the same dialog as Rename/Duplicate (locked height + 60-char limit)
- Redraw fix: on overview/review the current view refreshes in place (no more kicking back to the deck list)
- User data moves under `user_files/` (survives add-on updates): `user_files/library/`, `.trash/`, and `/_addons/.../user_files/library/...` URLs; existing data migrated automatically
- Versions (item 4): dialog footer shows only `vX.Y.Z`, exports write `created_by` at every level, theme.json carries its own `version` — importing a newer version warns and installs a separate copy (never overwrites, even with a stray same-name folder around)
- Library: the active theme gets an `Active` badge on its card (drawn into the same thumbnail icon)
- Duplicate: asks for a name first (default `<old name> copy`) instead of cloning silently
- Image sections (Background/Gear/Top toolbar/Bottom toolbar) share one layout — square preview on the left + Enable checkbox and `[Set... | Clear]` on the right; disabling Enable keeps files but hides them (Opacity/Blur apply only when enabled); Clear confirms before deleting; picking a new image re-enables automatically
- Gear: Anki's night-mode `filter: invert` no longer flips custom icons (full brightness via `opacity: 1`, overriding Anki's dimmed `.5` on all gears)
- Library: going ‹ Themes back from Detail keeps focus on the viewed theme (not jumping to the active one)
- Library: fixed-size card grid (`setUniformItemSizes` + `setGridSize` + pinned pseudo-states against shifting) + center-cropped 112px square thumbnails that never stretch (cover beats background); placeholder card when imageless
- Per-theme gear icon: `Set Gear...`/`Clear` + preview in the Gear section, injecting `img.gears { content: url(...) }` when that theme is active; stored filename-only in `gear/`
- Import: supports background-less themes (gear-only / CSS-only); declared `gear`/`cover` files must be inside the bundle; `css_enabled` is now a known setting
- Import: duplicate detection compares the whole package + settings (same background but different CSS/gear/opacity = new copy, not skipped)
- Rename window: uses the add-on's own dialog (not Anki's getText) — locked height, width resizable, 60-char limit in the field, modal to the Theme Store window (can't be buried behind it)
- Every sub-dialog (Delete / Apply / file pickers / ...) is parented to the Theme Store window, so focus returns and the main window can't cover them
- Stored theme names capped at 60 chars; long header names are elided and confirmations (Delete/Apply/Export) are shortened with `…` so no message box exceeds the screen
- Theme page: long theme names elided with `…` (full name on hover) with capped width so buttons never shift and the window never grows
- Tall windows: controls in each section hug the top with the slack left at the bottom instead of spreading between widgets
- Opacity slider: clicking anywhere on the track jumps the handle there at once (dragging still works), saves/redraws 250ms after stopping (numbers update live)
- One spacing system for the whole window: 12px padding, 8px gaps, 30px buttons — headings align with buttons, Detail page included
- `Restore Default` folded into the primary button: selecting the `Default` card renames it to `Restore Default` (no separate button)
- Empty state: with no custom themes yet, an invitation to press `+ Add`
- Library: `Duplicate...` asks for a name first (default `<old name> copy`), then copies the whole theme folder (bg/css/other slots) under a new id — never overwrites, never auto-applies
- Library: `Apply` on the `Default` card restores the plain background (same as `Restore Default`); the button disables while already on Default
- `Set Background...`: files over 15MB show a warning (kept as-is, no downscale/convert)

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
