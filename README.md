# Theme Store

> **English** | [ภาษาไทย](README.th.md)

Background theme manager for Anki — pick a background image from the menu, add your own, and restore the default in one click.

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/A8T22BBACQ)

> Images live in `user_files/library/<theme-id>/bg/`, one theme per folder. Never edits your card templates. Remove the add-on and everything is back to normal.

## Install

Requires Anki 2.1.50 or newer. Download the latest source zip from
[Releases](https://github.com/not6248/anki-theme-store/releases), extract it
as `theme_store` into Anki's `addons21` folder, then restart Anki.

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

## License

MIT — see [LICENSE](LICENSE)
