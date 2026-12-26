"""`scripts/release.py`, which the release workflow runs."""

import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

import starlette_admin_oat

ROOT = Path(__file__).parents[2]
CHANGELOG = """# Changelog

About the format.

## Unreleased

What is new in
two lines.

- A change
- Another one that is
  longer

## 1.2.3 (2026-01-31)

- An old one
"""
PACKAGE = '"""For 1.2.3."""\n\n__version__ = "1.2.3"\nOLDEST = "1.2.3"\n'


@pytest.fixture
def project(tmp_path):
    """A repository with nothing but the files that a release reads and changes."""
    (tmp_path / "scripts").mkdir()
    shutil.copy(ROOT / "scripts/release.py", tmp_path / "scripts")
    shutil.copy(ROOT / "pyproject.toml", tmp_path)
    module(tmp_path).parent.mkdir(parents=True)
    module(tmp_path).write_text(PACKAGE, encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    return tmp_path


def module(project: Path) -> Path:
    return project / "src/starlette_admin_oat/__init__.py"


def run(project, bump):
    command = [sys.executable, "scripts/release.py", bump, "notes.md"]
    return subprocess.run(command, cwd=project, capture_output=True, text=True, check=False)


def notes_of(project, entry: str) -> str:
    (project / "CHANGELOG.md").write_text(f"# Changelog\n\n## Unreleased\n\n{entry}\n", encoding="utf-8")
    assert run(project, "minor").returncode == 0
    return (project / "notes.md").read_text(encoding="utf-8").partition("\n\n```bash\npip install")[0]


@pytest.mark.parametrize(("bump", "version"), [("patch", "1.2.4"), ("minor", "1.3.0"), ("major", "2.0.0")])
def test_next_version(project, bump, version):
    days = [datetime.now(UTC).date()]
    result = run(project, bump)
    days.append(datetime.now(UTC).date())
    assert result.stdout == f"{version}\n"
    package = module(project).read_text(encoding="utf-8")
    assert package == PACKAGE.replace('__version__ = "1.2.3"', f'__version__ = "{version}"')
    changelog = (project / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog in [CHANGELOG.replace("Unreleased", f"{version} ({day})") for day in days]


def test_notes(project):
    run(project, "minor")
    assert (
        (project / "notes.md").read_text(encoding="utf-8")
        == """What is new in two lines.

- A change
- Another one that is longer

```bash
pip install starlette-admin-oat
```

[Preview](https://starlette-admin-oat.u-not.app/) · \
[Documentation](https://github.com/Uno-Takashi/starlette-admin-oat/tree/v1.3.0/docs)
"""
    )


def test_only_paragraphs_and_items_become_one_line(project):
    entry = """### Added

* One
  item
  - A part of
    it
1. First
2. Second

| A | B |
|---|---|
| 1 | 2 |

~~~python
size = 1
color = 2
~~~

> A note"""
    assert notes_of(project, entry) == entry.replace("One\n  item", "One item").replace("of\n    it", "of it")


def test_a_heading_in_a_block_of_code(project):
    entry = "```md\n## Own title\n```\n\n- After it"
    assert notes_of(project, entry) == entry


OLD = "## 1.2.3 (2026-01-31)\n\n- An old one\n"


@pytest.mark.parametrize(
    ("changelog", "message"),
    [
        (OLD, "no '## Unreleased'"),
        (f"{OLD}\n## Unreleased\n\n- A change\n", "no '## Unreleased' as its first"),
        ("## Unreleased\n\n- A change\n\n## Unreleased\n\n- Another one\n", "more than one"),
        (f"## Unreleased\n\n{OLD}", "no changes"),
        (f"## Unreleased\n\n### Added\n\n<!-- Nothing\nyet -->\n\n{OLD}", "no changes"),
        (f"## Unreleased\n\n- A change\n\n## 1.2.4 (2026-02-01)\n\n- Another one\n\n{OLD}", "1.2.4 already"),
    ],
)
def test_a_changelog_that_is_not_ready(project, changelog, message):
    (project / "CHANGELOG.md").write_text(changelog, encoding="utf-8")
    result = run(project, "patch")
    assert result.returncode == 1
    assert message in result.stderr
    assert module(project).read_text(encoding="utf-8") == PACKAGE
    assert (project / "CHANGELOG.md").read_text(encoding="utf-8") == changelog


def test_a_version_that_cannot_be_counted_on(project):
    module(project).write_text('__version__ = "1.2.3rc1"\n', encoding="utf-8")
    result = run(project, "patch")
    assert result.returncode == 1
    assert "no version such as 1.2.3" in result.stderr


def test_the_changelog_knows_the_version():
    entries = re.findall(r"^## (.+)$", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.MULTILINE)
    released = [entry for entry in entries if entry != "Unreleased"]
    assert entries[len(entries) - len(released) :] == released
    assert re.fullmatch(re.escape(starlette_admin_oat.__version__) + r" \(\d{4}-\d{2}-\d{2}\)", released[0])
