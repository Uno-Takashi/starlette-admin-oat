"""Every accent on every base, light and dark: text can be read, also under the pointer."""

from collections.abc import Callable, Iterable
from itertools import product

import pytest

from starlette_admin_oat import OatTheme
from starlette_admin_oat.domain._palettes import PALETTES

GREYS = ["slate", "gray", "zinc", "neutral", "stone", "mauve", "olive", "mist", "taupe"]
# In the colour of the accent, and in others
ACCENTED = ["btn-primary", "btn-outline-primary", "btn-link", "btn-ghost-primary"]
OTHERS = ["btn", "btn-secondary", "btn-success", "btn-info", "btn-warning", "btn-danger", "btn-ghost-danger"]
OTHERS += [
    "btn-outline-secondary",
    "btn-outline-success",
    "btn-outline-info",
    "btn-outline-warning",
    "btn-outline-danger",
]
BADGES = ["bg-primary", "bg-primary-lt", "text-bg-primary"]
# Names of Tabler that have no colour in the theme
OTHER_BADGES = [
    "secondary",
    "light",
    "dark",
    "blue",
    "azure",
    "indigo",
    "purple",
    "pink",
    "red",
    "orange",
    "yellow",
    "lime",
]
OTHER_BADGES += ["green", "teal", "cyan", "black"]
BADGES += [*(f"bg-{name}" for name in OTHER_BADGES), "bg-secondary-lt"]
BADGES += ["text-bg-secondary", "text-bg-light", "text-bg-dark"]
MEANINGS = [f"{kind}-{name}" for kind in ("bg", "text-bg") for name in ("success", "info", "warning", "danger")]
# People also add a class for the text, as the look of starlette-admin needs it.
MARKUP = [" ".join(["badge", *names]).strip() for names in product(BADGES + MEANINGS, ["", "text-white", "text-dark"])]
SAMPLE = f"""<div class="card"><div class="card-body">
    <p>{"".join(f'<button class="btn {name}">Button</button> ' for name in ACCENTED + OTHERS)}</p>
    <p><a href="#sample">Link</a> <span class="badge">Text</span></p>
    <p>{"".join(f'<span class="{names}">Text</span> ' for names in MARKUP)}</p>
    <style>.own, .bg-brand {{ background: #900; }}</style>
    <p><span class="badge text-white own">Text</span> <span class="badge text-white bg-brand">Text</span></p>
    <p><span class="badge text-white" style="background: #900">Text</span></p>
    <p class="bg-danger text-white">Text</p>
    <p>{"".join(f'<button class="btn {name}">Button</button> ' for name in MEANINGS)}</p>
    <table class="table"><thead><tr>{"".join(f'<th class="{name}">Text</th>' for name in MEANINGS)}</tr></thead></table>
    <p class="text-primary">Text</p><p class="text-muted">Text</p>
    <table class="table table-hover"><tbody><tr>
        <td><a href="#sample">Link</a></td><td class="text-muted">Text</td><td><button class="btn">Button</button></td>
    </tr></tbody></table>
    <p class="text-danger">Text</p><p class="text-success">Text</p><p class="text-warning">Text</p>
    <p class="text-info">Text</p>
</div></div><p class="text-muted">Text</p>"""
TEXTS = f"main :is(a, .text-primary, .text-muted, .badge:not(.{', .'.join(MEANINGS)}), .{', .'.join(ACCENTED)})"
MARKS = f"main :is(.text-danger, .text-success, .text-warning, .text-info, .{', .'.join(MEANINGS + OTHERS)})"
# The options of the theme are one stylesheet, so one page can show all of them, one after the other.
UNREADABLE = """([sheets, selector]) => {
    const contrast = CONTRAST;
    const root = document.documentElement;
    const options = document.head.appendChild(document.createElement('style'));
    const found = [];
    for (const [name, sheet] of sheets) {
        options.textContent = sheet + '* { transition: none !important }';
        for (const scheme of ['light', 'dark']) {
            root.classList.toggle('dark', scheme === 'dark');
            root.dataset.theme = root.dataset.bsTheme = scheme;
            for (const element of document.querySelectorAll(selector)) {
                const ratio = contrast(element);
                if (ratio < 4.5) found.push(`${name}, ${scheme}: ${element.outerHTML} ${ratio.toFixed(2)}`);
            }
        }
    }
    options.remove();
    return found;
}"""


def sheets(bases: list[str | None], accents: Iterable[str | None] = PALETTES) -> list[tuple[str, str]]:
    return [
        (f"{accent} on {base}", OatTheme(accent=accent, base=base).config.css)
        for accent, base in product(accents, bases)
    ]


@pytest.fixture
def page(goto):
    page = goto("widgets")
    page.locator("main").evaluate("(main, sample) => { main.innerHTML = sample; }", SAMPLE)
    return page


@pytest.fixture
def unreadable(page, contrast_script) -> Callable[..., list[str]]:
    """`unreadable(sheets, selector)`: what has a contrast below 4.5 with one of these options."""
    script = UNREADABLE.replace("CONTRAST", contrast_script)
    return lambda sheets, selector: page.evaluate(script, [sheets, selector])


def test_text_on_a_grey_base(unreadable):
    assert unreadable(sheets([None, *GREYS]), f"{TEXTS}, {MARKS}") == []


def test_links_with_a_primary_that_is_set_by_itself(unreadable):
    # Dark enough for white text, and so too dark for a link on a dark card
    tokens = {"dark": {"primary": "#2563eb", "primary-foreground": "#ffffff"}}
    assert unreadable([("#2563eb", OatTheme(tokens=tokens).config.css)], "main a") == []


def test_text_on_a_coloured_base(unreadable):
    assert unreadable(sheets(sorted(PALETTES.keys() - GREYS)), TEXTS) == []


@pytest.mark.parametrize(
    ("targets", "accents"),
    [
        (["p > a", "td > a", "td > button", *(f'[class="btn {name}"]' for name in ACCENTED)], PALETTES),
        ([f'[class="btn {name}"]' for name in OTHERS], [None]),
    ],
    ids=["accent", "others"],
)
def test_text_under_the_pointer(page, unreadable, targets, accents):
    found = []
    for target in targets:
        page.hover(f"main {target}")
        found += unreadable(sheets([None, *GREYS], accents), f"main {target}")
    assert found == []


def test_a_badge_has_the_colour_of_its_meaning(page):
    def colour(name: str) -> str:
        return page.locator(f'main [class="{name}"]').evaluate("(badge) => getComputedStyle(badge).backgroundColor")

    names = ["badge", *(f"badge {name}" for name in MEANINGS)]
    colours = [colour(name) for name in names]
    assert len({*colours[:5]}) == 5
    assert colours[1:5] == colours[5:]


def test_a_button_has_the_colour_of_its_name(page):
    fill = "(button) => { const style = getComputedStyle(button); return style.backgroundColor + style.boxShadow; }"
    colours = []
    for name in ["btn", "btn-success", "btn-info", "btn-warning", "btn-danger"]:
        button = page.locator(f'main [class="btn {name}"]')
        page.mouse.move(0, 0)
        colours.append(button.evaluate(fill))
        button.hover()
        assert button.evaluate(fill) != colours[-1], name
    assert len({*colours}) == len(colours)


def test_text_in_the_row_under_the_pointer(page, unreadable):
    page.hover("main td.text-muted")
    assert unreadable(sheets([None, *sorted(PALETTES)]), "main td :is(a, .text-muted)") == []
