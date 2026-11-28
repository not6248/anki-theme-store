# Theme Store

> **English** | [ภาษาไทย](README.th.md)

Background theme manager for Anki — pick a background image from the menu, add your own, and restore the default in one click.

> Images live in `user_files/library/<theme-id>/bg/`, one theme per folder. Never edits your card templates. Remove the add-on and everything is back to normal.

## Install (dev / sandbox)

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

## License

MIT — see [LICENSE](LICENSE)
