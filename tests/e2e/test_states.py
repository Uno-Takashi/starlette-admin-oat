"""Every state of the example: no script fails, nothing covers a control, and axe finds nothing new.

axe checks what can be checked automatically of WCAG 2.1, levels A and AA.
"""

import re

import pytest
from axe_playwright_python.sync_playwright import Axe
from starlette_admin.theme import DefaultTheme
from states import STATES

OPTIONS = {"runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"], "resultTypes": ["violations"]}
# Faults in the markup of core or of a widget: rule, element, and a state that has it with the theme of core too
KNOWN = [
    ("aria-input-field-name", r"\.select2-selection", "edit"),
    ("aria-prohibited-attr", r'a\[data-bs-dismiss="alert"\]', "list-flash"),
    ("aria-prohibited-attr", r'span\[aria-label="#0f766e"\]', "list-samples"),
    # Select2 names its menu before the menu is there.
    ("aria-valid-attr-value", r"\.select2-selection", "edit-select2"),
    ("button-name", r"\.jsoneditor-refresh", "sample-text"),
    ("button-name", r"\.field-list-item", "sample-lists"),
    ("label", r"\.jsoneditor-frame", "sample-text"),
    ("label", r"\.input|\.field-(date|datetime|time)", "edit"),
    ("label", r"#links", "sample-lists"),
    ("label", r"#_\w+-delete", "sample-edit"),
    ("label", r"#title", "list-inline-edit"),
    ("link-name", r'a\[href\$="mailto:"\]', "list-samples"),
    ("scrollable-region-focusable", r"\.table-responsive", "import-preview"),
]

# Colours change slowly, and Safari starts with that some frames after a page is loaded. Firefox never ends what is in a
# closed <details>.
CALM = """async () => {
    const isMoving = ({ playState, effect }) => playState === 'running' && effect.target.checkVisibility();
    for (let quiet = 0, frames = 0; quiet < 5 && frames < 600; quiet++, frames++) {
        await new Promise(requestAnimationFrame);
        if (document.getAnimations().some(isMoving)) quiet = 0;
    }
}"""

# Controls with something else at their centre, unless it has opened above the page and can be seen. On a phone, the bar
# of the JSON editor is too narrow for its own buttons.
COVERED = """() => {
    const opened = '.modal.show, .modal-backdrop, .dropdown-menu.show, .select2-dropdown, .flatpickr-calendar, aside'
        + ', .popover, .inline-edit-popover, .tooltip, [data-drawer] .page';
    const isVisible = (element) => element.checkVisibility({ opacityProperty: true, visibilityProperty: true });
    const ignored = ':disabled, .disabled, [inert], .skip-link, .jsoneditor-menu';
    const covered = [];
    for (const control of document.querySelectorAll('a, button, summary, input, select, textarea')) {
        if (!isVisible(control) || control.closest(ignored)) continue;
        control.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
        const [{ x, y, width, height }] = control.getClientRects();
        // A widget keeps the real field as a single point.
        if (width <= 1) continue;
        const top = document.elementFromPoint(x + width / 2, y + height / 2);
        const isFree = control.contains(top) || top?.closest('label, a, button, .text-truncate')?.contains(control);
        if (!isFree && !(top?.closest(opened) && isVisible(top))) {
            covered.push([control.outerHTML.slice(0, 80), top?.outerHTML.slice(0, 80)]);
        }
    }
    return covered;
}"""

# What opens above the page, and what is on it
ABOVE = (
    ".modal-content, .dropdown-menu, .popover, .inline-edit-popover, .select2-dropdown, .flatpickr-calendar, "
    ".tooltip-inner"
)
SURFACES = "body, header, #sidebar, #sidebar > nav, .card, .form-control, .form-select, .select2-selection, .jsoneditor"
# How bright they are, from 0 (black) to 1 (white), and how opaque
LOOK = """(selector) => {
    const context = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true });
    return [...document.querySelectorAll(selector)]
        .filter((element) => element.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
        .map((element) => {
            context.clearRect(0, 0, 1, 1);
            context.fillStyle = getComputedStyle(element).backgroundColor;
            context.fillRect(0, 0, 1, 1);
            const [red, green, blue, alpha] = context.getImageData(0, 0, 1, 1).data;
            return [element.className || element.tagName, (0.3 * red + 0.6 * green + 0.1 * blue) / 255, alpha / 255];
        });
}"""


@pytest.fixture
def visit(request, watched, server):
    """`visit("list")` opens a state of `scripts/states.py`."""

    def visit(name):
        state = STATES[name]
        if name == "sample-text":
            request.getfixturevalue("editor")
        if state.path == "login":
            watched.goto(f"{server}/admin/login")
        else:
            request.getfixturevalue("goto")(state.path)
        if state.act:
            state.act(watched)
        watched.wait_for_load_state()
        watched.evaluate(CALM)
        return watched

    return visit


def faults(page) -> list[tuple[str, str]]:
    return [
        (violation["id"], " ".join(map(str, node["target"])))
        for violation in Axe().run(page, options=OPTIONS).response["violations"]
        for node in violation["nodes"]
    ]


def is_known(fault: tuple[str, str]) -> bool:
    return any(rule == fault[0] and re.search(element, fault[1]) for rule, element, _ in KNOWN)


CASES = [(name, 1280) for name, state in STATES.items() if state.on_desktop]
CASES += [(name, 390) for name, state in STATES.items() if state.on_phone]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize(("name", "width"), CASES)
def test_state(watched, visit, name, scheme, width):
    watched.set_viewport_size({"width": width, "height": 800})
    watched.emulate_media(color_scheme=scheme)
    page = visit(name)
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    assert [fault for fault in faults(page) if not is_known(fault)] == []
    assert page.evaluate(COVERED) == []
    above = page.evaluate(LOOK, ABOVE)
    assert [name for name, _, opacity in above if opacity < 1] == []
    # A tooltip has the colours of the other scheme. A surface that one can see through has none of its own.
    surfaces = [look for look in above + page.evaluate(LOOK, SURFACES) if look[0] != "tooltip-inner" and look[2] == 1]
    assert surfaces
    assert [look for look in surfaces if (look[1] < 0.5) != (scheme == "dark")] == []


@pytest.mark.parametrize("theme", [DefaultTheme()], ids=["core"])
@pytest.mark.parametrize(("rule", "element", "name"), KNOWN)
def test_core_has_the_known_faults_too(browser, watched, visit, rule, element, name):
    if browser.browser_type.name != "chromium":
        pytest.skip("The markup is the same in every browser.")
    # Only a narrow table has to scroll.
    watched.set_viewport_size({"width": 390, "height": 800})
    found = faults(visit(name))
    assert [fault for fault in found if fault[0] == rule and re.search(element, fault[1])], found
