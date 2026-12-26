"""Every kind of page, as the browser gets it."""

import re

import pytest

from starlette_admin_oat import OatTheme, ThemeError, __version__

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
    ours = ["css/vendor/oat.min.css", "css/tokens.css", "css/tabler-compat.css", "css/theme.css", "css/lucide.css"]
    ours.append("css/widgets-compat.css")
    assert [name for name in names if name in ours] == ours
    # Tabler's script stays, its stylesheets and the font of core do not.
    assert "js/vendor/tabler.min.js" in names
    assert not [name for name in names if name.startswith("css/vendor/tabler")]
    assert "rsms.me" not in html
    assert f"css/theme.css?v={__version__}" in html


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
    assert re.findall(r'<a[^>]*aria-current="page"[^>]*href="([^"]*)"|href="([^"]*)"[^>]*aria-current="page"', sidebar)
    assert sidebar.count('aria-current="page"') == 1


def test_options(sign_in):
    html = sign_in(OatTheme(accent="teal", radius="0.5rem")).get("/admin/").text
    [style] = re.findall(r"<style>(:root.*?)</style>", html, re.S)
    assert "--primary:" in style
    assert "--radius-medium:0.5rem" in style
    assert "data-theme-choice" in html


def test_without_options_nothing_is_written_into_the_page(client):
    assert "<style>:root" not in client.get("/admin/").text


def test_a_fixed_colour_scheme(sign_in):
    html = sign_in(OatTheme(color_scheme="dark")).get("/admin/").text
    assert 'data-forced-theme="dark"' in html
    assert "data-theme-choice" not in html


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
