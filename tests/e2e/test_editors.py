"""Menus and dialogs of the editors. They are at the end of the page, outside of their editor."""

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect

# What to click, and what opens
PARTS = {
    "TinyMCE, menu": ([".tox-mbtn:has-text('Format')", ".tox-collection__item:has-text('Blocks')"], ".tox-menu"),
    "TinyMCE, dialog": ([".tox-mbtn:has-text('View')", ".tox-collection__item:has-text('Source')"], ".tox-dialog"),
    "JSON, node": ([".jsoneditor-contextmenu-button >> nth=1"], ".jsoneditor-contextmenu .jsoneditor-menu"),
    "JSON, menu": ([".jsoneditor-modes button"], ".jsoneditor-contextmenu .jsoneditor-menu"),
    "JSON, sort": ([".jsoneditor-sort"], ".jsoneditor-modal"),
    "JSON, transform": ([".jsoneditor-transform"], ".jsoneditor-modal"),
}
# 0 is black, 1 is white. What has no background shows the one behind it.
BRIGHTNESS = """(elements) => elements.map((element) => {
    const canvas = document.createElement('canvas').getContext('2d');
    const paint = (colour) => {
        canvas.fillStyle = colour;
        canvas.fillRect(0, 0, 1, 1);
        return canvas.getImageData(0, 0, 1, 1).data;
    };
    let data = paint(getComputedStyle(element).backgroundColor);
    while (!data[3]) data = paint(getComputedStyle(element = element.parentElement).backgroundColor);
    return (data[0] + data[1] + data[2]) / 765;
})"""


@pytest.fixture
def opened(goto, editor):
    def opened(name: str, scheme: str = "light"):
        page = goto("sample/edit?pk=1", scheme)
        page.click("[role=tab]:has-text('Text and data')")
        # The stylesheets of the editor come after the editor.
        page.wait_for_load_state("networkidle")
        clicks, part = PARTS[name]
        for control in clicks:
            page.click(control)
        page.wait_for_selector(part)
        return page

    return opened


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("name", PARTS)
def test_the_colours_of_the_page(opened, name, scheme):
    page, part = opened(name, scheme), PARTS[name][1]
    brightness = page.locator(f"{part}, {part} :is(select, textarea)").evaluate_all(BRIGHTNESS)
    assert all(value < 0.2 if scheme == "dark" else value > 0.8 for value in brightness), brightness
    result = Axe().run(page, context=part, options={"runOnly": ["color-contrast"]})
    assert [node["html"] for violation in result.response["violations"] for node in violation["nodes"]] == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_menu_bar_looks_like_the_toolbar(opened, scheme):
    page = opened("TinyMCE, menu", scheme)
    [menu, tools] = page.locator(".tox-menubar, .tox-toolbar-overlord").evaluate_all(BRIGHTNESS)
    assert menu == tools
    colour = "(control) => getComputedStyle(control).backgroundColor"
    entry = page.locator(".tox-mbtn--active").evaluate(colour)
    page.keyboard.press("Escape")
    button = page.locator(".tox-tbtn[title=Bold]")
    button.hover()
    assert entry == button.evaluate(colour)


def test_the_page_behind_a_dialog_is_darker(opened):
    assert opened("TinyMCE, dialog", "dark").locator(".tox-dialog-wrap__backdrop").evaluate_all(BRIGHTNESS) == [0]


def test_the_title_of_a_dialog_covers_nothing(opened):
    dialog = opened("JSON, sort").locator(".jsoneditor-modal")
    title = dialog.locator(".pico-modal-header").bounding_box()
    assert title["y"] + title["height"] <= dialog.locator("form").bounding_box()["y"]


def test_the_entries_of_a_menu_have_one_size(opened):
    texts = opened("JSON, node").locator(".jsoneditor-contextmenu .jsoneditor-text:visible")
    boxes = [text.bounding_box() for text in texts.all()]
    buttons = [text.locator("..").bounding_box() for text in texts.all()]
    assert len(boxes) > 3
    assert len({round(box["x"]) for box in boxes}) == 1
    assert len({round(box["height"]) for box in buttons}) == 1


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_search_of_the_json_editor_can_be_read(opened, contrast, scheme):
    page = opened("JSON, node", scheme)
    page.keyboard.press("Escape")
    search = page.locator(".jsoneditor-search input").first
    search.fill("colour")
    assert contrast(search) >= 4.5


def test_what_tinymce_cannot_undo_is_pale(opened):
    page = opened("TinyMCE, menu")
    [undo, bold] = [
        page.locator(f".tox-tbtn[title={name}]").evaluate("(button) => getComputedStyle(button).opacity")
        for name in ("Undo", "Bold")
    ]
    assert float(undo) < float(bold)


def test_the_text_in_tinymce_is_dark_on_paper(goto, editor):
    page = goto("sample/edit?pk=1", "light")
    page.click("[role=tab]:has-text('Text and data')")
    text = page.frame_locator(".tox-edit-area iframe").locator("body")
    text.wait_for()
    # The colours of the page come after those of the editor.
    page.wait_for_timeout(300)
    colour = "(body) => getComputedStyle(body).color"
    light = text.evaluate(colour)
    page.emulate_media(color_scheme="dark")
    expect(text).not_to_have_css("color", light)
    # What a browser does when it prints
    page.evaluate("dispatchEvent(new Event('beforeprint'))")
    assert text.evaluate(colour) == light


def test_the_entries_of_a_menu_are_in_a_line(opened):
    texts = opened("JSON, menu").locator(".jsoneditor-type-modes .jsoneditor-text")
    assert len({round(text.bounding_box()["x"]) for text in texts.all()}) == 1
    colours = texts.evaluate_all("(all) => all.map((text) => getComputedStyle(text).backgroundColor)")
    assert set(colours) == {"rgba(0, 0, 0, 0)"}
