import re

import pytest

from starlette_admin_oat.domain._palettes import PALETTES
from starlette_admin_oat.domain.colors import contrast, css_color, mix
from starlette_admin_oat.domain.errors import ThemeError
from starlette_admin_oat.domain.theme import build_theme, render_css


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("#1e40af", "#1e40af"),
        ("oklch(62.3% 0.214 259.815)", "oklch(62.3% 0.214 259.815)"),
        ("rgb(1 2 3 / 50%)", "rgb(1 2 3 / 50%)"),
        ("168 85 247", "rgb(168 85 247)"),
        ("168, 85, 247", "rgb(168 85 247)"),
        ("var(--chart-1)", "var(--chart-1)"),
        (" rebeccapurple ", "rebeccapurple"),
        ("currentColor", "currentColor"),
        ("hsl(120deg, 100%, 50%, .5)", "hsl(120deg, 100%, 50%, .5)"),
        ("oklch(62% none none)", "oklch(62% none none)"),
        ("color(display-p3 1 0 0 / 50%)", "color(display-p3 1 0 0 / 50%)"),
    ],
)
def test_colours_are_accepted(value, expected):
    assert css_color(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "red;}body{display:none",
        "url(https://example.com)",
        "#12",
        "</style>",
        "",
        "expression(1)",
        "red;",
        "blu",
        "inherit",
        "rgb(red)",
        "rgb(1 2)",
        "oklch(1.2.3 0.2 200)",
        None,
        5,
    ],
)
def test_anything_else_is_refused(value):
    with pytest.raises(ThemeError):
        css_color(value)


def test_no_settings_give_no_stylesheet():
    theme = build_theme()
    assert render_css(theme) == ""


# Token, light, dark
BLUE_ON_SLATE = """
background #ffffff slate-950
foreground slate-900 slate-200
card #ffffff slate-900
card-foreground slate-900 slate-200
secondary slate-100 slate-800
secondary-foreground slate-900 slate-50
muted slate-100 slate-800
muted-foreground #586982 slate-400
faint slate-50 slate-900
faint-foreground slate-400 slate-500
accent slate-100 slate-800
border slate-200 slate-800
input slate-300 slate-700
ring blue-600 blue-500
primary blue-600 blue-500
primary-foreground blue-50 #000000
primary-hover blue-700 blue-400
link blue-600 blue-400
"""


def test_an_update_does_not_change_the_colours_of_an_application():
    theme = build_theme(accent="blue", base="slate")
    names = {value: f"{name}-{step}" for name in ("blue", "slate") for step, value in PALETTES[name].items()}
    rows = [
        f"{token} {names.get(light, light)} {names.get(theme.dark[token], theme.dark[token])}"
        for token, light in theme.light.items()
    ]
    assert rows == BLUE_ON_SLATE.split("\n")[1:-1]


@pytest.mark.parametrize("accent", sorted(PALETTES))
@pytest.mark.parametrize("mode", ["light", "dark"])
def test_text_on_the_accent_is_readable(accent, mode):
    tokens = getattr(build_theme(accent=accent), mode)
    assert contrast(tokens["primary"], tokens["primary-foreground"]) >= 4.5


def test_base_sets_everything_but_primary():
    slate = PALETTES["slate"]
    theme = build_theme(base="slate", accent="blue")
    assert theme.light["primary"] == PALETTES["blue"]["600"]
    assert (theme.light["background"], theme.light["foreground"]) == ("#ffffff", slate["900"])
    assert (theme.dark["background"], theme.dark["foreground"]) == (slate["950"], slate["200"])


@pytest.mark.parametrize("base", sorted(PALETTES))
def test_quiet_text_is_readable_on_a_marked_row(base):
    theme = build_theme(base=base)
    for tokens in (theme.light, theme.dark):
        assert contrast(tokens["muted-foreground"], tokens["muted"]) >= 4.5


