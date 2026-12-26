"""Screenshots of the example in light and dark mode, and an accessibility check of the same states with axe.

    uv run python scripts/screenshot.py OUT [--only list,edit] [--axe] [--theme core] [--browser webkit]

The browser tests go through the same states.
"""

import argparse
import json
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import uvicorn
from playwright.sync_api import Page, sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "example"))

PARTS = 3  # processes per variant


def row_menu(page: Page) -> None:
    page.click("tbody tr:nth-child(3) [data-bs-toggle=dropdown]")


def modal(page: Page) -> None:
    row_menu(page)
    page.click(".dropdown-menu.show [data-sa-name=publish]")
    page.wait_for_selector("#modal-action.show")


def inline_edit(page: Page, field: str = "title") -> None:
    page.click(f"tbody tr:nth-child(2) td[data-sa-field={field}] .inline-edit-value")
    page.wait_for_selector(".inline-edit-popover :is(input, select)", state="attached")


def inline_edit_relation(page: Page) -> None:
    # Not on the link in the cell: that one opens the author.
    page.locator("tbody tr:nth-child(2) td[data-sa-field=author]").click(position={"x": 4, "y": 4})
    page.wait_for_selector(".inline-edit-popover .select2-container")
    page.click(".inline-edit-popover .select2-selection")
    page.wait_for_selector(".select2-results__option--selectable")


def select2(page: Page) -> None:
    page.click("#author + .select2-container .select2-selection")
    page.wait_for_selector(".select2-results__option--selectable")


def calendar(page: Page) -> None:
    page.locator("#published_on ~ input, input#published_on").last.click()


def invalid(page: Page) -> None:
    page.click(".card-footer button:not([name])")
    page.wait_for_load_state()


CSV = b"title,status,author,in_stock\nThe Waves,draft,1,true\nOrlando,published,2,false\nNo author,unknown,99,maybe\n"


def import_dialog(page: Page) -> None:
    page.click("[data-bs-target='#modal-import']")
    page.wait_for_selector("#modal-import.show")


def import_preview(page: Page) -> None:
    import_dialog(page)
    page.set_input_files("#import-file", {"name": "books.csv", "mimeType": "text/csv", "buffer": CSV})
    page.click("#import-submit")
    page.wait_for_selector("#import-preview-sample table")


def server_errors(page: Page) -> None:
    """What the server says, when the browser does not check the form first."""
    page.evaluate("document.querySelectorAll('form').forEach(form => form.noValidate = true)")
    page.click(".card-footer button:not([name])")
    page.wait_for_selector(".is-invalid, .invalid-feedback")


def tab(label: str) -> Callable[[Page], None]:
    def act(page: Page) -> None:
        page.click(f"[role=tab]:has-text('{label}')")
        page.wait_for_timeout(500)

    return act


def flash(page: Page) -> None:
    inline_edit(page)
    page.fill(".inline-edit-popover input", "Kokoro, again")
    page.click(".inline-edit-save")
    page.wait_for_selector("#alertContainer .alert")


def code(page: Page) -> None:
    tab("Text and data")(page)
    page.click(".jsoneditor-modes button")
    page.click(".jsoneditor-contextmenu button:has-text('Code')")
    page.wait_for_selector(".ace_editor .ace_string")


def tag_result(page: Page) -> None:
    import_dialog(page)
    page.set_input_files("#import-file", {"name": "tags.csv", "mimeType": "text/csv", "buffer": b"name\nnovel\npoem\n"})
    page.click("#import-submit")
    page.wait_for_selector("#import-preview-sample table")
    page.click("#import-submit")
    page.wait_for_selector("#import-result-summary > *")


def filters(page: Page) -> None:
    page.click("#filter-builder-dropdown > button")
    page.click("#add-filter-row")


def selection(page: Page) -> None:
    page.click("#select-all-rows")


def wrong_password(page: Page) -> None:
    page.fill("#username", "admin")
    page.fill("#password", "wrong")
    page.click("form [type=submit]")
    page.wait_for_selector(".alert, .invalid-feedback")


def click(selector: str) -> Callable[[Page], None]:
    return lambda page: page.click(selector)


# name -> (path, what to do there)
STATES: dict[str, tuple[str, Callable[[Page], None] | None]] = {
    "login": ("login", None),
    "login-invalid": ("login", wrong_password),
    "home": ("", None),
    "sidebar": ("", click("[data-sidebar-toggle]")),
    "list": ("book/list", None),
    "list-selection": ("book/list", selection),
    "list-filters": ("book/list", filters),
    "list-columns": ("book/list", click("#column-visibility-dropdown > button")),
    "list-dropdown": ("book/list", row_menu),
    "list-modal": ("book/list", modal),
    "list-inline-edit": ("book/list", inline_edit),
    "list-inline-edit-select2": ("book/list", inline_edit_relation),
    "create": ("book/create", None),
    "create-invalid": ("book/create", invalid),
    "edit": ("book/edit?pk=1", None),
    "edit-select2": ("book/edit?pk=1", select2),
    "edit-calendar": ("book/edit?pk=1", calendar),
    "detail": ("book/detail?pk=1", None),
    "error": ("book/detail?pk=9999", None),
    "import": ("book/list", import_dialog),
    "import-preview": ("book/list", import_preview),
    "sample-list": ("sample/list", None),
    "sample-create": ("sample/create", None),
    "sample-errors": ("sample/create", server_errors),
    "sample-edit": ("sample/edit?pk=1", None),
    "sample-text": ("sample/edit?pk=1", tab("Text and data")),
    "sample-code": ("sample/edit?pk=1", code),
    "sample-lists": ("sample/edit?pk=1", tab("Lists")),
    "sample-detail": ("sample/detail?pk=1", None),
    "widgets": ("widgets", None),
    # The last two change the data.
    "import-result": ("tag/list", tag_result),
    "list-flash": ("book/list", flash),
}
VARIANTS = ["light", "dark", "light-mobile", "dark-mobile"]
THEMES = ["oat", "core"]
# Processes at a time: many Firefoxes together get so slow that pages time out.
BROWSERS = {"chromium": 12, "firefox": 4, "webkit": 12}
ON_MOBILE = {"login", "home", "list", "edit", "detail", "sidebar", "import-preview", "sample-lists", "widgets"}
FULL = {"home", "create", "edit", "detail", "widgets"}


