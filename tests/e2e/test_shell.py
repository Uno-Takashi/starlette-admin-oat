"""The parts of a page that this theme brings itself: sidebar, colour scheme, login."""

import re

import pytest
from playwright.sync_api import expect


def test_colour_scheme_is_remembered(goto):
    page = goto()
    root = page.locator("html")
    page.emulate_media(color_scheme="light")
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name="Dark").click()
    expect(root).to_have_attribute("data-bs-theme", "dark")
    page.reload()
    expect(root).to_have_attribute("data-bs-theme", "dark")
    page.get_by_role("button", name="Colour scheme").click()
    expect(page.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")
    page.get_by_role("button", name="System").click()
    expect(root).to_have_attribute("data-bs-theme", "light")
    page.emulate_media(color_scheme="dark")
    expect(root).to_have_attribute("data-bs-theme", "dark")


def test_a_colour_scheme_that_cannot_be_stored_lasts_on_the_page(goto):
    page = goto()
    page.emulate_media(color_scheme="light")
    refuse = "() => { throw new DOMException('Refused', 'SecurityError'); }"
    page.add_init_script(f"Storage.prototype.getItem = Storage.prototype.setItem = {refuse};")
    page.reload()
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name="Dark").click()
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")
    page.get_by_role("button", name="Colour scheme").click()
    expect(page.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")


def test_a_colour_scheme_from_another_window(goto):
    page = goto()
    other = page.context.new_page()
    other.goto(page.url)
    other.get_by_role("button", name="Colour scheme").click()
    other.get_by_role("button", name="Dark").click()
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")
    page.get_by_role("button", name="Colour scheme").click()
    expect(page.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")


def test_a_page_that_the_browser_has_kept_is_up_to_date(goto):
    """Browsers under test do not keep pages, so the test sends the event itself."""
    page = goto()
    page.get_by_role("button", name="Toggle navigation").click()
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name="Dark").click()
    stored = page.evaluate("JSON.stringify(localStorage)")
    page.get_by_role("button", name="Toggle navigation").click()
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name="Light").click()
    link = page.locator("#sidebar a", has_text="Books")
    expect(link).to_be_in_viewport()
    page.evaluate(
        """stored => {
        Object.assign(localStorage, JSON.parse(stored));
        dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }));
    }""",
        stored,
    )
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")
    expect(link).to_be_hidden()
    expect(page.get_by_role("button", name="Toggle navigation")).to_have_attribute("aria-expanded", "false")


def test_the_page_is_dark_from_the_first_paint(goto):
    page = goto()
    page.emulate_media(color_scheme="dark")
    page.reload(wait_until="commit")
    page.wait_for_selector("body", state="attached")
    assert page.locator("html").get_attribute("data-bs-theme") == "dark"


def test_sidebar_is_remembered(goto):
    page = goto()
    sidebar = page.locator("#sidebar")
    toggle = page.get_by_role("button", name="Toggle navigation")
    expect(sidebar).to_be_visible()
    expect(toggle).to_have_attribute("aria-expanded", "true")
    toggle.click()
    expect(sidebar).to_be_hidden()
    page.reload()
    expect(sidebar).to_be_hidden()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    toggle.click()
    expect(sidebar).to_be_visible()


def test_sidebar_is_a_drawer_on_phones(goto):
    page = goto()
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    toggle = page.get_by_role("button", name="Toggle navigation")
    link = page.locator("#sidebar").get_by_role("link", name="Books")
    expect(link).to_be_hidden()
    toggle.click()
    expect(link).to_be_visible()
    page.keyboard.press("Escape")
    expect(link).to_be_hidden()
    expect(toggle).to_be_focused()
    toggle.click()
    link.click()
    expect(page).to_have_url(re.compile("/book/list$"))


def test_the_menu_appears_at_once_with_less_motion(goto):
    page = goto()
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    link = page.locator("#sidebar").get_by_role("link", name="Books", include_hidden=True)
    expect(link).to_be_hidden()
    opened = """link => {
        document.querySelector("[data-sidebar-toggle]").click();
        return getComputedStyle(link).visibility;
    }"""
    assert link.evaluate(opened) == "visible"


