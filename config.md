# Theme Store — config reference

Edit via **Tools → Add-ons → Theme Store → Config** (or edit `config.json` directly).

| key | value | meaning |
| --- | --- | --- |
| `active_theme` | theme id, e.g. `"sunset"` | installed theme in use (`""` = default, no background) |
| `opacity` | `0.0 – 1.0` | default opacity for newly added themes |
| `theme` | legacy v0.1 key, read once for migration | do not set; migrated to `active_theme` on startup, then ignored |

Per-theme settings (including opacity) live in each theme's own
`user_files/library/<id>/theme.json`, so every theme remembers its own look.
