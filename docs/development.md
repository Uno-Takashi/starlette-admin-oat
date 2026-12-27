# Development

## Set up

Everything runs in the Dev Container. It has uv, every supported Python, Node.js and the browsers.

```bash
devcontainer up --workspace-folder .
devcontainer exec --workspace-folder . bash
```

In VS Code: "Reopen in Container". The commands below are run inside.

## The example

```bash
uv run python example/app.py
ACCENT=teal BASE=slate RADIUS=0.5rem uv run python example/app.py
```

Open http://localhost:8000/admin/ and sign in as `admin` with the password `admin`. `app.py` is a library of books;
`gallery.py` has the fields and widgets that the library does not need. Together they show every page, field and widget
of starlette-admin.

VS Code forwards the port of the container. Without VS Code, run the command outside the container; it needs only uv.

## A preview without a server

```bash
uv run python scripts/build_preview.py build/preview
```

Open `build/preview/index.html` in a browser. It has the lists, forms and dashboards of the example as static pages, in
eight languages. The first three objects of each list have pages (`--objects`). Saving, running actions, filters and
searching in a list need a server. CI publishes the same folder on
<https://starlette-admin-oat.u-not.app/> once all tests on `main` have passed.

## Tests

| Command | |
|---|---|
| `uv run pytest -m "not e2e"` | Without a browser, in parallel with pytest-xdist |
| `uv run pytest -n0 -k name` | One test, without parallel processes, for debugging |
| `uv run pytest tests/e2e -n 4 --dist load` | The browser tests in Chromium |
| `E2E_BROWSER=firefox uv run pytest tests/e2e -n 4 --dist load` | In another browser: `firefox` or `webkit`, the engine of Safari |
| `uv run nox` | Every supported Python, the lowest versions, the wheel and the source archive |
| `uv run nox -s tests-3.14` | One Python |
| `uv run nox -s lowest` | The lowest versions that `pyproject.toml` allows |
| `uv run nox -s coverage` | One coverage report from all versions that `nox` has run, in `build/coverage` |
| `uv run nox -s e2e` | The browser tests in Chromium, Firefox and WebKit |
| `uv run nox -s options` | Every state of the pages with other colours than the default ones |
| `uv run nox -s package` | The wheel with nothing but starlette-admin |
| `uv run nox -s sdist` | The tests in the unpacked source archive |
| `uv run ruff check . && uv run ruff format --check .` | Style |

