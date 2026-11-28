# Theme Store

> **English** | [ภาษาไทย](README.th.md)

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/A8T22BBACQ)

Background theme manager for Anki — pick a background image from the menu, add your own, and restore the default in one click.

> Images live in `user_files/library/<theme-id>/bg/`, one theme per folder. Never edits your card templates (optional per-page CSS is injected into webviews only, e.g. reviewer). Remove the add-on and everything is back to normal.

## Install (dev / sandbox)

```bash
git clone https://github.com/not6248/anki-theme-store.git theme_store
ln -s "$PWD/theme_store" ~/anki-sandbox/data/addons21/theme_store
# or copy the whole folder to ~/anki-sandbox/data/addons21/theme_store
```

Then restart Anki (`~/anki-sandbox/run.sh`).

## Usage

`Tools > Theme Store...` opens a standalone window directly (no submenu) — the main window is resizable in both dimensions; child dialogs (Rename / Delete / file picker) belong to this window, so clicking the main Anki window can't pop up over them:

**Library page (outer)** — top bar holds the search box (`Clear` resets it) plus `+ Add` / `Import...` / `Export...`; theme **cards** fill the left in a grid (`Active` badge = theme in use, `No background` placeholder when imageless): **click = select only** (enables that theme's buttons) without doing anything yet; double-click / `Customize...` opens the inner page:
- Right sidebar: large preview + selected theme name, then `Apply Theme` (apply the selected theme — when the `Default` card is selected this button becomes `Restore Default` = clear back to the plain background) / `Customize...` / side-by-side `Rename...` (or `F2`; rename window locks height, width resizable, 60-character limit) + `Duplicate...` (asks for a name first, defaults to `<name> copy` — copies as a new set, never overwrites, no auto-apply) / `Open Folder` (opens that theme's folder, library root when `Default` is selected) / `Delete` at the bottom
- Bottom: `About` / `Support` / `Close`; when you have no custom themes yet you'll see a hint inviting you to press `+ Add`
- Share a theme as one `.atheme` file via `Import...` / `Export...` (see Import / Export)

**Theme page (inner)** — opens here first when a theme is in use, `‹ Themes` button goes back out:
- Top bar shows the theme name (longer than 240px is truncated with `…` so buttons don't shift — hover to see the full name; stored names are limited to 60 characters), status `● Active` (in use) or `○ Preview` (just viewing) + **`Apply Theme`** button — nothing changes until you press it
- Left nav switches sections — `Background` / `Top toolbar` / `Bottom toolbar` / `Gear icon` / `CSS` — with a status dot per section (set/enabled = highlighted, unset = gray; the CSS dot only appears once customized); nav buttons never shift or gain frames when pressed
- Each section is one Anki-style card: square preview on the left, `Enable ...` checkbox + `[Set... | Clear]` on the right. `Background` additionally has side-by-side `Opacity` / `Blur` sliders with numeric boxes (adjustable only while the background is enabled; slider moves instantly, saved after a 250ms pause; Blur uses `filter: blur()` 0–20px) plus `Fit` (`cover`/`contain`/`fill` = `background-size`; `fill` stretches full-page) and `Show on` (`All areas` = background on every webview, `Main area only` = main view only, toolbars stay plain unless they have their own image); toolbar pages carry the same per-toolbar images as before (each area may set its own image, which always wins, otherwise it inherits the main background when shown everywhere; turning Enable off keeps the file but hides it, Clear deletes the file)
- The Library cards show thumbnails (cover > background) to tell apart themes whose names are ids; selecting a card outlines it with a thin highlight border (no size change)
- `CSS` section: tick `Enable custom CSS`, file list covering all 7 Anki pages (✓ = already customized), `Edit...` opens the built-in editor, `Delete` (asks for confirmation), `Open Folder`, `Reset` (restores the selected file to its starter template)
- Chrome follows the Anki app theme (light/dark): native window, buttons and inputs; lines/cards use Anki's own subtle border and elevated-container colors, so switching Anki themes is picked up on reopen

## Import / Export (`.atheme` files)

One self-contained file: `theme.json` + all images/assets of that theme.

- **Export** — select a theme in the list, press `Export...`, choose where to save (default `~/<theme-id>.atheme`)
- **Import** — press `Import...`, pick a file; the importer gets everything the original had
- After import the theme is **activated immediately**, with a summary of what was installed
- Rules: never overwrites (identical files = skipped, different content = installed as a new copy), broken/dangerous paths are skipped per file without failing the whole bundle, newer-version bundles import best-effort with the skipped parts reported

Fine-grained settings (default opacity for newly created themes) at `Tools > Add-ons > Theme Store > Config`:

```json
{
  "active_theme": "",
  "opacity": 1.0
}
```

| key | value | meaning |
| --- | ----- | ------- |
| `active_theme` | theme id in `user_files/library/` or `""` | `""` = no background |
| `opacity` | `0.0 – 1.0` | default opacity for newly created themes |

## Layout

```
theme_store/
├── *.py             # code only — never writes outside user_files/ (except Anki's own config)
│   ├── __init__.py     # entry point (migrate -> web exports -> CSS hook -> menu)
│   ├── const.py        # ADDON id, paths, category slots
│   ├── library.py      # Theme Store model: packages, active theme, migrate, trash
│   ├── bundle.py       # .atheme export / import bundles
│   ├── styling.py      # background CSS generation + injection
│   ├── actions.py      # user actions (apply/restore/add/delete/folder/settings)
│   ├── dialog.py       # shim re-export (real code in dialog_* below)
│   ├── dialog_consts.py  # UI sizes/pages/spacing (no Qt)
│   ├── dialog_qss.py     # QSS/style helpers (Anki theme colors)
│   ├── dialog_widgets.py # small dialogs + preview/thumb helpers
│   ├── dialog_main.py    # SettingsDialog (library/detail pages)
│   ├── menu.py         # single Tools-menu entry opening the settings window
│   ├── config_store.py # read/write Anki config (active_theme id + defaults)
│   └── utils.py        # pure helpers (clamp, unique names, atomic write, path checks)
├── icons/              # bundled UI icons (e.g. Ko-fi symbol)
├── user_files/        # USER DATA, gitignored — survives add-on updates:
│   ├── library/        #   one folder per theme:
│   │   └── <theme-id>/ #     theme.json + bg/ + gear/ + css/ + preview/
│   └── .trash/         #   deleted themes rest here (recoverable)
├── themes/             # legacy v0.1 loose images, auto-migrated once
├── tests/              # pytest, no Anki install needed (aqt stubbed in conftest)
├── typings/            # aqt stubs for the editor (no Anki needed)
├── manifest.json / config.json / config.md
├── README.md / README.th.md / CHANGELOG.md / LICENSE
└── .gitignore / pyrightconfig.json
```

Storage rules: assets are referenced by **filename only** — the folder is
fixed by the slot (`background` -> `bg/`, `gear` -> `gear/`, ...), so a
manifest can never point outside its theme. Unknown asset/setting keys are
preserved, never dropped. Deletes move to `.trash/` instead of unlinking.

## How it works

1. `setWebExports("theme_store", r"user_files/library/.*")` lets Anki serve theme files via `/_addons/theme_store/user_files/library/<id>/bg/<file>` (stored under `user_files/`, so user themes survive add-on updates)
2. `gui_hooks.webview_will_set_content` injects `body::before { background-image: ... }` CSS into every page (Deck list / Overview / Reviewer / Congrats)
3. `z-index: -99` + `pointer-events: none` means it never covers buttons or breaks layouts
4. Switching themes = writing `active_theme`, then redrawing immediately (stays on the overview/review page to refresh it in place instead of jumping back to the deck list)

## Dev

```bash
python3 -m py_compile const.py utils.py config_store.py library.py bundle.py styling.py actions.py menu.py dialog.py dialog_consts.py dialog_qss.py dialog_widgets.py dialog_main.py
python3 -m pytest tests/ -q   # unit tests, no Anki install needed (aqt is stubbed)
```
Manual UI checklist (real Anki, fake Qt cannot catch layout): `MANUAL_TEST.md`.

Restart Anki after every code change (Anki loads add-ons only at startup).

### Editor setup (no Anki needed)

`from aqt import ...` shows a warning in editors because `aqt` only exists inside Anki.
This repo ships stubs at `typings/aqt/*.pyi` + `pyrightconfig.json` —
open this folder in VS Code and the warnings go away without installing Anki.
If you use a newer Anki API that isn't in the stubs yet, add it to the `.pyi` first.

## License

MIT — see [LICENSE](LICENSE)

## Support

The footer of any page has `About` and `Support` (Ko-fi cup icon) buttons opening the About box (version, Support button linking to https://ko-fi.com/A8T22BBACQ, credits). Donations are never tied to features.
