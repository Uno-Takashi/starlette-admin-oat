"""Core's own scripts, which need Tabler's, with the markup and the class names of this theme."""

import re

from playwright.sync_api import expect


def test_row_action_with_a_dialog(goto):
    page = goto("book/list")
    row = page.locator("tbody tr").nth(2)
    expect(row).to_contain_text("archived")
    row.locator("[data-bs-toggle=dropdown]").click()
    row.get_by_text("Publish").click()
    page.get_by_role("button", name="Yes, publish").click()
    expect(page.locator("#alertContainer .alert")).to_contain_text("1 book(s) published.")
    expect(page.locator("tbody tr").nth(2)).to_contain_text("published")


def test_action_on_several_rows(goto):
    page = goto("book/list")
    page.locator("#select-all-rows").check()
    page.locator("#actions-dropdown > button, .dropdown:has([data-sa-name=publish_all]) > button").first.click()
    page.get_by_text("Mark as published").click()
    page.get_by_role("button", name="Yes, publish").click()
    expect(page.locator("#alertContainer .alert")).to_contain_text("10 book(s) published.")
    expect(page.locator("tbody tr", has_text="published")).to_have_count(10)


def test_a_cell_is_edited_in_the_list(goto):
    page = goto("book/list")
    page.click("tbody tr:nth-child(2) td[data-sa-field=title] .inline-edit-value")
    page.fill(".inline-edit-popover input", "Kokoro, again")
    page.click(".inline-edit-save")
    expect(page.locator("tbody tr").nth(1)).to_contain_text("Kokoro, again")


def test_search_and_filter(goto):
    page = goto("book/list?q=botchan")
    expect(page.locator("tbody tr")).to_have_count(2)
    page.click("#filter-builder-dropdown > button")
    page.click("#add-filter-row")
    expect(page.locator(".filter-row").first).to_be_visible()


def test_a_relation_is_chosen(goto):
    page = goto("book/edit?pk=1")
    page.click("#author + .select2-container .select2-selection")
    page.locator(".select2-dropdown .select2-search__field").fill("octavia")
    page.locator(".select2-results__option", has_text="Octavia E. Butler").click()
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page).to_have_url(re.compile("/book/list"))
    page.goto(page.url.partition("/admin/")[0] + "/admin/book/detail?pk=1")
    expect(page.get_by_role("link", name="Octavia E. Butler")).to_be_visible()


def test_errors_are_at_their_fields(goto):
    page = goto("sample/create")
    page.evaluate("document.querySelectorAll('form').forEach(form => form.noValidate = true)")
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.locator(".is-invalid").first).to_be_visible()