CI runs all of them. It fails when the tests without a browser reach less than 95 % of the lines and branches. The
[report of `main`](https://starlette-admin-oat.u-not.app/coverage/) is published with the preview.

The browser tests go through about 40 states of the pages, named in `scripts/states.py`, light and dark, and the important
ones also on a phone. Each fails when a script reports an error, when the page is wider than its window, when something
covers a control, when a surface has the other colour scheme, and when [axe](https://github.com/dequelabs/axe-core) finds
a fault that starlette-admin's own theme does not have.

TinyMCE comes from cdn.jsdelivr.net. Only the tests of the editor load it, and they are skipped when that server does not
answer.

CI also looks for keys and tokens in the whole history with [gitleaks](https://github.com/gitleaks/gitleaks). To check
before a push, run it outside the container:

```bash
docker run --rm -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1 git /repo --config /repo/.gitleaks.toml --redact
```

## Pictures

```bash
uv run python scripts/screenshot.py artifacts/after --only list,edit
ACCENT=rose uv run python scripts/screenshot.py artifacts/rose
uv run python scripts/screenshot.py artifacts/core --theme core    # Tabler, to compare
```

The script takes the states of the browser tests, and fails when a page has a problem. If a change alters the look, look
at the pictures, and add them to the pull request as an artifact.

## Assets

Oat's stylesheet, the icons, the colour scales and `THIRD_PARTY_NOTICES.md` are built from npm packages and committed, so
that users need no Node.js.

```bash
npm --prefix frontend run build
npm --prefix frontend run check   # fails when the committed files are out of date
```

Build after a change of a version in `frontend/package.json`, of `frontend/icons.txt`, or of the icons in
`src/starlette_admin_oat/icons.py`. The other stylesheets are written by hand and need no build.

## Translations

`src/starlette_admin_oat/translations/` contains only the texts that starlette-admin does not translate itself. Add new
texts to every `admin.po` by hand and compile them:

```bash
uv run pybabel compile -d src/starlette_admin_oat/translations -D admin
```

A test names every text without a translation, and fails when a compiled file is out of date.

## Architecture

```text
src/starlette_admin_oat/
  domain/         rules in plain Python: colours, contrast, tokens
  theme.py        OatTheme, the class for `Admin(theme=...)`
  classes.py      class names for the roles of starlette-admin
  icons.py        icons for the names of starlette-admin
  templates/      the shell, the login and the error page
  static/…/css/   see "How it works"
  static/…/js/    colour scheme before the page is drawn; sidebar, menus of the shell
  translations/   texts that starlette-admin does not have
```

`domain` does not import starlette-admin; a test makes sure of that. [How it works](stylesheets.md) describes the
stylesheets and their order.

## Changes

Specifications are kept in `specs/` ([Spec Kit](https://github.com/github/spec-kit)), and the principles in the
[constitution](../.specify/memory/constitution.md). Every change is a small pull request with an entry under
`## Unreleased` in `CHANGELOG.md` if users notice it. A new option needs a test and a line in these documents.

Two skills for Claude Code hold the steps of regular work: `/maintenance` updates the dependencies, the actions and the
assets, and `/release` publishes a version. Both ask before anything is published.

## A new version of starlette-admin

1. `uv lock --upgrade-package starlette-admin && uv sync`, then run all tests. They fail when a template has a new block,
   when the icons or roles have new names, and when the markup has a class name without a style.
2. `uv run python scripts/class_coverage.py` lists those class names. Style them in `tabler-compat.css`, or add them to
   `KNOWN` in the script when there is nothing to do.
3. Take pictures before and after, in light and dark, and look at them.
4. Change the version in `README.md` and `docs/`.

## A release

`.github/workflows/release.yml` publishes to PyPI. It uses
[trusted publishing](https://docs.pypi.org/trusted-publishers/), so there is no token to keep. PyPI has to know the workflow
once: under [*Publishing*](https://pypi.org/manage/account/publishing/) in the account, add a pending publisher.

| Field | Value |
|---|---|
| PyPI Project Name | `starlette-admin-oat` |
| Owner | `Uno-Takashi` |
| Repository name | `starlette-admin-oat` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

For trials, do the same on [TestPyPI](https://test.pypi.org/manage/account/publishing/) with the environment `testpypi`.

1. Every pull request adds what users notice to `CHANGELOG.md`, under `## Unreleased`. This text becomes the notes of the
   release.
2. When CI on `main` has passed, open *Actions*, *Release*, *Run workflow* on GitHub, and choose the next version:

   | Choice | 1.2.3 becomes | For |
   |---|---|---|
   | `patch` | 1.2.4 | Fixes |
   | `minor` | 1.3.0 | Something new |
   | `major` | 2.0.0 | Users have to change something |

   The same from a terminal: `gh workflow run release.yml -f bump=minor -f target=PyPI`. With the target `nowhere` it is a
   rehearsal that only builds and checks, and `TestPyPI` is for trials.

The workflow writes the version into `src/starlette_admin_oat/__init__.py`, dates the entry of the changelog, builds the
package and installs it in an empty environment. Then it commits and tags the version on `main`, uploads the files to
PyPI and publishes the release on GitHub. Up to the commit nothing has changed, so a run that stops there can simply be
started again. After it, use *Re-run failed jobs*. A version on PyPI cannot be replaced, only followed by the next one.
