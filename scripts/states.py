"""The states of the example that the pictures and the browser tests look at: every page, and what opens on it."""

from collections.abc import Callable
from typing import NamedTuple

from playwright.sync_api import Page

Act = Callable[[Page], None]


class State(NamedTuple):
    path: str
    act: Act | None = None
    whole_page: bool = False
    on_desktop: bool = True
    on_phone: bool = False
    changes_data: bool = False


def click(selector: str) -> Act:
    return lambda page: page.click(selector)


def drawer(page: Page) -> None:
    page.click("[data-sidebar-toggle]")
    # It has arrived when its first link can be clicked.
    page.locator("#sidebar a").first.click(trial=True)


def language_menu(page: Page) -> None:
    page.click(".dropdown:has(.language-switcher-item) > [data-bs-toggle]:visible")


def row_menu(page: Page) -> None:
    page.click("tbody tr:nth-child(3) [data-bs-toggle=dropdown]")


def modal(page: Page) -> None:
    row_menu(page)
    page.click(".dropdown-menu.show [data-sa-name=publish]")
    page.wait_for_selector("#modal-action.show")


def export_modal(page: Page) -> None:
    page.click("[data-sa-name=export]")
    page.wait_for_selector("#modal-action.show :is(select, input)")


def inline_edit(page: Page) -> None:
    page.click("tbody tr:nth-child(2) td[data-sa-field=title] .inline-edit-value")
    page.wait_for_selector(".inline-edit-popover input")


def inline_edit_relation(page: Page) -> None:
    # Not on the link in the cell: that one opens the author.
    page.locator("tbody tr:nth-child(2) td[data-sa-field=author]").click(position={"x": 4, "y": 4})
    page.wait_for_selector(".inline-edit-popover .select2-container")
    page.click(".inline-edit-popover .select2-selection")
    page.wait_for_selector(".select2-results__option--selectable")


def inline_edit_saved(page: Page) -> None:
    inline_edit(page)
    page.fill(".inline-edit-popover input", "Kokoro, again")
    page.click(".inline-edit-save")
    page.wait_for_selector("#alertContainer .alert")


def select2(page: Page) -> None:
    page.click("#author + .select2-container .select2-selection")
    page.wait_for_selector(".select2-results__option--selectable")


def calendar(page: Page) -> None:
    page.click("#published_on ~ input")
    page.wait_for_selector(".flatpickr-calendar.open")


def invalid(page: Page) -> None:
    """What the browser says about a form."""
    page.click(".card-footer button:not([name])")


def server_errors(page: Page) -> None:
    """What the server says, when the browser does not check the form first."""
    page.evaluate("document.querySelectorAll('form').forEach(form => form.noValidate = true)")
    page.click(".card-footer button:not([name])")
    page.wait_for_selector(".is-invalid, .invalid-feedback")


def filters(page: Page) -> None:
    page.click("#filter-builder-dropdown > button")
    page.click("#add-filter-row")
    page.click("#add-filter-group")


def filtered(page: Page) -> None:
    page.click("#filter-builder-dropdown > button")
    page.click("#add-filter-row")
    page.fill(".filter-row-value", "1")
    page.click("#filter-form [type=submit]")
    page.wait_for_selector("#active-filters")
    # A tooltip opens once the scripts have run.
    page.wait_for_load_state()
    page.hover("#active-filters [data-bs-toggle=tooltip]")
    page.wait_for_selector(".tooltip.show")


CSV = b"title,status,author,in_stock\nThe Waves,draft,1,true\nOrlando,published,2,false\nNo author,unknown,99,maybe\n"


def import_dialog(page: Page) -> None:
    page.click("[data-bs-target='#modal-import']")
    page.wait_for_selector("#modal-import.show")


def preview_import(page: Page, name: str, content: bytes) -> None:
    import_dialog(page)
    page.set_input_files("#import-file", {"name": name, "mimeType": "text/csv", "buffer": content})
    page.click("#import-submit")
    page.wait_for_selector("#import-preview-sample table")


