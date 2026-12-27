"""Pages on paper, and with the few colours of a contrast theme of the system."""

import base64

import pytest
from playwright.sync_api import expect
from states import STATES

# The contrast of each text with white paper, for those that do not bring their own background.
CONTRASTS = """() => {
    const context = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
    const luminance = (color) => {
        context.fillStyle = color;
        context.fillRect(0, 0, 1, 1);
        const [r, g, b] = [...context.getImageData(0, 0, 1, 1).data].map((value) => {
            const part = value / 255;
            return part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    return [...document.querySelectorAll('main :is(h1, h2, th, td, label, p, dt, dd, a)')]
        .filter((element) => element.innerText.trim() && getComputedStyle(element).printColorAdjust !== 'exact')
        .map((element) => 1.05 / (luminance(getComputedStyle(element).color) + 0.05));
}"""
# The number of colours in a picture
COLOURS = """async (picture) => {
    const image = new Image();
    image.src = `data:image/png;base64,${picture}`;
    await image.decode();
    const canvas = Object.assign(document.createElement('canvas'), { width: image.width, height: image.height });
    const context = canvas.getContext('2d');
    context.drawImage(image, 0, 0);
    return new Set(new Uint32Array(context.getImageData(0, 0, image.width, image.height).data.buffer)).size;
}"""


@pytest.mark.parametrize("path", ["book/list", "book/detail?pk=1", "book/edit?pk=1"])
def test_a_dark_page_is_light_on_paper(goto, path):
    page = goto(path)
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name="Dark").click()
    # What a browser does when it prints
    page.evaluate("dispatchEvent(new Event('beforeprint'))")
    # For the colours of an option, and for those of the charts
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "light")
    page.emulate_media(media="print")
    contrasts = page.evaluate(CONTRASTS)
    assert contrasts
    assert min(contrasts) >= 4.5
    page.emulate_media(media="screen")
    page.evaluate("dispatchEvent(new Event('afterprint'))")
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")


def test_paper_has_no_empty_column(goto):
    page = goto("book/list")
    page.emulate_media(media="print")
    expect(page.locator("#sidebar")).to_be_hidden()
    expect(page.locator("[data-sidebar-toggle]")).to_be_hidden()
    box = page.locator("main").bounding_box()
    assert (box["x"], box["width"]) == (0, 1280)


def test_pictures_and_filled_parts_are_on_paper(goto):
    """Browsers print a background only if the page asks for that. An icon, a badge and a switch are nothing else."""
    page = goto("book/edit?pk=1")
    page.emulate_media(media="print")
    left_out = """() => [...document.querySelectorAll('main *')].flatMap((element) =>
        [null, '::before', '::after'].map((part) => [element.className, part, getComputedStyle(element, part)])
    ).filter(([, part, style]) => (!part || style.content !== 'none') && style.printColorAdjust !== 'exact')
     .filter(([, , style]) => style.maskImage !== 'none')
     .map(([name, part]) => `${name} ${part ?? ''}`)"""
    assert page.evaluate(left_out) == []
    for name in [".btn-primary", ".form-switch > input"]:
        expect(page.locator(name).first).to_have_css("print-color-adjust", "exact")


@pytest.fixture
def forced(goto):
    """`forced("book/list")` opens a page with forced colours."""

    def forced(path: str):
        page = goto(path)
        page.emulate_media(forced_colors="active")
        if not page.evaluate("matchMedia('(forced-colors: active)').matches"):
            pytest.skip("This browser has no forced colours")
        return page

    return forced


def colours(page, picture: bytes) -> int:
    return page.evaluate(COLOURS, base64.b64encode(picture).decode())


