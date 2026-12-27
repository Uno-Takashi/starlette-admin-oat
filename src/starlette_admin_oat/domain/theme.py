"""From the options of the theme to Oat's tokens and the stylesheet that sets them."""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from ._palettes import PALETTES
from .colors import READABLE, contrast, css_color, mix, text_color
from .errors import ThemeError

_TOKEN = re.compile(r"[a-z][a-z0-9-]*\Z")
_LENGTH = re.compile(r"(?:0|\d*\.?\d+(?:px|rem|em))\Z")

# Which step of a scale becomes which token; `None` is white.
_BASE_LIGHT = {
    "background": None,
    "foreground": "900",
    "card": None,
    "card-foreground": "900",
    "secondary": "100",
    "secondary-foreground": "900",
    "muted": "100",
    "muted-foreground": "500",
    "faint": "50",
    "faint-foreground": "400",
    "accent": "100",
    "border": "200",
    "input": "300",
    "ring": "500",
}
_BASE_DARK = {
    "background": "950",
    "foreground": "200",
    "card": "900",
    "card-foreground": "200",
    "secondary": "800",
    "secondary-foreground": "50",
    "muted": "800",
    "muted-foreground": "400",
    "faint": "900",
    "faint-foreground": "500",
    "accent": "800",
    "border": "800",
    "input": "700",
    "ring": "400",
}
_PRIMARY_LIGHT_STEP = "600"
_PRIMARY_DARK_STEP = "500"
# The accent of a button is too light, or too dark, for text in some colours.
_LINK_LIGHT_STEPS = ("600", "700", "800", "900")
_LINK_DARK_STEPS = ("400", "300", "200", "100")
# Oat's background of a marked row
_MARKED_LIGHT, _MARKED_DARK = "#f4f4f5", "#27272a"


@dataclass(frozen=True, slots=True)
class Theme:
    light: Mapping[str, str] = field(default_factory=dict)
    dark: Mapping[str, str] = field(default_factory=dict)
    radius: str | None = None


def _palette(option: str, name: object) -> Mapping[str, str]:
    try:
        return PALETTES[str(name).strip().lower()]
    except KeyError:
        raise ThemeError(f"{option}: {name!r} is not a known colour. Known: {', '.join(sorted(PALETTES))}.") from None


def build_theme(
    *,
    accent: str | None = None,
    base: str | None = None,
    tokens: Mapping[str, Mapping[str, object]] | None = None,
    radius: str | None = None,
) -> Theme:
    """Combine the options. A single token wins over the named colours."""
    base_scale = _palette("base", base) if base else {}
    primary_scale = _palette("accent", accent) if accent else {}
    single = _mapping("tokens", tokens)
    if unknown := single.keys() - {"light", "dark"}:
        raise ThemeError(f"tokens has the keys 'light' and 'dark', not {', '.join(sorted(map(repr, unknown)))}.")
    light, dark = (_clean_tokens(f"tokens[{mode!r}]", single.get(mode)) for mode in ("light", "dark"))
    # The colours that belong to the accent do not fit a `primary` that is set by itself.
    light_scale, dark_scale = ({} if "primary" in mode else primary_scale for mode in (light, dark))
    return Theme(
        light={
            **_base_tokens(base_scale, _BASE_LIGHT),
            **_quiet_text(base_scale, "light"),
            **_primary_tokens(primary_scale, _PRIMARY_LIGHT_STEP),
            **_hover(light_scale, _PRIMARY_LIGHT_STEP),
            **_link(light_scale, _LINK_LIGHT_STEPS, base_scale.get("100", _MARKED_LIGHT)),
            **light,
        },
        dark={
            **_base_tokens(base_scale, _BASE_DARK),
            **_quiet_text(base_scale, "dark"),
            **_primary_tokens(primary_scale, _PRIMARY_DARK_STEP),
            **_hover(dark_scale, _PRIMARY_DARK_STEP),
            **_link(dark_scale, _LINK_DARK_STEPS, base_scale.get("800", _MARKED_DARK)),
            **dark,
        },
        radius=None if radius is None else _clean_length(radius),
    )


def _mapping(option: str, value: object) -> Mapping[str, object]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise ThemeError(f"{option} is a dictionary, not {value!r}.")
    return value


def _clean_tokens(option: str, tokens: object) -> dict[str, str]:
    clean = {}
    for name, value in _mapping(option, tokens).items():
        token = str(name).removeprefix("--")
        if not _TOKEN.match(token):
            raise ThemeError(f"{option}: {name!r} is not a token name.")
        try:
            clean[token] = css_color(value)
        except ThemeError as error:
            raise ThemeError(f"{option}[{name!r}]: {error}") from None
    return clean


def _clean_length(value: object) -> str:
    length = str(value).strip()
    if not _LENGTH.match(length):
        raise ThemeError(f"radius must be a length such as '0.5rem', not {length!r}.")
    # A stylesheet calculates with it, and there a zero needs a unit.
    return "0px" if length == "0" else length


def _base_tokens(scale: Mapping[str, str], steps: Mapping[str, str | None]) -> dict[str, str]:
    if not scale:
        return {}
    return {token: "#ffffff" if step is None else scale[step] for token, step in steps.items()}


def _quiet_text(scale: Mapping[str, str], mode: str) -> dict[str, str]:
    """The palest text that can be read on a marked row."""
    if not scale:
        return {}
    if mode == "light":
        # Step 500 of a grey is just not dark enough.
        return {
            "muted-foreground": _readable(
                [mix(scale["500"], scale["600"], 0.6), scale["700"], scale["800"]], scale["100"]
            )
        }
    return {"muted-foreground": _readable([scale["400"], scale["300"], scale["200"]], scale["800"])}


def _primary_tokens(scale: Mapping[str, str], step: str) -> dict[str, str]:
    if not scale:
        return {}
    color = scale[step]
    return {"primary": color, "primary-foreground": text_color(color, scale), "ring": color}


def _hover(scale: Mapping[str, str], step: str) -> dict[str, str]:
    """Under the pointer, an accent takes the neighbour step on which its text can be read better."""
    if not scale:
        return {}
    steps, text = list(scale), text_color(scale[step], scale)
    neighbours = (scale[steps[steps.index(step) + way]] for way in (-1, 1))
    return {"primary-hover": max(neighbours, key=lambda color: contrast(color, text))}


def _link(scale: Mapping[str, str], steps: Iterable[str], background: str) -> dict[str, str]:
    return {"link": _readable((scale[step] for step in steps), background)} if scale else {}


def _readable(colors: Iterable[str], background: str) -> str:
    """The first one that can be read on the background, and also when that has a tint, as the one of a badge."""
    return next(color for color in colors if contrast(color, background) >= READABLE + 0.2)


def render_css(theme: Theme) -> str:
    """The stylesheet for a theme. A token that is set for one mode only keeps Oat's value in the other."""

    def block(selector: str, declarations: Mapping[str, str]) -> str:
        body = "".join(f"--{name}:{value};" for name, value in declarations.items())
        return f"{selector}{{{body}}}" if body else ""

    radius = {}
    if theme.radius:
        radius = {
            "radius-small": f"calc({theme.radius} / 2)",
            "radius-medium": theme.radius,
            "radius-large": f"calc({theme.radius} * 1.5)",
        }
    return block(":root", radius) + block(":root:not(.dark)", theme.light) + block(":root.dark", theme.dark)