def import_preview(page: Page) -> None:
    preview_import(page, "books.csv", CSV)


def import_result(page: Page) -> None:
    preview_import(page, "tags.csv", b"name\nnovel\npoem\n")
    page.click("#import-submit")
    page.wait_for_selector("#import-result-summary > *")


def tab(label: str) -> Act:
    def act(page: Page) -> None:
        page.get_by_role("tab", name=label).click()
        page.get_by_role("tabpanel", name=label).wait_for()

    return act


def code(page: Page) -> None:
    tab("Text and data")(page)
    page.click(".jsoneditor-modes button")
    page.click(".jsoneditor-contextmenu button:has-text('Code')")
    page.wait_for_selector(".ace_editor .ace_string")


def help_popover(page: Page) -> None:
    page.click(".form-help")
    page.wait_for_selector(".popover.show")


def wrong_password(page: Page) -> None:
    page.fill("#username", "admin")
    page.fill("#password", "wrong")
    page.click("form [type=submit]")
    page.wait_for_selector(".alert, .invalid-feedback")


STATES: dict[str, State] = {
    "login": State("login", on_phone=True),
    "login-invalid": State("login", wrong_password),
    "home": State("", whole_page=True, on_phone=True),
    "home-menu": State("", language_menu),
    "drawer": State("", drawer, on_desktop=False, on_phone=True),
    "list": State("book/list", on_phone=True),
    "list-links": State("tag/list"),
    "list-icons": State("author/list"),
    "list-samples": State("sample/list", click("tbody [data-bs-toggle=dropdown]")),
    "list-selection": State("book/list", click("#select-all-rows")),
    "list-filters": State("book/list", filters),
    "list-filtered": State("book/list", filtered),
    "list-columns": State("book/list", click("#column-visibility-dropdown > button")),
    "list-menu": State("book/list", row_menu),
    "list-modal": State("book/list", modal),
    "list-export": State("book/list", export_modal),
    "list-empty": State("book/list?q=nothing-like-this"),
    "list-inline-edit": State("book/list", inline_edit),
    "list-inline-edit-select2": State("book/list", inline_edit_relation),
    "create": State("book/create", whole_page=True),
    "create-invalid": State("book/create", invalid),
    "edit": State("book/edit?pk=1", whole_page=True, on_phone=True),
    "edit-select2": State("book/edit?pk=1", select2),
    "edit-calendar": State("book/edit?pk=1", calendar),
    "detail": State("book/detail?pk=1", whole_page=True, on_phone=True),
    "error": State("book/detail?pk=9999"),
    "import": State("book/list", import_dialog),
    "import-preview": State("book/list", import_preview, on_phone=True),
    "sample-create": State("sample/create", whole_page=True),
    "sample-errors": State("sample/create", server_errors, whole_page=True),
    "sample-edit": State("sample/edit?pk=1", whole_page=True, on_phone=True),
    "sample-help": State("sample/edit?pk=1", help_popover),
    "sample-text": State("sample/edit?pk=1", tab("Text and data"), whole_page=True),
    "sample-code": State("sample/edit?pk=1", code, whole_page=True),
    "sample-lists": State("sample/edit?pk=1", tab("Lists"), whole_page=True, on_phone=True),
    "sample-detail": State("sample/detail?pk=1", whole_page=True),
    "widgets": State("widgets", whole_page=True, on_phone=True),
    "import-result": State("tag/list", import_result, changes_data=True),
    "list-flash": State("book/list", inline_edit_saved, changes_data=True),
}


def log_in(page: Page, base: str) -> None:
    page.goto(f"{base}/admin/login")
    page.fill("#username", "admin")
    page.fill("#password", "admin")
    page.click("form [type=submit]")
    page.wait_for_url(f"{base}/admin/")
