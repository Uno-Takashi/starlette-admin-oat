"""Pages on paper, and with the few colours of a contrast theme of the system."""

import base64

import pytest
from playwright.sync_api import expect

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


def test_icons_and_switches_in_forced_colours(goto):
    page = goto("book/edit?pk=1")
    page.emulate_media(forced_colors="active")
    if not page.evaluate("matchMedia('(forced-colors: active)').matches"):
        pytest.skip("This browser has no forced colours")

    def picture(locator) -> bytes:
        return locator.screenshot(animations="disabled")

    icons = [page.locator("[data-sidebar-toggle] > i"), page.locator(".select2-selection__arrow > b").first]
    for icon in icons:
        assert page.evaluate(COLOURS, base64.b64encode(picture(icon)).decode()) > 1
    switch = page.locator(".form-switch > input:enabled").first
    switch.set_checked(True)
    page.mouse.move(0, 0)
    on = picture(switch)
    switch.set_checked(False)
    page.mouse.move(0, 0)
    assert picture(switch) != on


def test_the_current_entry_of_the_menu_in_forced_colours(goto):
    page = goto("book/list")
    page.emulate_media(forced_colors="active")
    if not page.evaluate("matchMedia('(forced-colors: active)').matches"):
        pytest.skip("This browser has no forced colours")
    entry = page.locator("#sidebar a[aria-current=page]")
    edge = {**entry.bounding_box(), "width": 4}
    current = page.screenshot(clip=edge)
    entry.evaluate("(entry) => entry.removeAttribute('aria-current')")
    assert page.screenshot(clip=edge) != current
