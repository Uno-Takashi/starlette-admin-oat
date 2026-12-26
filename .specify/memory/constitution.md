# starlette-admin-oat Constitution

## Core Principles

### I. starlette-admin Stays starlette-admin

The library restyles starlette-admin; it does not replace it. Block names, element ids, icon names, class roles and the class
names that core's own scripts look for stay intact, and so does Tabler's script. Only the shell, the login and the error
page are templates of this library. An application that knows nothing of it but `theme=OatTheme()` MUST render correctly
and keep working.

### II. The Compat Stylesheets Belong to No Design

`tabler-compat.css` and `widgets-compat.css` MUST read only variables that start with `--tblr-`, and MUST NOT contain a colour.
`tokens.css` is the only place where these get the values of Oat. Automated tests enforce this, so that a theme on
another library can take the two files as they are.

### III. Compatibility Is Proven, Not Claimed

A version of starlette-admin or Python is supported only while the tests run against it. What a new version of core brings is
found by comparison: blocks, icons, roles and class names of core are checked against ours. Version numbers are not
compared in the code. Nothing is reported as supported without a test.

### IV. Familiar and Documented

The theme is used the way starlette-admin describes for themes. Every option is described in `docs/`, a value that is not
valid stops the application with an error that names it, and limits are listed in `docs/limits.md`.

### V. Oat First

Our own templates use the plain HTML that Oat styles, and its tokens. Custom CSS is only written for markup that
starlette-admin or a widget generates and we cannot change. Colours always come from Oat's tokens, so options and dark mode
keep working.

### VI. Nothing Worse Than Before

The theme adds no request to another server, no fault that axe can find, and no script in a page beyond those of core. Text on
an accent has a contrast of at least 4.5:1. Values of options are checked before they reach a stylesheet.

## Technology Constraints

- Runtime dependency: starlette-admin only. Node.js is a development tool; the built files ship inside the wheel.
- `domain` is plain Python and MUST NOT import starlette-admin. An automated test enforces this.
- Third-party assets are vendored at pinned versions, with their licences in `THIRD_PARTY_NOTICES.md`.
- Code and templates of other admin themes are not copied.

## Development Workflow

- Work happens in the Dev Container. Specifications live in `specs/` (Spec Kit).
- Gates before a change is done: `ruff check`, `ruff format --check`, the parallel test suite (`pytest -n auto`), the version
  matrix (`nox`), and the browser tests in Chromium, Firefox and WebKit.
- Behaviour is tested through real requests to the example and in a browser; domain rules have fast unit tests.

## Governance

This constitution takes precedence over other conventions in the repository. Amendments are made in this file with a
version bump (major: a principle is removed or redefined; minor: one is added; patch: wording).

**Version**: 1.0.0 | **Ratified**: 2026-12-27 | **Last Amended**: 2026-12-27
