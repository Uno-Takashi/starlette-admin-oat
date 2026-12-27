# Research: Oat theme for starlette-admin

Facts were read from the released packages on 2026-12-26: starlette-admin 1.0.5 and @knadh/oat 1.1.1.

## R1. How much of core to replace

**Decision**: own templates for the shell, the login and the error page. Everything else stays core's, with Tabler's script
and without its stylesheets. Two stylesheets give the class names in core's markup a style.

**Rationale**: core has 91 templates, and its scripts look for elements in them. The class map of core covers buttons and a
few components, while many class names are literal in the markup. A name can be styled once and then holds for new
templates and for plugins too.

**Alternatives considered**: a copy of every template (rejected: each update of core would have to be repeated by hand); Tabler
with the colours of Oat (tried with the same example; rejected: it keeps Tabler's shapes and sizes, and loads about 70 kB
of stylesheets where this theme needs 30 kB).

## R2. Variables between the stylesheets and Oat

**Decision**: the compat stylesheets read only `--tblr-*`. `tokens.css` maps these to Oat's tokens.

**Rationale**: core's own stylesheets, such as the one for editors in cells, read the same names, so they follow without a
rule. Other themes can use the files with a map of their own.

## R3. Order of the stylesheets

**Decision**: Oat's layers, then `compat`, then `admin`. The rules for widgets are in no layer and linked last.

**Rationale**: with layers our rules win over Oat's whatever their specificity, and an application's stylesheet wins over all.
The stylesheets of Select2 and flatpickr are in no layer, so only rules without one can change them.

## R4. Icons

**Decision**: Lucide as CSS masks, about 130 of them: those of core's vocabulary and those that applications often want.

**Rationale**: core draws an icon as `<i class="...">`, so it has to come from CSS. All 1900 would be about 700 kB. Font Awesome
stays linked, because applications name its classes; its fonts are only loaded when a glyph is used.

## R5. Dark mode

**Decision**: a script in the head sets the scheme before the page is drawn, as `data-theme` for Oat and `data-bs-theme` for
core's scripts and widgets.

**Rationale**: core has a fixed mode from its settings. Oat follows the system by itself, but charts and TinyMCE have to be told.

## R6. Versions

**Decision**: starlette-admin from 1.0.5, below 2; every Python that it supports.

**Rationale**: the interface for themes belongs to starlette-admin 1, and a narrower limit would keep projects from
updating. What could break is found by tests: blocks, icons,
roles and class names of core are compared with ours. The theme was also tried with
[starlette-admin#928](https://github.com/jowilf/starlette-admin/pull/928), the update of core to Tabler 1.7: all tests and
states passed.

## R7. Accessibility

**Decision**: axe runs on every state, and faults from core's markup are listed by rule and element.

**Rationale**: they fail with core's own theme too, and hiding a whole rule would also hide our own faults.
