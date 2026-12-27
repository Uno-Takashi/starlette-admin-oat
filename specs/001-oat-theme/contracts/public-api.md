# Contract: Public API

Anything that is not listed here is internal and may change.

## `starlette_admin_oat.OatTheme`

All options are keywords and optional. Without any, the theme has Oat's own colours.

| Option | Type | Meaning |
|---|---|---|
| `accent` | `str` | A colour of Tailwind for buttons, links and focus rings |
| `base` | `str` | A colour of Tailwind for backgrounds, text and borders |
| `radius` | `str` | Corners as a CSS length |
| `tokens` | `{"light": {...}, "dark": {...}}` | Single tokens of Oat by name, such as `{"light": {"primary": "#0f766e"}}` |
| `color_scheme` | `"auto"`, `"light"`, `"dark"` | `"auto"` lets each user choose |

A value that cannot be used raises `ThemeError`, a `ValueError`.

`OatClasses` and `OatIcons` are the class map and the icon set, for subclasses. `get_class_map()` and `get_icon_set()`
return them.

## Templates

The blocks of core's `base.html`, `layout.html` and `login.html` keep their names and their purpose. A template of an
application can extend `@theme/base.html`, `@theme/layout.html` and `@theme/login.html`.

## Icons

`lu lu-NAME` for the names in `frontend/icons.txt`. The classes of Font Awesome that core brings along keep working.

## Tokens

The tokens that `docs/options.md` lists, as an option and as variables such as `var(--primary)` in the stylesheet of an
application. The variables `--tblr-*` and the stylesheets themselves are internal.
