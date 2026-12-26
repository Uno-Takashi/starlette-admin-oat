# Contract: Public API

Anything not listed here is internal and may change.

## Python

| Module | Names |
|---|---|
| `starlette_admin_oat` | `OatTheme`, `OatIcons`, `OatClasses`, `ThemeError` |

`OatTheme` options: `accent`, `base`, `radius`, `tokens`, `color_scheme`.

The entry point `oat` in the group `starlette_admin.themes` is `OatTheme`.

## Templates

The names of the blocks are those of starlette-admin. A template of an application can extend `@theme/layout.html`,
`@theme/login.html` and `@theme/base.html`.

## Stylesheets

- The tokens of Oat by name, as listed in `docs/options.md`.
- The names of the icons in `frontend/icons.txt`, as `lu lu-NAME`.

The variables `--tblr-*` and the compat stylesheets are not part of this contract yet.
