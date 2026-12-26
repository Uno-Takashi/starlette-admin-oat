"""The contract of the stylesheets that are written for any theme: they know Tabler's tokens and nothing of Oat."""

import re
from pathlib import Path

import pytest

import starlette_admin_oat

CSS = Path(starlette_admin_oat.__file__).parent / "static/starlette_admin_oat/css"
SHARED = ["tabler-compat.css", "widgets-compat.css"]


def read(name: str) -> str:
    return re.sub(r"/\*.*?\*/", "", (CSS / name).read_text(encoding="utf-8"), flags=re.S)


@pytest.mark.parametrize("name", SHARED)
def test_only_tokens_of_tabler_are_read(name):
    used = set(re.findall(r"var\(\s*(--[\w-]+)", read(name)))
    assert used
    assert not {token for token in used if not token.startswith(("--tblr-", "--_"))}


def test_every_token_is_defined():
    used = {token for name in SHARED for token in re.findall(r"var\(\s*(--tblr-[\w-]+)", read(name))}
    assert used - set(re.findall(r"(--tblr-[\w-]+)\s*:", read("tokens.css"))) == set()


@pytest.mark.parametrize("name", SHARED)
def test_no_colour_is_written_down(name):
    """Every colour comes from a token, so dark mode and the options reach everything. Only shade is black."""
    colour = r"#[0-9a-f]{3,8}\b(?![^{]*\{)|\b(?:rgb|hsl|oklch)a?\((?!0 0 0 /|from var).*?\)"
    colours = re.findall(colour, read(name), re.IGNORECASE)
    assert colours == []


def test_the_order_of_the_layers():
    """The stylesheet of an application is in no layer, so it wins without `!important`."""
    assert "@layer compat" in read("tabler-compat.css")
    assert "@layer admin" in read("theme.css")
