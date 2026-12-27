"""Every kind of page, as the browser gets it."""

import re
from pathlib import Path

import pytest
from starlette.applications import Starlette
from starlette.testclient import TestClient
from starlette_admin import BaseAdmin

from starlette_admin_oat import OatTheme, ThemeError, __version__
from starlette_admin_oat.domain._palettes import PALETTES

PAGES = {
    "": "Home",
    "book/list": "Books",
    "book/create": "Books",
    "book/edit?pk=1": "Books",
    "book/detail?pk=1": "Book",
    "sample/list": "Samples",
    "sample/create": "Samples",
    "sample/edit?pk=1": "Samples",
    "sample/detail?pk=1": "Sample",
    "widgets": "Widgets",
}


def headings(html: str) -> list[str]:
    return [" ".join(re.sub(r"<[^>]+>", " ", text).split()) for text in re.findall(r"<h1.*?</h1>", html, re.S)]


@pytest.mark.parametrize("path", PAGES)
def test_pages(client, path):
    response = client.get(f"/admin/{path}")
    assert response.status_code == 200
    [heading] = headings(response.text)
    assert PAGES[path] in heading


@pytest.mark.parametrize("path", PAGES)
def test_the_files_of_a_page(client, path):
    html = client.get(f"/admin/{path}").text
    files = re.findall(r'(?:href|src)="http://testserver(/admin/static/[^"]+)"', html)
    assert not [file for file in files if client.get(file).status_code != 200]
    names = [file.partition("/static/")[2].partition("?")[0] for file in files]
    # The order of the links is the order of the cascade layers.
    ours = ["vendor/oat.min", "tokens", "tabler-compat", "colors", "theme", "lucide", "widgets-compat"]
    links = re.findall(r"/static/starlette_admin_oat/css/(.+?)\.css\?v=(.+?)\"", html)
    assert links == [(name, __version__) for name in ours]
    # Tabler's script stays, its stylesheets and the font of core do not.
    assert "js/vendor/tabler.min.js" in names
    assert not [name for name in names if name.startswith("css/vendor/tabler")]
    assert "rsms.me" not in html


def test_a_file_of_the_application_does_not_replace_one_of_the_theme(tmp_path):
    for name in ["css/theme.css", "css/tokens.css", "js/shell.js"]:
        file = tmp_path / name
        file.parent.mkdir(exist_ok=True)
        file.write_text("of the application")
    app = Starlette()
    BaseAdmin(theme=OatTheme(), static_dir=str(tmp_path), secret_key="secret").mount_to(app)
    client = TestClient(app)
    files = re.findall(r'(?:href|src)="http://testserver(/admin/static/[^"]+)"', client.get("/admin/").text)
    assert files
    assert not [file for file in files if client.get(file).text == "of the application"]


def test_a_file_of_the_application_at_the_path_of_the_theme_replaces_it(tmp_path):
    path = "starlette_admin_oat/css/theme.css"
    assert f"`{path}`" in (Path(__file__).parents[2] / "docs/installation.md").read_text(encoding="utf-8")
    (tmp_path / path).parent.mkdir(parents=True)
    (tmp_path / path).write_text("of the application")
    app = Starlette()
    BaseAdmin(theme=OatTheme(), static_dir=str(tmp_path), secret_key="secret").mount_to(app)
    assert TestClient(app).get(f"/admin/static/{path}").text == "of the application"


def test_a_page_that_does_not_exist(client):
    response = client.get("/admin/book/detail?pk=9999")
    assert response.status_code == 404
    assert headings(response.text) == ["404 Not Found"]


def test_login(client):
    visitor = type(client)(client.app)
    page = visitor.get("/admin/")
    assert page.url.path == "/admin/login"
    assert "data-password-toggle" in page.text
    assert 'id="sidebar"' not in page.text
    token = visitor.cookies["starlette_admin_csrftoken"]
    form = {"username": "admin", "password": "wrong"}
    answer = visitor.post("/admin/login", data=form, headers={"X-CSRFToken": token})
    assert "Invalid username or password" in answer.text


def test_the_actions_of_the_example(sign_in):
    client = sign_in()
    client.post("/admin/_api/book/action?name=publish_all&pks=1&pks=3").raise_for_status()
    assert "2 book(s) published." in client.get("/admin/book/list").text
    client.post("/admin/_api/book/row-action?name=publish&pk=4").raise_for_status()
    assert "1 book(s) published." in client.get("/admin/book/list").text


def test_the_current_page_is_marked(client):
    html = client.get("/admin/book/list").text
    sidebar = html[html.index('id="sidebar"') : html.index("</aside>")]
    [link] = re.findall(r'<a[^>]*aria-current="page"[^>]*>', sidebar)
    assert 'href="http://testserver/admin/book/list"' in link


def test_options(sign_in):
    theme = OatTheme(accent="teal", base="slate", radius="0.5rem", tokens={"dark": {"primary": "#123456"}})
    html = sign_in(theme).get("/admin/").text
    [style] = re.findall(r"<style>(:root.*?)</style>", html, re.S)
    root, light, dark = re.findall(r"\{(.*?)\}", style)
    assert "--radius-medium:0.5rem" in root
    assert f"--primary:{PALETTES['teal']['600']};" in light
    assert f"--foreground:{PALETTES['slate']['900']};" in light
    assert "--primary:#123456;" in dark


def test_every_icon_of_the_shell_has_a_picture(sign_in):
    client = sign_in()
    page = client.get("/admin/book/list").text
    client.cookies.clear()
    login = client.get("/admin/login").text
    for html in (page, login):
        icons = re.findall(r'<i class="([^"]*)"', html)
        assert icons
        assert [icon for icon in icons if not re.search(r"\b(?:lu|fa)-", icon)] == []


def test_without_options_nothing_is_written_into_the_page(client):
    assert "<style>:root" not in client.get("/admin/").text


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_fixed_colour_scheme(sign_in, scheme):
    html = sign_in(OatTheme(color_scheme=scheme)).get("/admin/").text
    [root] = re.findall(r"<html[^>]*>", html)
    assert f' data-forced-theme="{scheme}"' in root
    assert "data-theme-choice" not in html


def test_each_user_chooses_the_colour_scheme(client):
    html = client.get("/admin/").text
    assert "data-forced-theme" not in html
    assert re.findall(r'data-theme-choice="(\w+)"', html) == ["light", "dark", "auto"]


@pytest.mark.parametrize(
    "options",
    [
        {"tokens": {"light": {"primary": "</style><script>"}}},
        {"color_scheme": "night"},
        {"accent": "bleu"},
    ],
)
def test_mistakes_are_reported_when_the_application_starts(options):
    with pytest.raises(ThemeError):
        OatTheme(**options)
