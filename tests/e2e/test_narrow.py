"""Narrow windows and long words: nothing sticks out of its button, its card or the page, and no button covers
another one."""

import pytest
from states import STATES

WIDTHS = [320, 390, 768, 800, 1024]
# A box with a scroll bar may hold something wider, and what is cut off is cut off on purpose.
MISPLACED = """() => {
    const page = document.documentElement;
    const isInScroller = (element) => {
        for (let box = element.parentElement; box !== document.body; box = box.parentElement) {
            if (getComputedStyle(box).overflowX !== 'visible') return true;
        }
        return false;
    };
    const outside = [...document.querySelectorAll('body *')].filter((element) => {
        const { left, right, width, height } = element.getBoundingClientRect();
        if (element.matches('.skip-link, #sidebar, #sidebar *, svg *') || width < 2 || height < 2) return false;
        if (!element.checkVisibility({ visibilityProperty: true }) || isInScroller(element)) return false;
        const card = element.parentElement.closest('.card')?.getBoundingClientRect();
        return left < (card?.left ?? 0) - 1 || right > (card?.right ?? page.clientWidth) + 1;
    });
    const buttons = [...document.querySelectorAll('.btn, .page-link')].filter((button) => button.checkVisibility());
    const tooNarrow = buttons.filter((button) => button.scrollWidth > button.clientWidth + 1);
    // The lines of neighbours in a group lie on each other.
    const covered = buttons.filter((button, index) => {
        const one = button.getBoundingClientRect();
        return buttons.slice(index + 1).some((next) => {
            const other = next.getBoundingClientRect();
            return Math.min(one.right, other.right) - Math.max(one.left, other.left) > 2
                && Math.min(one.bottom, other.bottom) - Math.max(one.top, other.top) > 2;
        });
    });
    return [...outside, ...tooNarrow, ...covered]
        .map((element) => `${element.localName}.${element.className} ${element.textContent.trim().slice(0, 30)}`)
        .concat(page.scrollWidth > page.clientWidth ? ['the page'] : []);
}"""


@pytest.mark.parametrize("language", ["de", "fr", "pt", "ru", "tr"])
@pytest.mark.parametrize("state", ["login", "home", "list", "edit", "detail"])
def test_everything_has_its_place(goto, server, state, language):
    page = goto()
    if state == "login":
        page.context.clear_cookies()
    page.context.add_cookies([{"name": "language", "value": language, "url": server}])
    page = goto(STATES[state].path)
    assert page.locator("html").get_attribute("lang") == language
    misplaced = {}
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 800})
        # Charts follow later.
        page.wait_for_timeout(500 if state == "home" else 50)
        misplaced[width] = page.evaluate(MISPLACED)
    assert misplaced == {width: [] for width in WIDTHS}


# What is under the tabs, except the card that they are in
COVERED = """(names) => {
    const tabs = [...document.querySelectorAll('.nav-tabs .nav-link')];
    tabs.forEach((tab, index) => { tab.textContent = names[index % names.length]; });
    const others = [...document.querySelectorAll('main :is(label, input, select, textarea, .tab-pane, .card)')];
    return others.filter((other) => {
        if (!other.checkVisibility() || other.querySelector('.nav-tabs')) return false;
        const under = other.getBoundingClientRect();
        return tabs.some((tab) => {
            const { left, right, top, bottom } = tab.getBoundingClientRect();
            return left < under.right && right > under.left && top < under.bottom - 1 && bottom > under.top + 1;
        });
    }).map((other) => `${other.localName}.${other.className} ${other.textContent.trim().slice(0, 30)}`);
}"""


@pytest.mark.parametrize("path", ["sample/edit?pk=1", "widgets"])
def test_tabs_with_long_names_cover_nothing(goto, path):
    page = goto(path)
    page.set_viewport_size({"width": 390, "height": 800})
    assert page.evaluate(COVERED, ["General information", "Description and data", "Prices and stock"]) == []


def test_a_table_is_as_narrow_as_its_card(goto):
    page = goto()
    page.locator("main").evaluate(
        """(main) => {
            main.innerHTML = '<div class="card" style="width: 200px"><table class="table card-table">'
                + '<tr><td>Name</td><td>Text</td></tr></table></div>';
        }"""
    )
    assert page.locator(".table").bounding_box()["width"] <= 200


def test_a_long_title_ends_with_an_ellipsis(goto):
    title = goto().locator(".brand")
    title.evaluate("(title) => { title.textContent = 'The library of the town and of its schools '.repeat(5); }")
    ellipsis = title.screenshot()
    title.evaluate("(title) => { title.style.textOverflow = 'clip'; }")
    assert title.screenshot() != ellipsis
