import pytest

from starlette_admin_oat.domain._palettes import PALETTES
from starlette_admin_oat.domain.colors import contrast, css_color, text_color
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
    ],
)
def test_anything_else_is_refused(value):
    with pytest.raises(ThemeError):
        css_color(value)


def test_no_settings_give_no_stylesheet():
    theme = build_theme()
    assert not theme
    assert render_css(theme) == ""


def test_accent_sets_primary_in_both_modes():
    theme = build_theme(accent="blue")
    assert theme.light["primary"] == PALETTES["blue"]["600"]
    assert theme.dark["primary"] == PALETTES["blue"]["500"]
    assert theme.light["ring"] == theme.light["primary"]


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
    assert theme.light["muted-foreground"] == f"color-mix(in oklab, {slate['500']} 60%, {slate['600']})"


def test_single_tokens_win():
    theme = build_theme(accent="blue", tokens={"light": {"--primary": "#111111", "chart-1": "red"}})
    assert theme.light["primary"] == "#111111"
    assert theme.light["chart-1"] == "red"
    assert theme.dark["primary"] == PALETTES["blue"]["500"]


def test_stylesheet():
    css = render_css(build_theme(tokens={"light": {"primary": "#111111"}, "dark": {"primary": "#eeeeee"}}, radius="0"))
    assert css == (
        ":root{--radius-small:calc(0 / 2);--radius-medium:0;--radius-large:calc(0 * 1.5);}"
        ":root:not(.dark){--primary:#111111;}:root.dark{--primary:#eeeeee;}"
    )


@pytest.mark.parametrize(
    "settings",
    [
        {"accent": "bleu"},
        {"base": "nope"},
        {"radius": "1rem;}"},
        {"tokens": {"light": {"bad name": "red"}}},
        {"tokens": {"light": {"x{}": "red"}}},
        {"tokens": {"light": {"x\n": "red"}}},
        {"tokens": {"night": {"primary": "red"}}},
    ],
)
def test_mistakes_are_reported(settings):
    with pytest.raises(ThemeError):
        build_theme(**settings)


def test_contrast_matches_wcag():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("rgb(118 118 118)", "#ffffff") == pytest.approx(4.54, abs=0.01)
    assert contrast("oklch(100% 0 0)", "oklch(0 0 0)") == pytest.approx(21, abs=0.05)
    assert contrast("red", "#ffffff") is None


@pytest.mark.parametrize(
    ("same", "expected"),
    [
        # Red, green and blue of sRGB, with the contrast that WCAG gives them on white
        (["#ff0000", "#f00", "rgb(255, 0, 0)", "hsl(0 100% 50%)", "oklch(62.8% 0.2577 29.23)"], 4.0),
        (["#00ff00", "#0F0", "rgb(0 255 0)", "hsl(120deg, 100%, 50%)", "oklch(86.64% 0.2948 142.5)"], 1.37),
        (["#0000ff", "#00f", "hsl(240 100% 50%)", "oklch(45.2% 0.3132 264.05)"], 8.59),
    ],
)
def test_contrast_of_colours_in_every_notation(same, expected):
    for color in same:
        assert contrast(color, "#ffffff") == pytest.approx(expected, abs=0.01), color


def test_text_on_a_colour_of_unknown_lightness():
    """A colour that cannot be calculated gets the light end of its scale."""
    assert text_color("color(display-p3 1 0 0)", {"50": "#fafafa"}) == "#fafafa"


@pytest.mark.parametrize(("background", "expected"), [("#ffff00", "#000000"), ("#00008b", "#ffffff")])
def test_text_on_any_colour_is_readable(background, expected):
    """Also when no step of the scale is."""
    assert text_color(background, {"50": "#888888", "950": "#777777"}) == expected
