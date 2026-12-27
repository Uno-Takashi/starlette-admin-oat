"""Browser tests against the example on a running server.

`E2E_BROWSER=firefox` or `E2E_BROWSER=webkit` (the engine of Safari) runs them in another browser.
"""

import os
import re
import threading
import time
from collections.abc import Callable

import pytest
import uvicorn
from app import build_app
from playwright.sync_api import Browser, ConsoleMessage, Error, Page, Response, Route, expect, sync_playwright
from starlette_admin.theme import BaseTheme

BROWSER = os.environ.get("E2E_BROWSER", "chromium")
# Milliseconds. Several Firefoxes at once are slow.
PATIENCE = 20_000 if BROWSER == "firefox" else 8_000
expect.set_options(timeout=PATIENCE)

# TinyMCE comes from this server.
CDN = re.compile(r"^https://cdn\.jsdelivr\.net/")
WITHOUT_EDITOR = "jQuery.fn.tinymce = function () { return this; };"


def pytest_collection_modifyitems(items):
    for item in items:
        if "/e2e/" in item.path.as_posix():
            item.add_marker(pytest.mark.e2e)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright[BROWSER].launch()
        yield browser
        browser.close()


@pytest.fixture
def theme() -> BaseTheme | None:
    """What the example gets. `None` is this theme with the options of the environment."""
    return None


@pytest.fixture
def templates_dir() -> str:
    """The folder with the templates of the application"""
    return "templates"


@pytest.fixture
def server(theme: BaseTheme | None, templates_dir: str):
    """The address of the example, with its first data."""
    server = uvicorn.Server(uvicorn.Config(build_app(theme, templates_dir), port=0, log_level="critical"))
    thread = threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    server.force_exit = True
    thread.join()


def is_problem(message: ConsoleMessage) -> bool:
    # Pages may answer with an error on purpose, such as a form with mistakes. The status is what Firefox says of a font
    # when the page was left before it had loaded; a missing one has another.
    known = r"Failed to load resource|status=2152398850"
    return message.type == "error" and not re.search(known, message.text)


def is_missing(answer: Response) -> bool:
    return answer.status >= 400 and answer.request.resource_type != "document"


@pytest.fixture
def watched(browser: Browser, server: str):
    """A new page. Every error on it fails the test, and every file that does not load.

    It needs the server until it is closed: the last page of a test may still load.
    """
    context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="en", reduced_motion="reduce")
    context.route(CDN, lambda route: route.fulfill(content_type="text/javascript", body=WITHOUT_EDITOR))
    page = context.new_page()
    problems: list[str] = []
    page.on("pageerror", lambda error: problems.append(f"{error}"))
    page.on("console", lambda message: is_problem(message) and problems.append(message.text))
    page.on("response", lambda answer: is_missing(answer) and problems.append(f"{answer.status} {answer.url}"))
    page.set_default_timeout(PATIENCE)
    # The first page of a fresh Firefox takes much longer than the others.
    page.set_default_navigation_timeout(3 * PATIENCE)
    yield page
    page.wait_for_load_state()
    context.close()
    assert problems == []


def load(route: Route) -> dict:
    for _ in range(4):
        try:
            answer = route.fetch(timeout=PATIENCE / 2)
            break
        except Error as error:
            failure = error
    else:
        raise failure
    # The body is no longer compressed.
    headers = {
        name: value for name, value in answer.headers.items() if name not in ("content-encoding", "content-length")
    }
    return {"status": answer.status, "headers": headers, "body": answer.body()}


@pytest.fixture(scope="session")
def editor_files() -> dict[str, dict]:
    """The files of TinyMCE, by address."""
    return {}


@pytest.fixture
def editor(watched: Page, editor_files: dict[str, dict]):
    """The real TinyMCE. Its files are loaded once, and without them the test is skipped."""
    if not editor_files:
        try:
            watched.request.get("https://cdn.jsdelivr.net/", timeout=PATIENCE)
        except Error as error:
            pytest.skip(f"cdn.jsdelivr.net does not answer: {error}")

    def answer(route: Route) -> None:
        url = route.request.url
        if url not in editor_files:
            editor_files[url] = load(route)
        route.fulfill(**editor_files[url])

    watched.route(CDN, answer)
    yield
    watched.wait_for_load_state()
    watched.unroute_all(behavior="ignoreErrors")


@pytest.fixture
def goto(watched: Page, server: str) -> Callable[..., Page]:
    """`goto("book/list")` opens a page of the admin as the user "admin", `goto("book/list", "dark")` in this scheme."""
    watched.goto(f"{server}/admin/login")
    watched.fill("#username", "admin")
    watched.fill("#password", "admin")
    watched.click("form [type=submit]")
    watched.wait_for_url(f"{server}/admin/")

    def goto(path: str = "", scheme: str | None = None) -> Page:
        if scheme:
            watched.emulate_media(color_scheme=scheme)
        watched.goto(f"{server}/admin/{path}")
        return watched

    return goto


# How well the text of an element can be read on everything that is behind it, as WCAG computes it
CONTRAST = """(element, part) => {
    const context = (window.paper ??= document.createElement('canvas').getContext('2d', { willReadFrequently: true }));
    const paint = (color) => {
        context.fillStyle = color;
        context.fillRect(0, 0, 1, 1);
        const [r, g, b] = [...context.getImageData(0, 0, 1, 1).data].map((value) => {
            const share = value / 255;
            return share <= 0.04045 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const behind = [];
    for (let box = element; box; box = box.parentElement) behind.unshift(getComputedStyle(box).backgroundColor);
    const ground = ['white', ...behind].map(paint).at(-1);
    const text = paint(getComputedStyle(element, part).color);
    return (Math.max(ground, text) + 0.05) / (Math.min(ground, text) + 0.05);
}"""


@pytest.fixture
def contrast() -> Callable[..., float]:
    """`contrast(locator)`, or `contrast(locator, "::placeholder")` for a part of it."""
    return lambda locator, part=None: locator.evaluate(CONTRAST, part)


@pytest.fixture
def contrast_script() -> str:
    return CONTRAST
