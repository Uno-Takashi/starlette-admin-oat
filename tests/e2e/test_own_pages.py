"""Templates of an application, as `docs/installation.md` shows them."""

import re
from pathlib import Path

import pytest

DOCUMENT = Path(__file__).parents[2] / "docs/installation.md"


@pytest.fixture
def templates_dir(tmp_path):
    [template] = re.findall(r"```jinja\n(.*?)```", DOCUMENT.read_text(encoding="utf-8"), re.DOTALL)
    (tmp_path / "layout.html").write_text(template)
    return str(tmp_path)


def test_the_text_below_the_menu_belongs_to_the_menu(goto):
    page = goto("book/list")
    text, link = page.locator("#sidebar").get_by_text("Version 4.2"), page.locator("#sidebar li a").first
    size = "(element) => getComputedStyle(element).fontSize"
    assert text.evaluate(size) == link.evaluate(size)
    box = text.bounding_box()
    assert box["x"] >= 8
    assert page.viewport_size["height"] - box["y"] - box["height"] >= 8
