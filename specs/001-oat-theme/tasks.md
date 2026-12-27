# Tasks: Oat theme for starlette-admin

**Input**: spec.md, plan.md, research.md, contracts/public-api.md

**Tests**: requested by the user; each story includes them.

## Phase 1: Setup

- [x] T001 Package metadata and tool configuration in pyproject.toml, noxfile.py
- [x] T002 Dev Container in .devcontainer/
- [x] T003 Build of the vendored files in frontend/

## Phase 2: Foundational

- [x] T004 [P] Domain rules in src/starlette_admin_oat/domain/
- [x] T005 Theme class, class map and icons
- [x] T006 Example with every page, field and widget in example/
- [x] T007 [P] Unit tests, including the dependency rule, in tests/unit/

## Phase 3: User Story 1 - A themed admin with one argument (P1)

- [x] T008 [US1] Shell, login and error page in templates/, theme.css, shell.js and theme-init.js
- [x] T009 [US1] tokens.css, tabler-compat.css and widgets-compat.css
- [x] T010 [US1] Texts in the languages of core
- [x] T011 [US1] Page tests in tests/integration/, states with axe in tests/e2e/test_states.py

## Phase 4: User Story 2 - Core's scripts keep working (P1)

- [x] T012 [US2] Tests in tests/e2e/test_lists.py, in three engines

## Phase 5: User Story 3 - Colours from options (P2)

- [x] T013 [US3] Options in theme.py, with tests

## Phase 6: User Story 4 - The stylesheets serve another theme (P3)

- [x] T014 [US4] Contract tests in tests/unit/test_styles.py
- [x] T015 [US4] Use them in a second theme

## Phase 7: Repository

- [x] T016 Documents in README.md and docs/, compared with the code by a test
- [x] T017 Static preview in scripts/build_preview.py
- [x] T018 Workflows for CI and releases in .github/workflows/
