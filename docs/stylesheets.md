# How it works

The pages of starlette-admin are written for [Tabler](https://tabler.io/), which builds on Bootstrap. This theme does not
copy them:

- **The shell and the login page** are templates of the theme, in plain HTML that Oat styles.
- **All other pages** are those of starlette-admin. Their markup, and so the markup of plugins, keeps Tabler's class
  names.
- **Tabler's script stays.** Menus, dialogs and tooltips work as before. Its stylesheets are left out.

An update of starlette-admin therefore reaches the pages without a change here, as long as it uses class names that
have a style. A test finds new ones.

## The files

| File | What it is | Layer |
|---|---|---|
| `vendor/oat.min.css` | Oat, unchanged | `theme`, `base`, `components`, `animations`, `utilities` |
| `tokens.css` | Oat's tokens under the names of Tabler | `theme`, `base` |
| `tabler-compat.css` | The class names of Tabler and Bootstrap that starlette-admin uses | `compat`, `compat-utilities` |
| `colors.css` | The names of colours and buttons that the documentation of starlette-admin offers for widgets and actions | `compat`, `compat-utilities` |
| `theme.css` | The shell and the login page | `admin` |
| `lucide.css` | The icons | `base` |
| `widgets-compat.css` | Select2, flatpickr, the JSON viewer and editor, ApexCharts, TinyMCE | none |

From weak to strong the layers are Oat's, `compat`, `compat-utilities`, `admin`. The utilities, such as `p-0`, win over a
component. The stylesheets of the widgets are in no layer, so the rules for them are in none either and come last.

## For another theme

`tabler-compat.css` and `widgets-compat.css` know nothing of Oat. They read only variables that start with `--tblr-`, and
`tokens.css` is the only file that gives these a value:

```css
:root {
  --tblr-body-color: var(--foreground);
  --tblr-bg-surface: var(--card);
  --tblr-primary: var(--primary);
}
```

A theme on another library takes the two files as they are and writes its own map. Tests keep this up: no other
variable may be read, every one that is read without a fallback has to be in the map, and no colour is written down in the
two files. They are not part of the public interface yet, so copy them at a version.

The same two files are in [starlette-admin-basecoat](https://github.com/Uno-Takashi/starlette-admin-basecoat) and
[starlette-admin-beercss](https://github.com/Uno-Takashi/starlette-admin-beercss), so a change of one belongs into all of them.

## Why not a copy of every template

There are more than 80 templates in starlette-admin. A copy of each would look closer to Oat in a few places, but every
update of starlette-admin would have to be repeated by hand, and plugins with templates of their own would not fit. The
other way, Tabler with only the colours of Oat, keeps Tabler's shapes and loads twice as much. The reasons are in
[research.md](../specs/001-oat-theme/research.md).