@pytest.mark.parametrize("accent", sorted(PALETTES))
def test_the_accent_can_be_read_as_a_link_and_under_the_pointer(accent):
    theme = build_theme(accent=accent)
    assert contrast(theme.light["link"], "#f4f4f5") >= 4.5
    assert contrast(theme.dark["link"], "#27272a") >= 4.5
    for tokens in (theme.light, theme.dark):
        assert contrast(tokens["primary-hover"], tokens["primary-foreground"]) >= 4.5
        assert tokens["primary-hover"] != tokens["primary"]


def test_links_and_the_pointer_follow_a_primary_that_is_set_by_itself():
    theme = build_theme(accent="blue", tokens={"light": {"primary": "#111111"}})
    assert not {"link", "primary-hover"} & theme.light.keys()
    assert "primary-hover" in theme.dark


def test_single_tokens_win():
    theme = build_theme(accent="blue", tokens={"light": {"--primary": "#111111", "chart-1": "red"}})
    assert theme.light["primary"] == "#111111"
    assert theme.light["chart-1"] == "red"
    assert theme.dark["primary"] == PALETTES["blue"]["500"]


def test_stylesheet():
    tokens = {"light": {"primary": "#111111", "card": "#fff"}, "dark": {"primary": "#eeeeee"}}
    css = render_css(build_theme(tokens=tokens, radius="0"))
    assert css == (
        ":root{--radius-small:calc(0px / 2);--radius-medium:0px;--radius-large:calc(0px * 1.5);}"
        ":root:not(.dark){--primary:#111111;--card:#fff;}:root.dark{--primary:#eeeeee;}"
    )


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"accent": "bleu"}, "accent: 'bleu' is not a known colour. Known: amber, "),
        ({"accent": 5}, "accent: 5 is not a known colour."),
        ({"base": "nope"}, "base: 'nope' is not a known colour."),
        ({"radius": "1rem;}"}, "radius must be a length such as '0.5rem', not '1rem;}'."),
        ({"radius": 5}, "radius must be a length"),
        ({"tokens": "red"}, "tokens is a dictionary, not 'red'."),
        ({"tokens": {"night": {}, 5: {}}}, "tokens has the keys 'light' and 'dark', not 'night', 5."),
        ({"tokens": {"light": "red"}}, "tokens['light'] is a dictionary, not 'red'."),
        ({"tokens": {"dark": {"bad name": "red"}}}, "tokens['dark']: 'bad name' is not a token name."),
        ({"tokens": {"light": {"x{}": "red"}}}, "tokens['light']: 'x{}' is not a token name."),
        ({"tokens": {"light": {"x\n": "red"}}}, "is not a token name."),
        ({"tokens": {"light": {5: "red"}}}, "tokens['light']: 5 is not a token name."),
        ({"tokens": {"light": {"card": "blu"}}}, "tokens['light']['card']: 'blu' is not a CSS colour."),
        ({"tokens": {"light": {"card": None}}}, "tokens['light']['card']: 'None' is not a CSS colour."),
    ],
)
def test_mistakes_are_reported(settings, message):
    with pytest.raises(ThemeError, match=re.escape(message)):
        build_theme(**settings)


def test_contrast_matches_wcag():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#ffffff", "oklch(0% 0 none)") == pytest.approx(21, abs=0.05)
    assert contrast("#767676", "#ffffff") == pytest.approx(4.54, abs=0.01)


@pytest.mark.parametrize(
    ("step", "expected"),
    # Red, green and blue of sRGB on white
    [("oklch(62.8% 0.2577 29.23)", 4.0), ("oklch(86.64% 0.2948 142.5)", 1.37), ("oklch(45.2% 0.3132 264.05)", 8.59)],
)
def test_contrast_of_a_step(step, expected):
    assert contrast(step, "#ffffff") == pytest.approx(expected, abs=0.01)


def test_a_mixed_colour_is_between_the_two():
    assert mix("#ff0000", "#0000ff", 1) == "#ff0000"
    assert mix("#ff0000", "#0000ff", 0) == "#0000ff"
    # Half of the light, as `color-mix(in srgb-linear, …)`
    assert mix("#ff0000", "#0000ff", 0.5) == "#bc00bc"