def log_in(page: Page, base: str) -> None:
    page.goto(f"{base}/admin/login")
    page.fill("#username", "admin")
    page.fill("#password", "admin")
    page.click("form [type=submit]")
    page.wait_for_url(f"{base}/admin/")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--only", default="", help="names of states, with commas")
    parser.add_argument("--axe", action="store_true")
    parser.add_argument("--variant", choices=VARIANTS, help="one part of one variant in this process")
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--theme", choices=THEMES, default="oat", help="`core`: Tabler, to compare")
    parser.add_argument("--browser", choices=BROWSERS, default="chromium")
    options = parser.parse_args()
    options.out.mkdir(parents=True, exist_ok=True)
    if options.variant:
        only = set(filter(None, options.only.split(",")))
        run_part(options.variant, options.part, options.out, only, options.axe, options.theme, options.browser)
        return
    for old in options.out.glob("axe-*.json"):
        old.unlink()
    # Several processes per variant, each with an example of its own.
    command = [sys.executable, __file__, str(options.out), "--only", options.only, "--theme", options.theme]
    command += ["--browser", options.browser]
    command += ["--axe"] * options.axe
    parts = [["--variant", variant, "--part", str(part)] for variant in VARIANTS for part in range(PARTS)]
    with ThreadPoolExecutor(BROWSERS[options.browser]) as pool:
        failed = list(pool.map(lambda part: subprocess.run([*command, *part]).returncode, parts))
    if options.axe and not any(failed):
        summarise(options.out)
    sys.exit(max(failed))


def run_part(variant: str, part: int, out: Path, only: set[str], axe: bool, theme: str, engine: str) -> None:
    from app import build_app
    from starlette_admin.theme import DefaultTheme, TablerSettings

    scheme, _, device = variant.partition("-")
    app = build_app(None if theme == "oat" else DefaultTheme(settings=TablerSettings(mode=scheme)))
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.02)
    base = f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    problems: list[str] = []
    violations: dict[str, list[dict]] = {}
    logged_in = False

    with sync_playwright() as playwright:
        browser = playwright[engine].launch()
        page = browser.new_page(
            color_scheme=scheme,
            viewport={"width": 390 if device else 1280, "height": 800},
            device_scale_factor=2 if device else 1,
            reduced_motion="reduce",
            timezone_id="Europe/Berlin",
        )
        page.set_default_timeout(20000 if engine == "firefox" else 5000)
        page.on("console", lambda message: message.type == "error" and problems.append(f"{page.url}: {message.text}"))
        page.on("pageerror", lambda error: problems.append(f"{page.url}: {error}"))

        names = [name for name in STATES if name in ON_MOBILE or not device]
        names = [name for name in names if (not only or name in only) and (device or name != "sidebar")]
        for name in names[part::PARTS]:
            path, act = STATES[name]
            if not name.startswith("login") and not logged_in:
                log_in(page, base)
                logged_in = True
            try:
                page.goto(f"{base}/admin/{path}")
                if act:
                    act(page)
            except Exception as error:
                problems.append(f"{name}: {str(error).splitlines()[0]}")
            page.wait_for_timeout(300)
            page.screenshot(path=out / f"{name}-{variant}.png", full_page=name in FULL or name.startswith("sample-"))
            if axe:
                violations[f"{name}-{variant}"] = check(page)
        browser.close()
    for problem in dict.fromkeys(problems):
        print(f"PROBLEM {variant}: {problem}")
    if axe:
        (out / f"axe-{variant}-{part}.json").write_text(json.dumps(violations, indent=2))


def check(page: Page) -> list[dict]:
    from axe_playwright_python.sync_playwright import Axe

    return Axe().run(page).response["violations"]


def summarise(out: Path) -> None:
    violations = {}
    for file in sorted(out.glob("axe-*.json")):
        violations |= json.loads(file.read_text())
    rules: dict[str, dict] = {}
    for state, found in violations.items():
        for violation in found:
            rule = rules.setdefault(violation["id"], {"impact": violation["impact"], "states": [], "nodes": {}})
            rule["states"].append(state)
            for node in violation["nodes"]:
                rule["nodes"][node["html"][:160]] = node.get("failureSummary", "").split("\n")[-1].strip()[:200]
    print(f"axe: {len(violations)} states, {len(rules)} rules broken")
    for name, rule in rules.items():
        print(f"- {name} ({rule['impact']}), {len(rule['states'])} states: {', '.join(rule['states'][:4])}")
        for html, reason in list(rule["nodes"].items())[:6]:
            print(f"    {html}\n      {reason}")


if __name__ == "__main__":
    main()
