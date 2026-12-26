"""The static pages of `scripts/build_preview.py`. The browser tests open them."""

import re
import subprocess
import sys
from html import unescape
from pathlib import Path

ADDRESS = re.compile(r'\s(?:href|src|action|value|data-url|data-sa-href)="([^"]*)"')


def test_pages(preview):
    for language, title in [("en", "Save"), ("de", "Speichern"), ("zh_Hant", "儲存")]:
        html = (preview / language / "admin/book/create/index.html").read_text(encoding="utf-8")
        assert f'<html lang="{language}"' in html
        assert title in html
    assert "url=en/admin/index.html" in (preview / "index.html").read_text(encoding="utf-8")

    pages = list(preview.rglob("*.html"))
    assert {file.parent.name for file in pages} >= {"admin", "list", "create", "edit", "detail", "login", "widgets"}
    broken = set()
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert "testserver" not in html
        assert not re.search(r'name="csrftoken"\s+value="[^"]', html)
        for address in map(unescape, ADDRESS.findall(html)):
            # Scripts of the preview answer for `_api`.
            if address.startswith("../") and "/_api/" not in address:
                file = page.parent / re.split(r"[?#]", address)[0]
                if not file.is_file():
                    broken.add(address.rpartition("../")[2])
    # Every address leads to a file. This one does not exist in starlette-admin either.
    assert broken <= {"static/i18n/flatpickr/zh_Hant.js"}


def test_the_preview_does_not_replace_other_files(tmp_path):
    (tmp_path / "work.txt").write_text("mine", encoding="utf-8")
    script = Path(__file__).parents[2] / "scripts/build_preview.py"
    result = subprocess.run([sys.executable, script, tmp_path], capture_output=True, text=True, check=False)
    assert result.returncode == 2
    assert "is not empty" in result.stderr
    assert (tmp_path / "work.txt").read_text(encoding="utf-8") == "mine"
