# Implementation Plan: Oat theme for starlette-admin

**Branch**: `001-oat-theme` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

A `BaseTheme` of starlette-admin with its own shell and login page. All other templates are core's; two stylesheets give
their class names a style, against Tabler's variables, which a map connects with Oat's tokens. Rules for colours are plain
Python. See [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.11 to 3.15; CSS and JavaScript without a build step for our own files

**Primary Dependencies**: starlette-admin 1.0.5 or newer, below 2. Vendored: @knadh/oat 1.1.1, Lucide 1.96, the colour scales of
Tailwind CSS 4.3. Development: uv, nox, ruff, Node.js

**Storage**: none of its own (interface state in `localStorage`)

**Testing**: pytest with pytest-xdist, Starlette's test client, Playwright and axe for browser tests, nox for the matrix

**Target Platform**: any ASGI deployment; current evergreen browsers

**Project Type**: library

**Constraints**: no request to another server; no Node.js for users

**Scale/Scope**: 5 templates, 5 stylesheets written by hand, 2 scripts, 4 user stories

## Project Structure

### Documentation (this feature)

```text
specs/001-oat-theme/
├── spec.md, plan.md, research.md, quickstart.md, tasks.md
├── checklists/requirements.md
└── contracts/public-api.md
```

### Source Code (repository root)

```text
src/starlette_admin_oat/
├── domain/          # rules; plain Python: colours, contrast, tokens
├── theme.py  classes.py  icons.py
├── templates/       # shell, login, error page
├── static/          # stylesheets and scripts
└── translations/    # texts that core does not have
frontend/            # the build of the vendored files (Node.js, development only)
example/             # every page, field and widget of core; also the preview and the browser tests
scripts/             # preview, screenshots, class names without a style, release
tests/
├── unit/            # domain, assets, contract of the stylesheets, documents, release
├── integration/     # requests against the example, translations, comparison with core
└── e2e/             # browser tests of the example and of the preview
```

**Structure Decision**: a single `src` layout package in the structure of the official theme template.
