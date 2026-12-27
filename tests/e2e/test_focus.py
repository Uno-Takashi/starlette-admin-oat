"""Whoever uses the keyboard sees where they are."""

import pytest
from states import STATES

# Core's viewer for JSON hides the focus of `.json-toggle`.
CONTROLS = (
    "a:not(.skip-link, .json-toggle), button:not([tabindex='-1']), input, select, textarea, summary, [tabindex='0']"
)
# The first control of each kind, such as `div.btn-list > button.btn.btn-ghost`
KINDS = """(controls) => {
    const kinds = new Map();
    const name = (element) => [element.localName, element.type, ...element.classList].filter(Boolean).join('.');
    for (const control of controls) {
        const kind = `${name(control.parentElement)} > ${name(control)}`;
        const { width, height } = control.getBoundingClientRect();
        if (control.checkVisibility({ visibilityProperty: true }) && !control.disabled && width > 1 && height > 1) {
            if (!kinds.has(kind)) kinds.set(kind, controls.indexOf(control));
        }
    }
    return [...kinds];
}"""
# Select2 marks the whole field.
PLACE = """(control) => {
    const { x, y, width, height } = (control.closest('.select2-container') ?? control).getBoundingClientRect();
    return [x, y, width, height];
}"""


@pytest.mark.parametrize("forced_colours", ["none", "active"])
@pytest.mark.parametrize(
    "state", ["login", "list", "list-samples", "import", "edit", "sample-edit", "sample-text", "detail"]
)
def test_the_focus_of_every_control_can_be_seen(goto, server, state, forced_colours):
    page = goto()
    page.emulate_media(forced_colors=forced_colours)
    if forced_colours == "active" and not page.evaluate("matchMedia('(forced-colors: active)').matches"):
        pytest.skip("This browser has no forced colours")
    if state == "login":
        page.context.clear_cookies()
    page = goto(STATES[state].path)
    # The editors add their controls late.
    page.wait_for_load_state("networkidle")
    if act := STATES[state].act:
        act(page)
        page.wait_for_timeout(300)
    scope = "#modal-import" if state == "import" else "body"
    page.add_style_tag(
        content="* { caret-color: transparent !important; transition: none !important; } .tooltip { display: none; }"
    )
    controls = page.locator(scope).locator(CONTROLS)
    kinds = controls.evaluate_all(KINDS)
    assert kinds
    # A key first: the browser shows the focus to those who use the keyboard.
    page.keyboard.press("Tab")
    unseen = []
    for kind, index in kinds:
        control = controls.nth(index)
        control.scroll_into_view_if_needed()
        x, y, width, height = control.evaluate(PLACE)
        clip = {"x": x - 6, "y": y - 6, "width": width + 12, "height": height + 12}
        page.evaluate("document.activeElement.blur()")
        before = page.screenshot(clip=clip)
        control.focus()
        if page.screenshot(clip=clip) == before:
            unseen.append(kind)
    assert unseen == []
