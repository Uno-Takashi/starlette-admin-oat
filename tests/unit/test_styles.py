"""The contract of the stylesheets that are written for any theme: they know Tabler's tokens and nothing of Oat."""

import re
from pathlib import Path

import pytest

import starlette_admin_oat

CSS = Path(starlette_admin_oat.__file__).parent / "static/starlette_admin_oat/css"
SHARED = ["tabler-compat.css", "colors.css", "widgets-compat.css"]


def read(name: str) -> str:
    return re.sub(r"/\*.*?\*/", "", (CSS / name).read_text(encoding="utf-8"), flags=re.S)


@pytest.mark.parametrize("name", SHARED)
def test_only_tokens_of_tabler_are_read(name):
    used = set(re.findall(r"var\(\s*(--[\w-]+)", read(name)))
    assert used
    assert not {token for token in used if not token.startswith(("--tblr-", "--_"))}


def test_every_token_without_a_fallback_is_defined():
    used = {token for name in SHARED for token in re.findall(r"var\(\s*(--tblr-[\w-]+)\s*\)", read(name))}
    assert used - set(re.findall(r"(--tblr-[\w-]+)\s*:", read("tokens.css"))) == set()


@pytest.mark.parametrize("name", SHARED)
def test_no_colour_is_written_down(name):
    """Every colour comes from a token, so dark mode and the options reach everything. Only shade is black."""
    names = "black|white|gr[ae]y|silver|red|green|blue|navy|teal|yellow|orange|brown|purple|pink|gold|crimson"
    functions = r"(?:rgb|hsl|hwb|lab|lch|oklab|oklch)a?\((?!0 0 0 /|from var)[^)]*\)"
    value = rf"[:\s,(](#[0-9a-f]{{3,8}}|(?:{names})|{functions})(?=[\s,);])(?=[^{{}}]*[;}}])"
    assert re.findall(value, read(name), re.IGNORECASE) == []


def test_the_order_of_the_layers():
    """The first time that a page names a layer decides about its place."""
    files = ["vendor/oat.min", "tokens", "tabler-compat", "colors", "theme", "lucide"]
    css = "".join(read(f"{name}.css") for name in files)
    names = [name.strip() for group in re.findall(r"@layer ([\w,. -]+)[{;]", css) for name in group.split(",")]
    order = ["theme", "base", "components", "animations", "utilities", "compat", "compat-utilities", "admin"]
    assert [name for name in dict.fromkeys(names) if name in order] == order
