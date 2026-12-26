"""Every state of the screenshots: it can be reached, no script fails, and axe finds nothing new.

axe checks what can be checked automatically of WCAG 2.1, levels A and AA.
"""

import re

import pytest
from axe_playwright_python.sync_playwright import Axe
from screenshot import ON_MOBILE, STATES

OPTIONS = {"runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"], "resultTypes": ["violations"]}
# Rule and element. All of it is markup of core or of a widget, and fails with the theme of core too.
KNOWN = {
    "aria-input-field-name": r"\.select2-selection",
    "aria-prohibited-attr": r'a\[data-bs-dismiss="alert"\]|span\[aria-label="#0f766e"\]',
    # Select2 names its menu before the menu is there.
    "aria-valid-attr-value": r"\.select2-selection",
    "button-name": r"\.jsoneditor-refresh|\.field-list-item",
    # The visible fields of flatpickr and of lists, the boxes to delete a file, the editor in a cell, the JSON editor
    "label": r"\.(input|field-date|field-datetime|field-time)|#links|#_\w+-delete|#title|\.jsoneditor-frame",
    "scrollable-region-focusable": r"#import-preview-sample",
}

# Colours change slowly, and Safari starts with that some frames after a page is loaded.
CALM = """async () => {
    for (let quiet = 0; quiet < 5; quiet++) {
        await new Promise(requestAnimationFrame);
        if (document.getAnimations().some((animation) => animation.playState === 'running')) quiet = 0;
    }
}"""


def problems(page) -> list[tuple[str, str]]:
    page.wait_for_load_state("load")
    page.evaluate(CALM)
    found = [
        (violation["id"], " ".join(map(str, node["target"])))
        for violation in Axe().run(page, options=OPTIONS).response["violations"]
        for node in violation["nodes"]
    ]
    return [(rule, element) for rule, element in found if not re.search(KNOWN.get(rule, "(?!)"), element)]


# The same as in the pictures: the sidebar is always open on a wide window.
CASES = [(name, 1280) for name in STATES if name != "sidebar"] + [(name, 390) for name in STATES if name in ON_MOBILE]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize(("name", "width"), CASES)
def test_state(request, watched, server, name, scheme, width):
    watched.set_viewport_size({"width": width, "height": 800})
    watched.emulate_media(color_scheme=scheme)
    path, act = STATES[name]
    if name.startswith("login"):
        watched.goto(f"{server}/admin/{path}")
    else:
        request.getfixturevalue("goto")(path)
    if act:
        act(watched)
    assert watched.evaluate("document.documentElement.scrollWidth") <= width
    assert problems(watched) == []
