"""The static preview, opened as files."""

import re

import pytest
from playwright.sync_api import expect

MISSING = "This needs a server."


def open_index(page, preview):
    # The page leads on before it has loaded, so its own `load` may never come.
    page.goto(f"{preview.as_uri()}/index.html", wait_until="commit")


@pytest.fixture
def page(watched, preview):
    open_index(watched, preview)
    watched.wait_for_url("**/en/admin/index.html")
    return watched


def open_books(page):
    page.locator("#sidebar").get_by_role("link", name="Books").click()
    # A menu opens once the scripts have run.
    page.wait_for_url("**/book/list/index.html")


def test_pages_and_language(page):
    open_books(page)
    expect(page.locator("tbody tr")).to_have_count(10)
    page.get_by_role("button", name="Change language").click()
    page.get_by_role("link", name="Deutsch").click()
    expect(page).to_have_url(re.compile("/de/admin/book/list/index.html$"))
    expect(page.get_by_role("button", name="Sprache ändern")).to_be_visible()


@pytest.mark.parametrize(
    ("languages", "folder"),
    [(["de-AT"], "de"), (["sv-SE", "zh-TW"], "zh_Hant"), (["sv-SE"], "en")],
)
def test_the_language_of_the_browser(watched, preview, languages, folder):
    watched.add_init_script(f"Object.defineProperty(navigator, 'languages', {{ value: {languages} }})")
    open_index(watched, preview)
    expect(watched).to_have_url(re.compile(f"/{folder}/admin/index.html$"))


def test_relations_and_editors_answer(page):
    open_books(page)
    page.click("tbody tr:nth-child(2) td[data-sa-field=title] .inline-edit-value")
    expect(page.locator(".inline-edit-popover input")).to_have_value("Kokoro")
    page.click(".inline-edit-save")
    expect(page.locator(".inline-edit-popover")).to_contain_text(MISSING)
    page.goto(page.url.replace("/list/", "/create/"))
    page.click("#author + .select2-container .select2-selection")
    page.locator(".select2-dropdown .select2-search__field").fill("octavia")
    expect(page.locator(".select2-results__option")).to_have_text(["Octavia E. Butler"])


def test_what_needs_a_server(page):
    open_books(page)
    status = page.locator(".preview-bar [role=status]")
    row = page.locator("tbody tr").last
    row.locator("[data-bs-toggle=dropdown]").click()
    row.get_by_text("Publish").click()
    # Tabler's script does not close a dialog that has not opened completely.
    expect(page.locator("#modal-action")).to_be_focused()
    page.get_by_role("button", name="Yes, publish").click()
    expect(page.locator("#alertContainer .alert")).to_contain_text(MISSING)
    expect(status).to_contain_text(MISSING)
    page.get_by_role("button", name="Open user menu").click()
    page.get_by_role("button", name="Logout").click()
    page.get_by_role("button", name="Sign in").click()
    expect(page).to_have_url(re.compile("/en/admin/index.html$"))
