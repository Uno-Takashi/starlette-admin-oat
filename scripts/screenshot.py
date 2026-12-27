"""Pictures of the example in light and dark mode, on a wide window and on a phone.

    uv run python scripts/screenshot.py OUT [--only list,edit] [--browser webkit] [--theme core]

It fails when a script fails, a state cannot be reached or a page is wider than its window. `--theme core` takes
pictures of starlette-admin's own theme. ACCENT, BASE and RADIUS in the environment set the options of this one.
"""

import argparse
import sys
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import uvicorn
from playwright.sync_api import Browser, ConsoleMessage, Page, sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "example"))
from states import STATES, log_in

VARIANTS = ["light", "dark", "light-phone", "dark-phone"]
THEMES = ["oat", "core"]
BROWSERS = ["chromium", "firefox", "webkit"]
# Browsers at a time. More of them get so slow that pages time out.
WORKERS = 4

Job = tuple[str, str]  # state, variant


@contextmanager
def running_example(theme: str) -> Iterator[str]:
    """A server with data of its own. Gives its address."""
    from app import build_app
    from starlette_admin.theme import DefaultTheme

    app = build_app(DefaultTheme() if theme == "core" else None)
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.02)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    thread.join()


def new_page(browser: Browser, variant: str, theme: str) -> Page:
    scheme, _, device = variant.partition("-")
    page = browser.new_context(
        color_scheme=scheme,
        viewport={"width": 390 if device else 1280, "height": 800},
        device_scale_factor=2 if device else 1,
        reduced_motion="reduce",
    ).new_page()
    page.set_default_timeout(20_000)
    if theme == "core":
        # It does not follow the system.
        page.add_init_script(
            "document.addEventListener('readystatechange', () => "
            f"document.documentElement.setAttribute('data-bs-theme', '{scheme}'))"
        )
    return page


def watch(page: Page, problems: list[str]) -> None:
    def on_console(message: ConsoleMessage) -> None:
        # Some states are pages that answer with an error.
        if message.type == "error" and "responded with a status of 4" not in message.text:
            problems.append(f"{page.url}: {message.text}")

    page.on("console", on_console)
    page.on("pageerror", lambda error: problems.append(f"{page.url}: {error}"))


def take(browser: Browser, base: str, variant: str, names: list[str], options: argparse.Namespace) -> list[str]:
    """The pictures of one variant. Gives the problems."""
    problems: list[str] = []
    page = new_page(browser, variant, options.theme)
    watch(page, problems)
    logged_in = False
    # The states of the login page come before the login.
    for name in sorted(names, key=lambda name: STATES[name].path != "login"):
        state = STATES[name]
        if not logged_in and state.path != "login":
            log_in(page, base)
            logged_in = True
        try:
            page.goto(f"{base}/admin/{state.path}")
            if state.act:
                state.act(page)
            page.wait_for_load_state()
            page.wait_for_timeout(300)
        except Exception as error:
            problems.append(f"{name}-{variant}: {str(error).splitlines()[0]}")
        if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
            problems.append(f"{name}-{variant}: wider than the window")
        page.screenshot(path=options.out / f"{name}-{variant}.png", full_page=state.whole_page)
    page.context.close()
    return problems


def run_jobs(jobs: list[Job], options: argparse.Namespace) -> list[str]:
    problems: list[str] = []
    with running_example(options.theme) as base, sync_playwright() as playwright:
        browser = playwright[options.browser].launch()
        for variant in dict.fromkeys(variant for _, variant in jobs):
            problems += take(browser, base, variant, [name for name, other in jobs if other == variant], options)
        browser.close()
    return problems


def choose_jobs(only: list[str]) -> list[Job]:
    """What changes the data comes last."""
    return sorted(
        (
            (name, variant)
            for name, state in STATES.items()
            for variant in VARIANTS
            if (not only or name in only) and (state.on_phone if "phone" in variant else state.on_desktop)
        ),
        key=lambda job: STATES[job[0]].changes_data,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--only", type=lambda text: text.split(","), default=[], help="names of states")
    parser.add_argument("--browser", choices=BROWSERS, default=BROWSERS[0])
    parser.add_argument("--theme", choices=THEMES, default=THEMES[0])
    options = parser.parse_args()
    if unknown := set(options.only) - set(STATES):
        parser.error(f"unknown states: {', '.join(sorted(unknown))}")
    options.out.mkdir(parents=True, exist_ok=True)
    jobs = choose_jobs(options.only)
    parts = [part for part in (jobs[number::WORKERS] for number in range(WORKERS)) if part]
    with ProcessPoolExecutor(WORKERS) as pool:
        running = [pool.submit(run_jobs, part, options) for part in parts]
        problems = [problem for part in running for problem in part.result()]
    for problem in dict.fromkeys(problems):
        print(f"PROBLEM {problem}")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
