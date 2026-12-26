# starlette-admin-oat

[![CI](https://github.com/Uno-Takashi/starlette-admin-oat/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Uno-Takashi/starlette-admin-oat/actions/workflows/ci.yml?query=branch%3Amain)
[![PyPI](https://img.shields.io/pypi/v/starlette-admin-oat)](https://pypi.org/project/starlette-admin-oat/)
[![Coverage](https://img.shields.io/endpoint?url=https://starlette-admin-oat.u-not.app/coverage/badge.json)](https://starlette-admin-oat.u-not.app/coverage/)

A theme for [starlette-admin](https://github.com/jowilf/starlette-admin), the admin of Starlette and FastAPI
applications, built on [Oat UI](https://oat.ink/), a very small library that styles plain HTML.

**Works in Chrome, Firefox and Safari.** The browser tests run in the engines of all three.

![A list with a menu for each row](docs/images/list.png)

- **Nothing to rewrite.** Views, fields, actions, widgets and plugins stay as they are. The theme is one argument.
- **starlette-admin only.** No other Python dependency, and no Node.js in your project: the stylesheets are in the package.
- **Light and dark.** The page follows the system, and each user can choose. It has its colours before it is drawn.
- **Light to load.** The stylesheets of Tabler are left out. Those of the theme are about 30 kB compressed, and no font
  comes from another server.
- **Eight languages.** All those of starlette-admin: English, Chinese (simplified and traditional), French, German,
  Portuguese, Russian and Turkish.
- **Tested versions.** starlette-admin 1.0.5 on Python 3.11 to 3.15.

**[Look at the preview](https://starlette-admin-oat.u-not.app/)**: the example as static pages, in all languages, light
and dark. Saving and running actions need a server, so they do nothing there.

## Installation

```bash
pip install starlette-admin-oat
```

Give the theme to the admin:

```python
from fastapi import FastAPI
from starlette_admin.contrib.sqla import Admin, ModelView

from starlette_admin_oat import OatTheme

app = FastAPI()
admin = Admin(engine, title="Bookshop", secret_key=SECRET_KEY, theme=OatTheme())
admin.add_view(ModelView(Book, icon="lu lu-book"))
admin.mount_to(app)
```

That is all. The colours are options:

```python
theme = OatTheme(accent="teal", base="slate", radius="0.5rem")
```

## What is in it

| | |
|---|---|
| **Look** | Oat's tokens on every page: lists, forms, details, dialogs, imports, the login and error pages |
| **Shell** | A sidebar that folds, a drawer on phones, menus for the user, the language, the time zone and the colours |
| **Fields** | All fields of starlette-admin, with Select2, flatpickr, TinyMCE and the JSON editor in the same style |
| **Dashboards** | All widgets of starlette-admin, such as figures, tables, tabs and charts |
| **Colours** | The 26 colours of Tailwind CSS by name, or single tokens. Text on an accent is always readable |
| **Icons** | [Lucide](https://lucide.dev/), as `lu lu-NAME` also for your views. Font Awesome still works |

![A dashboard](docs/images/dashboard.png)

![A form in dark mode](docs/images/form-dark.png)

## Documentation

- [Installation](docs/installation.md): requirements, plugins and own templates
- [Options](docs/options.md): colours, icons, colour scheme
- [How it works](docs/stylesheets.md): the stylesheets, and how another theme can use them
- [Limits](docs/limits.md): what looks different or is not included
- [Development](docs/development.md): the Dev Container, tests, architecture
- [Changelog](CHANGELOG.md)

## Licence

MIT. Oat, Lucide and the colour scales of Tailwind CSS are included; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). This project is not connected with Oat or starlette-admin.