def test_icons_and_switches_in_forced_colours(forced):
    page = forced("book/edit?pk=1")

    def picture(locator) -> bytes:
        return locator.screenshot(animations="disabled")

    icons = [page.locator("[data-sidebar-toggle] > i"), page.locator(".select2-selection__arrow > b").first]
    for icon in icons:
        assert colours(page, picture(icon)) > 1
    group = page.locator("#sidebar summary").bounding_box()
    arrow = {**group, "x": group["x"] + group["width"] - 32, "width": 28}
    assert colours(page, page.screenshot(clip=arrow)) > 1
    switch = page.locator(".form-switch > input:enabled").first
    switch.set_checked(True)
    page.mouse.move(0, 0)
    on = picture(switch)
    switch.set_checked(False)
    page.mouse.move(0, 0)
    assert picture(switch) != on


@pytest.mark.parametrize("kind", ["type=checkbox", "type=radio", "type=checkbox role=switch"])
def test_a_box_of_an_own_page_in_forced_colours(forced, kind):
    page = forced("widgets")
    page.locator("main").evaluate("(main, box) => main.insertAdjacentHTML('afterbegin', box)", f"<input {kind} id=own>")
    box = page.locator("#own")
    off = box.screenshot()
    box.evaluate("(box) => { box.checked = true; }")
    assert box.screenshot() != off


def test_the_box_of_the_json_editor_in_forced_colours(forced):
    page = forced(STATES["sample-text"].path)
    STATES["sample-text"].act(page)
    page.locator(".jsoneditor-expand-all").click()
    box = page.locator(".jsoneditor input[type=checkbox]")
    on = box.screenshot()
    assert colours(page, on) > 1
    box.click()
    page.mouse.move(0, 0)
    assert box.screenshot() != on


def test_the_icons_of_the_json_editor_in_forced_colours(forced):
    page = forced(STATES["sample-text"].path)
    STATES["sample-text"].act(page)
    x, y, width, height = page.locator(".jsoneditor-expand-all").bounding_box().values()
    inside = {"x": x + 4, "y": y + 4, "width": width - 8, "height": height - 8}
    assert colours(page, page.screenshot(clip=inside)) > 1


def test_the_current_entry_of_the_menu_in_forced_colours(forced):
    page = forced("book/list")
    entry = page.locator("#sidebar a[aria-current=page]")
    edge = {**entry.bounding_box(), "width": 4}
    current = page.screenshot(clip=edge)
    entry.evaluate("(entry) => entry.removeAttribute('aria-current')")
    assert page.screenshot(clip=edge) != current


@pytest.mark.parametrize(
    ("path", "state", "current"),
    [
        ("book/list", None, ".page-item.active > .page-link"),
        ("sample/edit?pk=1", None, ".nav-tabs .nav-link.active"),
        ("book/edit?pk=1", "edit-select2", ".select2-results__option--highlighted"),
        ("book/edit?pk=2", "edit-calendar", ".flatpickr-calendar.open .selected"),
    ],
)
def test_what_is_current_has_the_forced_colours_for_that(forced, path, state, current):
    page = forced(path)
    if state:
        STATES[state].act(page)
    colours = """(current) => {
        const filled = document.createElement('i');
        filled.style = 'color: HighlightText; background: Highlight; forced-color-adjust: none';
        document.body.append(filled);
        return [current, filled].map((element) => {
            const { color, backgroundColor } = getComputedStyle(element);
            return [color, backgroundColor];
        });
    }"""
    current, filled = page.locator(current).first.evaluate(colours)
    assert current == filled


@pytest.mark.parametrize(
    ("state", "opened"),
    [
        ("home-menu", ".dropdown-menu.show"),
        ("list-modal", ".modal.show .modal-content"),
        ("list-inline-edit", ".inline-edit-popover"),
        ("edit-select2", ".select2-dropdown"),
        ("edit-calendar", ".flatpickr-calendar.open"),
        ("sample-help", ".popover"),
    ],
)
def test_what_opens_has_an_edge_in_forced_colours(forced, state, opened):
    page = forced(STATES[state].path)
    STATES[state].act(page)
    page.wait_for_timeout(300)
    box = page.locator(opened).bounding_box()
    for part in (0.3, 0.5, 0.7):
        across = {"x": box["x"] - 2, "y": box["y"] + part * box["height"], "width": 4, "height": 1}
        assert colours(page, page.screenshot(clip=across)) > 1
