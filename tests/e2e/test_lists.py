"""Core's own scripts, which need Tabler's, with the markup and the class names of this theme."""

import re

import pytest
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
    wrong, right = page.locator(".form-control.is-invalid").first, page.locator(".form-control:not(.is-invalid)").first
    expect(wrong).to_be_visible()
    border = "field => getComputedStyle(field).borderColor"
    assert wrong.evaluate(border) != right.evaluate(border)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_found_words_can_be_read(goto, contrast, scheme):
    page = goto("book/list?q=botchan", scheme)
    words = page.locator("tbody mark")
    expect(words.first).to_be_visible()
    assert min(contrast(word) for word in words.all()) >= 4.5


def test_a_page_that_does_not_exist_looks_like_that(goto):
    page = goto("book/list")
    expect(page.locator(".page-item.disabled > .page-link").first).to_have_css("opacity", "0.5")
    expect(page.locator(".page-item:not(.disabled) > .page-link").first).to_have_css("opacity", "1")


def test_all_some_or_no_rows_are_selected(goto):
    page = goto("book/list")
    every, first = page.locator("#select-all-rows"), page.locator("tbody input[type=checkbox]").first

    def picture() -> bytes:
        page.mouse.move(0, 0)
        return every.screenshot(animations="disabled")

    none = picture()
    first.check()
    some = picture()
    every.check()
    assert len({none, some, picture()}) == 3


def test_the_search_of_a_detail_page_is_beside_its_icon(goto):
    page = goto("sample/detail?pk=1")
    icon = page.locator(".input-icon-addon > svg").bounding_box()
    field = page.locator(".input-icon > input")
    padding = field.evaluate("field => parseFloat(getComputedStyle(field).paddingInlineStart)")
    assert field.bounding_box()["x"] + padding >= icon["x"] + icon["width"]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_field_for_several_values_says_what_it_is_for(goto, contrast, scheme):
    page = goto("book/create", scheme)
    field = page.locator(".select2-selection--multiple .select2-search__field").first
    assert contrast(field, "::placeholder") >= 4.5


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_arrows_of_a_json_value_can_be_seen(goto, contrast, scheme):
    arrow = goto("sample/list", scheme).locator(".json-toggle").first
    assert contrast(arrow, "::before") >= 4.5


def test_a_boolean_in_the_json_editor(goto):
    page = goto("sample/edit?pk=1")
    page.get_by_role("tab", name="Text and data").click()
    page.locator(".jsoneditor-expand-all").click()
    box = page.locator(".jsoneditor-tree input[type=checkbox]")
    expect(box).to_be_checked()
    size = box.bounding_box()
    assert min(size["width"], size["height"]) >= 12
