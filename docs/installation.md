# Installation

## Requirements

| | |
|---|---|
| starlette-admin | 1.0.5 or newer, below 2 |
| Python | 3.11, 3.12, 3.13, 3.14, 3.15 |

starlette-admin is the only dependency. The package is pure Python and is tested on Linux.

The styles use CSS nesting, `:has()`, `light-dark()`, relative colours and cascade layers. That means about Chrome 123,
Safari 18, Firefox 128 or newer. The browser tests run in the current Chromium, Firefox and WebKit, the engine of
Safari.

## Set up

Pass the theme to the admin. Nothing else changes, whatever ORM the application uses:

```python
from starlette_admin.contrib.sqla import Admin

from starlette_admin_oat import OatTheme

admin = Admin(engine, theme=OatTheme())
```

The theme serves its files from the address of the admin, together with those of starlette-admin. They are in a folder
of their own, `starlette_admin_oat/`. A file with the same path in the `static_dir` of an application, such as
`starlette_admin_oat/css/theme.css`, replaces the one of the theme. The version of the package is part of their
addresses, so browsers load them again after an update.

For other languages than English, install starlette-admin with its extra `i18n`, as without the theme:

```python
from starlette_admin.i18n import I18nConfig

admin = Admin(engine, theme=OatTheme(), i18n_config=I18nConfig(language_switcher=["en", "de", "fr"]))
```

## Own templates

`templates_dir` works as before. The names and the purpose of the blocks are those of starlette-admin. To change one
part of a page, extend the template of the theme:

```jinja
{% extends "@theme/layout.html" %}
{% block sidebar_footer %}<p>Version 4.2</p>{% endblock %}
```

An own stylesheet is in no cascade layer, so it wins over the theme without `!important`. Use the
[tokens](options.md#tokens) for its colours, and it follows the colour scheme.

The class names of Tabler and Bootstrap that starlette-admin itself uses have a style, such as `card`, `btn`, `badge`,
`row` and `d-flex`. Others do not: the stylesheet of Tabler is not loaded.
