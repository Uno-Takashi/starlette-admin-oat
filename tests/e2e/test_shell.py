"""The parts of a page that this theme brings itself: sidebar, colour scheme, login."""

import re

import pytest
from playwright.sync_api import expect

from starlette_admin_oat import OatTheme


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


@pytest.mark.parametrize(
    "theme", [OatTheme(color_scheme="light"), OatTheme(color_scheme="dark")], ids=["light", "dark"]
)
@pytest.mark.parametrize("system", ["light", "dark"])
def test_a_fixed_colour_scheme(goto, theme, system):
    page = goto("book/list", system)
    background = """() => {
        const context = new OffscreenCanvas(1, 1).getContext('2d');
        context.fillStyle = getComputedStyle(document.body).backgroundColor;
        context.fillRect(0, 0, 1, 1);
        return context.getImageData(0, 0, 1, 1).data[0];
    }"""
    assert (page.evaluate(background) < 128) == (theme.config.color_scheme == "dark")


OPTIONS = OatTheme(
    accent="teal",
    radius="0.75rem",
    tokens={"light": {"card": "#fedcba"}, "dark": {"card": "#654321"}},
)


@pytest.mark.parametrize("theme", [OPTIONS], ids=["options"])
@pytest.mark.parametrize(
    ("scheme", "accent", "card"),
    [
        ("light", r"oklch\(0\.6 0\.118 184\.7", "rgb(254, 220, 186)"),
        ("dark", r"oklch\(0\.704 0\.14 182\.5", "rgb(101, 67, 33)"),
    ],
)
def test_options_change_the_page(goto, theme, scheme, accent, card):
    page = goto("book/create", scheme)
    expect(page.locator(".btn-primary").first).to_have_css("background-color", re.compile(accent))
    expect(page.locator("main .card").first).to_have_css("background-color", card)
    expect(page.locator("#title")).to_have_css("border-radius", "12px")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_button_for_the_colour_scheme_shows_the_current_one(goto, scheme):
    page = goto("", scheme)
    icon = page.get_by_role("button", name="Colour scheme").locator("i:visible")
    expect(icon).to_have_class(re.compile(f"{scheme}-only"))


def test_the_current_page_and_the_chosen_scheme_stand_out(goto):
    page = goto("book/list")
    page.get_by_role("button", name="Colour scheme").click()
    look = """element => {
        const { color, backgroundColor, boxShadow, fontWeight } = getComputedStyle(element);
        return [color, backgroundColor, boxShadow, fontWeight].join();
    }"""
    for marked, other in [
        ("#sidebar a[aria-current=page]", "#sidebar a:not([aria-current])"),
        ("[data-theme-choice][aria-pressed=true]", "[data-theme-choice][aria-pressed=false]"),
    ]:
        assert page.locator(marked).evaluate(look) != page.locator(other).first.evaluate(look)


def test_the_top_bar_stays_when_the_page_scrolls(goto):
    page = goto("widgets")
    page.evaluate("scrollTo({ top: document.body.scrollHeight, behavior: 'instant' })")
    page.wait_for_function("scrollY > 0")
    expect(page.get_by_role("button", name="Toggle navigation")).to_be_in_viewport()


@pytest.mark.parametrize(
    ("path", "selectors"),
    [
        (
            "book/list",
            [
                "[data-sidebar-toggle]",
                ".brand",
                "#sidebar a",
                "tbody input",
                "tbody [data-bs-toggle=dropdown]",
                ".page-link",
            ],
        ),
        ("book/create", ["#title", "#in_stock", ".select2-selection", ".btn-primary"]),
    ],
)
def test_the_focus_of_the_keyboard_can_be_seen(goto, path, selectors):
    page = goto(path)
    page.keyboard.press("Tab")
    for selector in selectors:
        element = page.locator(f"{selector}:visible").last
        element.scroll_into_view_if_needed()
        box = element.bounding_box()
        area = {"x": box["x"] - 4, "y": box["y"] - 4, "width": box["width"] + 8, "height": box["height"] + 8}
        without = page.screenshot(clip=area, animations="disabled")
        element.focus()
        assert page.screenshot(clip=area, animations="disabled") != without, selector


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


def test_a_phone_does_not_change_the_menu_of_a_wide_window(goto):
    page = goto()
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    toggle = page.get_by_role("button", name="Toggle navigation")
    for _ in ("open", "close"):
        # The menu may lie over the button.
        toggle.dispatch_event("click")
    page.set_viewport_size({"width": 1280, "height": 800})
    page.reload()
    expect(toggle).to_have_attribute("aria-expanded", "true")


def test_the_menu_does_not_move_when_a_page_opens(goto):
    page = goto()
    toggle = page.get_by_role("button", name="Toggle navigation")
    toggle.click()
    page.emulate_media(reduced_motion="no-preference")
    page.add_init_script("""
        window.moved = [];
        addEventListener('transitionrun', ({ target, propertyName }) => {
            if (target.checkVisibility({ visibilityProperty: true })) moved.push(propertyName);
        });
    """)
    page.mouse.move(0, 0)
    page.reload()
    page.wait_for_selector("html[data-ready]")
    page.wait_for_timeout(200)
    assert page.evaluate("moved") == []
    toggle.click()
    page.wait_for_function("moved.length > 0")


def test_the_drawer_takes_the_focus(goto):
    page = goto()
    page.emulate_media(reduced_motion="no-preference")
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    page.get_by_role("button", name="Toggle navigation").click()
    expect(page.locator("#sidebar :focus")).to_be_in_viewport()


