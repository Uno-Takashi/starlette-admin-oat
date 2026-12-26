"""From the options of the theme to Oat's tokens and the stylesheet that sets them."""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from ._palettes import PALETTES
from .colors import css_color, text_color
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


@dataclass(frozen=True, slots=True)
class Theme:
    light: Mapping[str, str] = field(default_factory=dict)
    dark: Mapping[str, str] = field(default_factory=dict)
    radius: str | None = None

    def __bool__(self) -> bool:
        return bool(self.light or self.dark or self.radius)


def palette(name: str) -> Mapping[str, str]:
    try:
        return PALETTES[name.strip().lower()]
    except KeyError:
        raise ThemeError(f"{name!r} is not a known colour. Known: {', '.join(sorted(PALETTES))}.") from None


def build_theme(
    *,
    accent: str | None = None,
    base: str | None = None,
    tokens: Mapping[str, Mapping[str, object]] | None = None,
    radius: str | None = None,
) -> Theme:
    """Combine the options. A single token wins over the named colours."""
    base_scale = palette(base) if base else {}
    primary_scale = palette(accent) if accent else {}
    single = tokens or {}
    if unknown := single.keys() - {"light", "dark"}:
        raise ThemeError(f"Tokens are set for 'light' and 'dark', not for {', '.join(sorted(unknown))}.")
    return Theme(
        light={
            **_base_tokens(base_scale, _BASE_LIGHT),
            **_quiet_text(base_scale),
            **_primary_tokens(primary_scale, _PRIMARY_LIGHT_STEP),
            **_clean_tokens(single.get("light")),
        },
        dark={
            **_base_tokens(base_scale, _BASE_DARK),
            **_primary_tokens(primary_scale, _PRIMARY_DARK_STEP),
            **_clean_tokens(single.get("dark")),
        },
        radius=None if radius is None else _clean_length(radius),
    )


def _clean_tokens(tokens: Mapping[str, object] | None) -> dict[str, str]:
    clean = {}
    for name, value in (tokens or {}).items():
        token = name.removeprefix("--")
        if not _TOKEN.match(token):
            raise ThemeError(f"{name!r} is not a token name.")
        clean[token] = css_color(value)
    return clean


def _clean_length(value: object) -> str:
    length = str(value).strip()
    if not _LENGTH.match(length):
        raise ThemeError(f"The radius must be a length such as '0.5rem', not {length!r}.")
    return length


def _base_tokens(scale: Mapping[str, str], steps: Mapping[str, str | None]) -> dict[str, str]:
    if not scale:
        return {}
    return {token: "#ffffff" if step is None else scale[step] for token, step in steps.items()}


def _quiet_text(scale: Mapping[str, str]) -> dict[str, str]:
    """Step 500 alone is a little too light for text on step 100 of the same scale."""
    if not scale:
        return {}
    return {"muted-foreground": f"color-mix(in oklab, {scale['500']} 60%, {scale['600']})"}


def _primary_tokens(scale: Mapping[str, str], step: str) -> dict[str, str]:
    if not scale:
        return {}
    color = scale[step]
    return {"primary": color, "primary-foreground": text_color(color, scale), "ring": color}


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
