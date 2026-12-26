"""Lists the class names of core's templates, scripts and class map that no stylesheet of the theme mentions.

    uv run python scripts/class_coverage.py

A new name here, after an update of starlette-admin, is markup that the theme may have to style. A test fails then. Look
at the element, and write a rule or add the name to `KNOWN`.
"""

import re
from pathlib import Path

import starlette_admin
from starlette_admin.theme import CoreClasses

import starlette_admin_oat

CORE = Path(starlette_admin.__file__).parent
THEME = Path(starlette_admin_oat.__file__).parent
OWN_TEMPLATES = {str(file.relative_to(THEME / "templates")) for file in (THEME / "templates").rglob("*.html")}

# Looked at, and nothing to do: hooks of core's scripts, names that Tabler has no rule for either, defaults of Oat, and
# the beginnings of names that a template completes.
KNOWN = frozenset(
    """
    action-item actions-selected-counter alert-description alert-dismissible alert-icon apex-chart badge-pill
    checkbox-cell column-visibility-toggle copy-to-clipboard dropdown-menu-end fa-lg field-boolean field-enum
    field-json field-list field-list-btn-add field-list-btn-remove field-list-item field-slug field-tags
    filter-group filter-group-add-group filter-group-add-row filter-group-children filter-group-logic
    filter-group-remove filter-row filter-row-field filter-row-op filter-row-remove filter-row-value
    filter-row-value-select filter-row-value-tags filter-row-value2 form-check-label form-fieldset-legend form-group
    g- has-validation inline-add-row inline-delete-btn inline-delete-value inline-edit-cancel inline-edit-save
    inline-rows inline-template input-group-flat list-container markdown nav-tabs row-action-item row-checkbox
    row-clickable sa-animate-icon sort-link stat-chart steps-counter tab-content table-vcenter template text-
    """.split()  # noqa: SIM905
)


def literal_classes() -> set[str]:
    found: set[str] = set()
    for file in (CORE / "templates").rglob("*.html"):
        if str(file.relative_to(CORE / "templates")) in OWN_TEMPLATES - {"base.html"}:
            continue
        text = re.sub(r"\{#.*?#\}", "", file.read_text(encoding="utf-8"), flags=re.DOTALL)
        for value in re.findall(r'class="((?:\{\{.*?\}\}|\{%.*?%\}|[^"])*)"', text, flags=re.DOTALL):
            found.update(re.sub(r"\{\{.*?\}\}|\{%.*?%\}", " ", value, flags=re.DOTALL).split())
    for file in (CORE / "static/js").glob("*.js"):
        for value in re.findall(r'(?:add|remove|toggle)Class\("([^"]+)"', file.read_text(encoding="utf-8")):
            found.update(value.split())
    roles = CoreClasses.classes | starlette_admin_oat.OatClasses.classes
    for value in roles.values():
        found.update(value.split())
    return found


def styled_classes() -> set[str]:
    files = [*(THEME / "static/css").rglob("*.css"), *(CORE / "static/css").glob("*.css")]
    names = set()
    for file in files:
        names.update(re.findall(r"\.(-?[a-zA-Z_][\w-]*)", file.read_text(encoding="utf-8")))
    return names


def uncovered() -> list[str]:
    return sorted(literal_classes() - styled_classes() - KNOWN)


if __name__ == "__main__":
    print(f"{len(literal_classes())} class names, new and not styled: {' '.join(uncovered()) or 'none'}")