def test_the_drawer_closes_when_the_focus_leaves_it(goto):
    page = goto()
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    toggle = page.get_by_role("button", name="Toggle navigation")
    toggle.click()
    page.locator("#sidebar a").last.focus()
    # The first one may leave the page.
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    expect(page.locator("#sidebar a", has_text="Books")).not_to_be_in_viewport()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(page.locator("#sidebar :focus")).to_have_count(0)


def test_the_page_behind_the_drawer_is_out_of_reach(goto):
    """For a screen reader too, which reads without the focus."""
    page = goto("book/list")
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    content = page.locator("#content")
    page.get_by_role("button", name="Toggle navigation").click()
    expect(page.locator("#sidebar :focus")).to_have_count(1)
    content.focus()
    expect(content).not_to_be_focused()
    page.keyboard.press("Escape")
    content.focus()
    expect(content).to_be_focused()


@pytest.mark.parametrize(
    "way",
    [
        "the button",
        "a click on a link",
        "a click beside it",
        "the focus elsewhere",
        "a wider window",
        "a page from the history",
    ],
)
def test_the_drawer_does_not_stay_open(goto, way):
    page = goto()
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    link = page.locator("#sidebar a", has_text="Books")
    page.get_by_role("button", name="Toggle navigation").click()
    expect(link).to_be_in_viewport()
    if way == "the button":
        page.get_by_role("button", name="Toggle navigation").press("Enter")
    elif way == "the focus elsewhere":
        page.locator(".skip-link").focus()
    elif way == "a click on a link":
        # As with a link to a file: the page stays.
        page.evaluate("addEventListener('click', (event) => event.preventDefault())")
        link.click()
    elif way == "a click beside it":
        page.mouse.click(380, 400)
    elif way == "a wider window":
        page.set_viewport_size({"width": 1280, "height": 800})
        # The page learns of its width with the next picture.
        page.evaluate("new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
        page.set_viewport_size({"width": 390, "height": 800})
    else:
        page.evaluate("dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
    expect(link).not_to_be_in_viewport()
    expect(page.get_by_role("button", name="Toggle navigation")).to_have_attribute("aria-expanded", "false")
    page.locator("#content").focus()
    expect(page.locator("#content")).to_be_focused()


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
    show, hide = button.locator("i").all()
    expect(show).to_be_visible()
    expect(hide).to_be_hidden()
    button.click()
    expect(field).to_have_attribute("type", "text")
    expect(button).to_have_attribute("aria-pressed", "true")
    expect(show).to_be_hidden()
    expect(hide).to_be_visible()
    button.click()
    expect(field).to_have_attribute("type", "password")


def test_language_can_be_changed(goto):
    page = goto("book/list")
    page.get_by_role("button", name="Change language").click()
    page.get_by_role("link", name="Deutsch").click()
    expect(page.locator("html")).to_have_attribute("lang", "de")
    expect(page.get_by_role("button", name="Sprache ändern")).to_be_visible()


def test_time_zone_can_be_changed(goto):
    page = goto("book/detail?pk=1")
    page.get_by_role("button", name="Change timezone").click()
    page.get_by_role("link", name="Japan").click()
    expect(page.get_by_role("button", name="Change timezone")).to_contain_text("Japan")


def test_sign_out(goto):
    page = goto()
    page.get_by_role("button", name="Open user menu").click()
    page.get_by_role("button", name="Logout").click()
    expect(page.get_by_role("heading", name="Login to your account")).to_be_visible()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_text_of_an_editor_has_the_colours_of_the_page(goto, editor, scheme):
    """Its frame is a document of its own."""
    page = goto("sample/edit?pk=1")
    page.get_by_role("tab", name="Text and data").click()
    body = page.frame_locator(".tox-edit-area iframe").locator("body")
    expect(body).to_be_visible()
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name=scheme.capitalize()).click()
    # As in a new row of a form
    page.evaluate("""() => {
        const field = document.querySelector('.field-tinymce-editor');
        const other = field.cloneNode();
        other.id = 'other';
        field.parentElement.append(other);
        jQuery(other).tinymce(jQuery(field).data('options'));
    }""")
    page.wait_for_function(
        """scheme => {
        const areas = [...document.querySelectorAll('.tox-edit-area')];
        return areas.length === 2 && areas.every((area) => {
            const { body, documentElement } = area.querySelector('iframe').contentDocument;
            const text = getComputedStyle(body);
            const frame = getComputedStyle(area);
            return text.color === frame.color
                && text.backgroundColor === frame.backgroundColor
                && documentElement.style.colorScheme === scheme;
        });
    }""",
        arg=scheme,
    )


def test_the_footer_of_a_page_is_below_the_content(goto):
    page = goto("widgets")
    # The place of the block `page_footer`
    page.locator("main").evaluate("main => main.insertAdjacentHTML('afterend', '<footer>Footer</footer>')")
    footer, content = page.locator("footer").last.bounding_box(), page.locator("main").bounding_box()
    assert footer["x"] == content["x"]
    assert footer["y"] >= content["y"] + content["height"]


@pytest.mark.parametrize("path", ["book/list", "book/edit?pk=1"])
def test_nothing_moves_for_users_who_asked_for_that(goto, path):
    page = goto(path)
    assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    moving = """[...document.querySelectorAll('body *')]
        .filter((element) => {
            const { transitionProperty, transitionDuration } = getComputedStyle(element);
            return transitionProperty !== 'none' && transitionDuration.split(', ').some((time) => time !== '0s');
        })
        .map((element) => element.className)"""
    assert page.evaluate(moving) == []


def test_a_menu_without_a_text_below_it_has_no_empty_space(goto):
    expect(goto().locator("#sidebar footer")).to_be_hidden()
