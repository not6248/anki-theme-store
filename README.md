# Theme Store

> **English** | [ภาษาไทย](README.th.md)

Theme manager for Anki — install, customize, and share full themes: backgrounds, toolbars, icons, and custom CSS.

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/A8T22BBACQ)

> Images live in `user_files/library/<theme-id>/bg/`, one theme per folder. Never edits your card templates. Remove the add-on and everything is back to normal.

## Install

Requires Anki 2.1.50 or newer. Download `theme_store.ankiaddon` from the
latest [release](https://github.com/not6248/anki-theme-store/releases),
double-click it to install into Anki, then restart Anki.

### Install (dev / sandbox)

```bash
git clone https://github.com/not6248/anki-theme-store.git theme_store
ln -s "$PWD/theme_store" ~/anki-sandbox/data/addons21/theme_store
```

Then restart Anki (`~/anki-sandbox/run.sh`).

## Usage

`Tools > Theme Store...` opens the manager: the Library lists themes (click selects, double-click customizes), the theme page edits Background / toolbars / Gear / CSS. Nothing applies until you press `Apply Theme`.

## Import / Export (`.atheme` files)

`Export...` saves the selected theme to one file; `Import...` installs a file without applying it — click the theme to preview, then press `Apply`. Imports never overwrite — different content installs as a copy.

## Screenshots

<table>
  <tr>
    <td>Library<br><img src="screenshots/library.png" alt="Theme Store library"></td>
    <td>Background<br><img src="screenshots/detail-background.png" alt="Background section"></td>
    <td>Top toolbar<br><img src="screenshots/detail-top-toolbar.png" alt="Top toolbar section"></td>
  </tr>
  <tr>
    <td>Bottom toolbar<br><img src="screenshots/detail-bottom-toolbar.png" alt="Bottom toolbar section"></td>
    <td>Gear icon<br><img src="screenshots/detail-gear.png" alt="Gear icon section"></td>
    <td>CSS<br><img src="screenshots/detail-css.png" alt="CSS section"></td>
  </tr>
</table>

## Config

Settings at `Tools > Add-ons > Theme Store > Config`: `active_theme` (`""` = no background), `opacity` (default opacity for new themes).

```json
{
  "active_theme": "",
  "opacity": 1.0
}
```

## Development

`python3 -m pytest` runs the test suite (no Anki needed — `aqt` is stubbed).

### Release build (`.ankiaddon`)

AnkiWeb and double-click install expect a **flat** zip: `__init__.py` at the
root, no top-level folder ([docs](https://docs.ankiweb.net/addons/sharing)).
From the repo root (the `theme_store` folder itself):

```bash
rm -rf /tmp/ankiaddon && mkdir -p /tmp/ankiaddon/user_files/library
cp *.py manifest.json config.json config.md LICENSE README.md README.th.md /tmp/ankiaddon/
cp -r icons /tmp/ankiaddon/
cd /tmp/ankiaddon && zip -qr theme_store.ankiaddon * && unzip -l theme_store.ankiaddon
```

Ship runtime files only: no `tests/`, `typings/`, notes, caches, `__pycache__`,
or anything under `user_files/` (user data) and `themes/` (legacy).

## License

MIT — see [LICENSE](LICENSE)
