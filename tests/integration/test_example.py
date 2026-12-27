"""The example has every template of core, so the pictures and the browser tests see all of them."""

import os
import re
import subprocess
import sys
from pathlib import Path

import jinja2
import pytest
import starlette_admin
from app import build_app
from starlette.testclient import TestClient

import starlette_admin_oat

ROOT = Path(__file__).parents[2]
TEMPLATES = Path(starlette_admin.__file__).parent / "templates"
STATIC = Path(starlette_admin_oat.__file__).parent / "static"
FORMS = ("create", "edit?pk=1", "detail?pk=1")
PAGES = [
    "",
    "widgets",
    *(f"{key}/list" for key in ("book", "author", "tag", "sample")),
    *(f"{key}/{page}" for key in ("book", "author", "sample") for page in FORMS),
    "_api/book/inline-edit?pk=1&field=title",
    "missing",
]


@pytest.fixture
def rendered(monkeypatch: pytest.MonkeyPatch) -> set[str]:
    """The names of the templates of core that were read."""
    names: set[str] = set()
    get_source = jinja2.PackageLoader.get_source

    def record(self, environment, template):
        source = get_source(self, environment, template)
        names.add(template)
        return source

    monkeypatch.setattr(jinja2.PackageLoader, "get_source", record)
    return names


@pytest.fixture
def client(rendered: set[str]) -> TestClient:
    client = TestClient(build_app(), base_url="http://localhost/admin/")
    client.get("login")
    headers = {"X-CSRFToken": client.cookies["starlette_admin_csrftoken"]}
    client.post("login", data={"username": "admin", "password": "admin"}, headers=headers)
    return client


def test_every_template_of_core_is_in_the_example(client: TestClient, rendered: set[str]) -> None:
    for page in PAGES:
        assert client.get(page).status_code == (404 if page == "missing" else 200), page
    every = {path.relative_to(TEMPLATES).as_posix() for path in TEMPLATES.rglob("*.html")}
    assert every - rendered == set()


def test_every_icon_is_drawn() -> None:
    """One without a drawing is an empty place, and nothing reports it."""
    texts = [*ROOT.glob("example/*.py"), ROOT / "README.md", *ROOT.glob("docs/*.md")]
    used = re.findall(r"lu lu-([a-z][\w-]*)", "".join(file.read_text("utf-8") for file in texts))
    drawn = re.findall(r"\.lu-([\w-]+)\{--lu:", "".join(file.read_text("utf-8") for file in STATIC.rglob("*.css")))
    assert used
    assert set(used) - set(drawn) == set()


def test_no_files_are_left_behind(tmp_path):
    code = "import app; app.build_app(); print(app.gallery.FILES)"
    example = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT / "example",
        env={**os.environ, "TMPDIR": str(tmp_path)},
        check=True,
        capture_output=True,
        text=True,
    )
    assert Path(example.stdout.strip()).parent == tmp_path
    assert list(tmp_path.iterdir()) == []
