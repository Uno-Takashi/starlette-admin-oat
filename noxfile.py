"""The version matrix. `uv run nox` runs everything but the browsers; `uv run nox -s tests-3.14` runs one Python."""

import json
import os
import shutil
from pathlib import Path

import nox

nox.options.default_venv_backend = "uv"
nox.options.sessions = ["lint", "tests", "lowest", "package", "sdist"]

PYTHON = ["3.11", "3.12", "3.13", "3.14", "3.15"]
NEWEST = "3.14"
WITHOUT_BROWSER = ["tests/unit", "tests/integration"]
OPTIONS = {"ACCENT": "rose", "BASE": "stone"}


def install(session: nox.Session, *groups: str, options: tuple[str, ...] = ()) -> None:
    """The built package with these dependency groups."""
    project = nox.project.load_toml("pyproject.toml")
    # Always build it again: uv does not notice changes in the sources.
    session.install(
        *options,
        *("--reinstall-package", project["project"]["name"], "."),
        *nox.project.dependency_groups(project, *groups),
    )


@nox.session(python=PYTHON)
def tests(session: nox.Session) -> None:
    """Unit and integration tests, in parallel, against the built package."""
    install(session, "test")
    session.run(
        *("pytest", *WITHOUT_BROWSER, "--cov", "--cov-report=", *session.posargs),
        env={"COVERAGE_FILE": f".coverage.{session.python}"},
    )


@nox.session(python=PYTHON[0])
def lowest(session: nox.Session) -> None:
    """The oldest versions that `pyproject.toml` allows."""
    install(session, "test", options=("--resolution=lowest-direct",))
    session.run("pytest", *WITHOUT_BROWSER, *session.posargs)


def run_browser(session: nox.Session, browser: str, *tests: str, **options: str) -> None:
    install(session, "test", "e2e")
    session.run("playwright", "install", *(["--with-deps"] if "CI" in os.environ else []), "--only-shell", browser)
    # More than four Firefoxes at once time out.
    arguments = ("-n", "4", "--dist", "load", *session.posargs)
    session.run("pytest", *tests, *arguments, env={"E2E_BROWSER": browser, **options})


@nox.session(python=NEWEST)
@nox.parametrize("browser", ["chromium", "firefox", "webkit"])
def e2e(session: nox.Session, browser: str) -> None:
    """The scripts of core and of the theme in the engines of Chrome, Firefox and Safari."""
    run_browser(session, browser, "tests/e2e")


@nox.session(python=NEWEST)
def options(session: nox.Session) -> None:
    """Every state of the pages with other colours than the default ones."""
    run_browser(session, "chromium", "tests/e2e/test_states.py", **OPTIONS)


@nox.session(python=NEWEST)
def package(session: nox.Session) -> None:
    """The wheel with nothing but starlette-admin, in an application that follows the README.

    Argument: a wheel that is already built.
    """
    folder = Path(session.create_tmp())
    shutil.rmtree(folder / "dist", ignore_errors=True)
    if session.posargs:
        [wheel] = session.posargs
    else:
        session.run("uv", "build", "--quiet", "--out-dir", str(folder / "dist"), external=True)
        [wheel] = map(str, (folder / "dist").glob("*.whl"))
    session.install(wheel)
    session.run("python", "scripts/check_package.py")


@nox.session(python=NEWEST)
def sdist(session: nox.Session) -> None:
    """The tests in the unpacked source archive, which has only a part of the repository."""
    folder = Path(session.create_tmp()) / "dist"
    shutil.rmtree(folder, ignore_errors=True)
    session.run("uv", "build", "--quiet", "--sdist", "--out-dir", str(folder), external=True)
    [archive] = folder.glob("*.tar.gz")
    shutil.unpack_archive(archive, folder, filter="data")
    session.chdir(folder / archive.name.removesuffix(".tar.gz"))
    install(session, "test")
    session.run("pytest", *WITHOUT_BROWSER, *session.posargs)


@nox.session(python=NEWEST)
def coverage(session: nox.Session) -> None:
    """One report from all the versions that `tests` has run on. Arguments: the folder for the pages."""
    folder = Path(*(session.posargs or ["build/coverage"]))
    session.install("coverage>=7.10")
    session.run("coverage", "combine", "--keep")
    session.run("coverage", "html", "--quiet", "--directory", str(folder))
    total = session.run("coverage", "report", "--format=total", silent=True).strip()
    badge = {"schemaVersion": 1, "label": "coverage", "message": f"{total}%", "color": "brightgreen"}
    (folder / "badge.json").write_text(json.dumps(badge), encoding="utf-8")
    session.run("coverage", "report", "--fail-under=95")


@nox.session(venv_backend="none")
def lint(session: nox.Session) -> None:
    """With the version of ruff in `uv.lock`, as in CI."""
    session.run("ruff", "check", ".")
    session.run("ruff", "format", "--check", ".")
