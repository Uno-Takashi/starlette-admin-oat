# Feature Specification: Oat theme for starlette-admin

**Feature Branch**: `001-oat-theme`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "A theme for starlette-admin (1.0.5 or newer) in the design of Oat UI. Own shell and login,
keep Tabler's JavaScript, drop Tabler's CSS, Oat's CSS plus compat stylesheets that are written only against `--tblr-*`
names, so that other themes can use them later." Later: "Finish the repository, with the Django themes as reference."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A themed admin with one argument (Priority: P1)

A developer passes the theme to `Admin`, and every page has the new look, without a change to a view.

**Why this priority**: it is the product; everything else builds on it.

**Independent Test**: open every page, field and widget of starlette-admin in an example that uses no name of this package
but the theme.

**Acceptance Scenarios**:

1. **Given** an application with ordinary views, **When** the theme is passed to `Admin`, **Then** the login, list, detail,
   create, edit, import, dashboard and error pages render in the theme and keep working.
2. **Given** a visitor whose system prefers dark mode, **When** a page loads, **Then** it is dark from the first paint; the
   menu overrides this and the choice is remembered.
3. **Given** a phone, **When** a page loads, **Then** the navigation is a drawer behind a button, and the page itself does not
   scroll sideways.

### User Story 2 - Core's scripts keep working (Priority: P1)

An editor edits cells in a list, filters, chooses relations, runs actions and imports files as with core's own theme.

**Why this priority**: a theme that breaks a function is of no use.

**Independent Test**: do each of these in a browser, in three engines.

**Acceptance Scenarios**:

1. **Given** an action with a confirmation, **When** it is confirmed, **Then** it runs, and its message is shown.
2. **Given** a form with mistakes, **When** it is sent, **Then** each error is at its field.

### User Story 3 - Colours from options (Priority: P2)

A developer chooses an accent, a base colour, the corners and single tokens, or fixes the colour scheme.

**Why this priority**: the first thing teams adapt.

**Independent Test**: set each option and look for its effect.

**Acceptance Scenarios**:

1. **Given** a named accent, **When** a page loads, **Then** buttons and links use it in both modes, with readable text.
2. **Given** a value that is not a colour, **When** the application starts, **Then** it stops with an error that names it.

### User Story 4 - The stylesheets serve another theme (Priority: P3)

The author of a theme on another library takes the two compat stylesheets and writes a map of tokens.

**Why this priority**: planned, not needed by users of this theme.

**Independent Test**: tests read the two files and refuse any variable that is not Tabler's, and any colour.

### Edge Cases

- A template of the application extends a block of the layout: every block of core still exists.
- An update of core adds an icon, a block or a class name: a test names it.
- A token contains `</style>`: refused.
- Private windows without storage: the choice of the colours lasts until the next page.
- A menu of relations near the edge of the window: the page does not get wider.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every page, field and widget of starlette-admin MUST be themed without a change to views.
- **FR-002**: Light, dark and system modes MUST be available, remembered, and applied before the first paint.
- **FR-003**: Tabler's stylesheets MUST NOT be loaded; Tabler's script MUST stay.
- **FR-004**: The compat stylesheets MUST read only `--tblr-*` variables and contain no colour.
- **FR-005**: Blocks, icon names and class roles of core MUST all be present.
- **FR-006**: Accent, base, radius, tokens and colour scheme MUST be options, checked when the application starts.
- **FR-007**: The theme MUST add no request to another server.
- **FR-008**: Texts of the theme MUST be translated into every language of core.
- **FR-009**: The package MUST be installable without Node.js and with no dependency but starlette-admin.
- **FR-010**: The documents MUST describe every option and state what is not included.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer gets the theme with one argument, in under 5 minutes.
- **SC-002**: The test suite passes on every supported Python, and the browser tests in the engines of Chrome, Firefox and
  Safari.
- **SC-003**: axe finds no fault of WCAG 2.1 A and AA in any state that comes from the markup or colours of the theme.
- **SC-004**: The stylesheets and scripts of the theme are under 35 kB compressed.

## Assumptions

- Supported versions are starlette-admin 1.0.5 and newer, below 2, on the Python versions that it supports itself.
- Tests run on Linux only.
- Styles for plugins, languages from right to left and a strict Content Security Policy are out of scope and named in
  `docs/limits.md`.
