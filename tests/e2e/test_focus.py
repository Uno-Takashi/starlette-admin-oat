"""Whoever uses the keyboard sees where they are."""

import pytest

CONTROLS = "a:not(.skip-link), button, input, select, textarea, summary, [tabindex='0']"
# The first control of each kind, such as `button.btn.btn-ghost`
KINDS = """(controls) => {
    const kinds = new Map();
    for (const control of controls) {
        const kind = [control.localName, control.type, ...control.classList].filter(Boolean).join('.');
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


def open_import(page) -> None:
    page.click("[data-bs-target='#modal-import']")
    page.wait_for_selector("#modal-import.show")


@pytest.mark.parametrize(
    "path", ["login", "book/list", "tag/list", "book/edit?pk=1", "sample/edit?pk=1", "book/detail?pk=1"]
)
def test_the_focus_of_every_control_can_be_seen(goto, server, path):
    page = goto()
    if path == "login":
        page.context.clear_cookies()
    page = goto(path)
    # The editors add their controls late.
    page.wait_for_load_state("networkidle")
    scope = "body"
    if path == "tag/list":
        open_import(page)
        scope = "#modal-import"
    page.add_style_tag(content="* { caret-color: transparent !important; transition: none !important; }")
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
