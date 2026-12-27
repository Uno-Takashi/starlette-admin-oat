"""Colours: how CSS writes them, and how well one can be read on another."""

import math
import re
from collections.abc import Mapping
from typing import TypeAlias

from ._css_names import COLOR_NAMES
from .errors import ThemeError

READABLE = 4.5
"""The contrast that WCAG asks for."""

_NUMBER = r"(?:[+-]?\d*\.?\d+(?:e[+-]?\d+)?(?:%|deg|g?rad|turn)?|none)"
_FUNCTION_COLOR = re.compile(
    r"(?:(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(|color\(\s*[a-z][a-z0-9-]*\s)"
    rf"\s*{_NUMBER}(?:(?:\s+|\s*,\s*){_NUMBER}){{2}}(?:\s*[,/]\s*{_NUMBER})?\s*\)\Z",
    re.IGNORECASE,
)
_HEX_COLOR = re.compile(r"#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})\Z", re.IGNORECASE)
_REFERENCE = re.compile(r"var\(--[a-z0-9-]+\)\Z", re.IGNORECASE)
_CHANNELS = re.compile(r"\d{1,3}[\s,]+\d{1,3}[\s,]+\d{1,3}\Z")
# A step of a palette. A grey has no hue.
_STEP = re.compile(r"oklch\(([\d.]+)% ([\d.]+) ([\d.]+|none)\)\Z")

Channels: TypeAlias = tuple[float, ...]
"""Red, green and blue in linear light, from 0 to 1."""


def css_color(value: object) -> str:
    """A colour that is safe to write into a stylesheet. `R G B` channels are accepted as well."""
    text = str(value).strip()
    if _CHANNELS.match(text):
        return f"rgb({' '.join(re.split(r'[ ,]+', text))})"
    if text.lower() in COLOR_NAMES or any(p.match(text) for p in (_FUNCTION_COLOR, _HEX_COLOR, _REFERENCE)):
        return text
    raise ThemeError(f"{text!r} is not a CSS colour.")


def contrast(first: str, second: str) -> float:
    """The WCAG contrast ratio of two colours: steps of a palette, or `#rrggbb`."""
    darker, lighter = sorted((_luminance(first), _luminance(second)))
    return (lighter + 0.05) / (darker + 0.05)


def mix(first: str, second: str, share: float) -> str:
    """The first colour with this share, the second one with the rest."""
    linear = (share * a + (1 - share) * b for a, b in zip(_linear(first), _linear(second), strict=True))
    srgb = (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in linear)
    return "#" + "".join(f"{round(255 * v):02x}" for v in srgb)


def text_color(background: str, scale: Mapping[str, str]) -> str:
    """The lightest or darkest step of the scale. Where neither can be read well enough, white or black."""

    def best(*colors: str) -> str:
        return max(colors, key=lambda color: contrast(background, color))

    step = best(scale["50"], scale["950"])
    return step if contrast(background, step) >= READABLE else best("#ffffff", "#000000")


def _luminance(color: str) -> float:
    red, green, blue = _linear(color)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _linear(color: str) -> Channels:
    """Cut off at the edges of sRGB. The matrices are those of the definition of Oklab."""
    if not (step := _STEP.match(color)):
        srgb = (int(color[place : place + 2], 16) / 255 for place in (1, 3, 5))
        return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in srgb)
    lightness, chroma = float(step[1]) / 100, float(step[2])
    hue = 0 if step[3] == "none" else math.radians(float(step[3]))
    a, b = chroma * math.cos(hue), chroma * math.sin(hue)
    long = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    medium = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    short = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    linear = (
        4.0767416621 * long - 3.3077115913 * medium + 0.2309699292 * short,
        -1.2684380046 * long + 2.6097574011 * medium - 0.3413193965 * short,
        -0.0041960863 * long - 0.7034186147 * medium + 1.7076147010 * short,
    )
    return tuple(min(max(channel, 0.0), 1.0) for channel in linear)