def test_the_drawer_takes_the_focus(goto):
    page = goto()
    page.emulate_media(reduced_motion="no-preference")
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    page.get_by_role("button", name="Toggle navigation").click()
    expect(page.locator("#sidebar :focus")).to_be_in_viewport()


@pytest.mark.parametrize("way", ["a click on a link", "a wider window", "a page from the history"])
def test_the_drawer_does_not_stay_open(goto, way):
    page = goto()
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    link = page.locator("#sidebar a", has_text="Books")
    page.get_by_role("button", name="Toggle navigation").click()
    expect(link).to_be_in_viewport()
    if way == "a click on a link":
        # As with a link to a file: the page stays.
        page.evaluate("addEventListener('click', (event) => event.preventDefault())")
        link.click()
    elif way == "a wider window":
        page.set_viewport_size({"width": 1280, "height": 800})
        # The page learns of its width with the next picture.
        page.evaluate("new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
        page.set_viewport_size({"width": 390, "height": 800})
    else:
        page.evaluate("dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
    expect(link).not_to_be_in_viewport()
    expect(page.get_by_role("button", name="Toggle navigation")).to_have_attribute("aria-expanded", "false")


def test_the_keyboard_can_skip_the_navigation(goto):
    page = goto("widgets")
    page.keyboard.press("Tab")
    if page.context.browser.browser_type.name == "webkit":
        # Safari only reaches links with the keyboard when the user has turned that on.
        page.locator(".skip-link").focus()
    expect(page.locator(".skip-link")).to_be_in_viewport()
    on_top = """link => {
        const { x, y } = link.getBoundingClientRect();
        return document.elementFromPoint(x + 5, y + 5) === link;
    }"""
    assert page.locator(".skip-link").evaluate(on_top)
    page.keyboard.press("Enter")
    expect(page.locator("#content")).to_be_focused()


def test_password_can_be_shown(watched, server):
    watched.goto(f"{server}/admin/login")
    field = watched.locator("#password")
    button = watched.get_by_role("button", name="Show password")
    button.click()
    expect(field).to_have_attribute("type", "text")
    expect(button).to_have_attribute("aria-pressed", "true")
    button.click()
    expect(field).to_have_attribute("type", "password")


def test_language_can_be_changed(goto):
    page = goto("book/list")
    page.get_by_role("button", name="Change language").click()
    page.get_by_role("link", name="Deutsch").click()
    expect(page.locator("html")).to_have_attribute("lang", "de")
    expect(page.get_by_role("button", name="Sprache ändern")).to_be_visible()


def test_sign_out(goto):
    page = goto()
    page.get_by_role("button", name="Open user menu").click()
    page.get_by_role("button", name="Logout").click()
    expect(page.get_by_role("heading", name="Login to your account")).to_be_visible()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_text_of_an_editor_has_the_colours_of_the_page(goto, scheme):
    """TinyMCE comes from another server. Its frame is a document of its own."""
    page = goto("sample/edit?pk=1")
    page.get_by_role("tab", name="Text and data").click()
    body = page.frame_locator(".tox-edit-area iframe").locator("body")
    expect(body).to_be_visible()
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name=scheme.capitalize()).click()
    expect(page.locator("html")).to_have_attribute("data-bs-theme", scheme)
    page.wait_for_function("""() => {
        const area = document.querySelector('.tox-edit-area');
        const { color } = getComputedStyle(area.querySelector('iframe').contentDocument.body);
        return color === getComputedStyle(area).color;
    }""")


def test_the_footer_of_a_page_is_below_the_content(goto):
    page = goto("widgets")
    # The place of the block `page_footer`
    page.locator("main").evaluate("main => main.insertAdjacentHTML('afterend', '<footer>Footer</footer>')")
    footer, content = page.locator("footer").last.bounding_box(), page.locator("main").bounding_box()
    assert (footer["x"], footer["width"]) == (content["x"], content["width"])
    assert footer["y"] >= content["y"] + content["height"]
