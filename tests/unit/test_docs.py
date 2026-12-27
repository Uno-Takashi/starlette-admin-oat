"""The documents name everything that exists, and nothing that does not."""

import ast
import importlib
import inspect
import json
import re
import textwrap
import tomllib
from pathlib import Path

import pytest

import starlette_admin_oat
from starlette_admin_oat import OatTheme, ThemeError
from starlette_admin_oat.domain._palettes import PALETTES
from starlette_admin_oat.domain.colors import css_color

ROOT = Path(__file__).parents[2]
DOCUMENTS = [ROOT / "README.md", ROOT / "CHANGELOG.md", *sorted((ROOT / "docs").glob("*.md"))]
BLOCK = re.compile(r"^( *)```(\w+)\n(.*?)^\1```$", re.MULTILINE | re.DOTALL)


def text(name: str) -> str:
    return (ROOT / "docs" / name).read_text(encoding="utf-8")


def blocks(document: Path, language: str) -> list[str]:
    return [
        textwrap.dedent(code)
        for _, found, code in BLOCK.findall(document.read_text(encoding="utf-8"))
        if found == language
    ]


def anchors(document: Path) -> set[str]:
    """The names that GitHub gives to headings."""
    headings = re.findall(r"^#+ (.+)$", document.read_text(encoding="utf-8"), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda document: document.name)
def test_links(document):
    for target in re.findall(r"\]\(([^)\s]+)\)", document.read_text(encoding="utf-8")):
        if not target.startswith("http"):
            path, _, anchor = target.partition("#")
            linked = (document.parent / path).resolve() if path else document
            assert linked.exists(), target
            assert not anchor or anchor in anchors(linked), target


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda document: document.name)
def test_python_examples(document):
    for code in blocks(document, "python"):
        for node in ast.walk(ast.parse(code)):
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("starlette_admin_oat"):
                module = importlib.import_module(node.module)
                for name in node.names:
                    assert hasattr(module, name.name), f"{node.module}.{name.name}"


def options() -> list[str]:
    return [name for name in inspect.signature(OatTheme).parameters if name != "self"]


def test_every_option_is_described():
    described = re.findall(r"^\| `(\w+)` \|", text("options.md"), re.MULTILINE)
    assert described == options()


def test_every_colour_and_token_is_described():
    [colours] = re.findall(r"^## Colours$(.*?)^An accent", text("options.md"), re.MULTILINE | re.DOTALL)
    assert set(re.findall(r"`(\w+)`", colours)) == PALETTES.keys()
    assert f"The {len(PALETTES)} colours" in (ROOT / "README.md").read_text(encoding="utf-8")
    [tokens] = re.findall(r"^The tokens are.*?dashes: (.*?)\.$", text("options.md"), re.MULTILINE | re.DOTALL)
    static = Path(starlette_admin_oat.__file__).parent / "static/starlette_admin_oat/css"
    css = "".join((static / name).read_text(encoding="utf-8") for name in ("vendor/oat.min.css", "tokens.css"))
    described = set(re.findall(r"`([\w-]+)`", tokens))
    assert not [token for token in described if f"--{token}:" not in css]
    options = OatTheme(accent="teal", base="slate").config.css
    assert set(re.findall(r"--([\w-]+):", options)) - described == set()


def test_every_stylesheet_is_described():
    static = Path(starlette_admin_oat.__file__).parent / "static/starlette_admin_oat/css"
    for file in static.rglob("*.css"):
        assert f"`{file.relative_to(static).as_posix()}`" in text("stylesheets.md"), file


def test_the_contract_is_complete():
    contract = (ROOT / "specs/001-oat-theme/contracts/public-api.md").read_text(encoding="utf-8")
    assert re.findall(r"^\| `(\w+)` \|", contract, re.MULTILINE) == options()
    # `OatConfig` is what the templates read.
    assert {*re.findall(r"\b(Oat[A-Z]\w+|ThemeError)\b", contract), "OatConfig"} == set(starlette_admin_oat.__all__)


def test_the_versions_are_the_same_everywhere():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    versions = re.findall(r"Python :: (3\.\d+)", "\n".join(project["classifiers"]))
    assert project["requires-python"] == f">={versions[0]}"
    assert f"| Python | {', '.join(versions)} |" in text("installation.md")
    assert f"on Python {versions[0]} to {versions[-1]}." in (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"PYTHON = {json.dumps(versions)}" in (ROOT / "noxfile.py").read_text(encoding="utf-8")
    # The source archive has no workflows.
    if (workflow := ROOT / ".github/workflows/ci.yml").exists():
        assert f"python: {json.dumps(versions)}" in workflow.read_text(encoding="utf-8")


def test_the_notations_of_a_colour():
    pattern = r"^A value is (.*?)\. Anything else, (.*?), raises"
    [(accepted, refused)] = re.findall(pattern, text("options.md"), re.MULTILINE | re.DOTALL)
    examples = {"var": "--primary", "color": "srgb 1 0 0"}
    accepted, refused = (re.findall(r"`([\w-]+)\(\)`", names) for names in (accepted, refused))
    assert accepted
    assert refused
    for name in accepted:
        assert css_color(f"{name}({examples.get(name, '10 20 30')})")
    for name in refused:
        with pytest.raises(ThemeError):
            css_color(f"{name}(red, blue)")
