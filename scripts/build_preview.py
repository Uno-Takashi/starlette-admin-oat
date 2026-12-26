"""The example as static pages, to look at the theme without a server.

    uv run python scripts/build_preview.py build/preview [--languages en de] [--objects 3]

Open `index.html` of the folder in a browser. It leads to the pages in your language. The pages are real answers of the
admin. What needs a server, such as saving or running an action, says so. `preview/preview.js` answers the menus of
relations and the editors in the cells of a list from what was stored here.
"""

import argparse
import hashlib
import json
import multiprocessing
import os
import posixpath
import re
import shutil
import sys
from collections import Counter, deque
from html import escape, unescape
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

HERE = Path(__file__).resolve().parent
SERVER = "http://testserver"
START = "/admin/"
LOGIN = "/admin/login"
MISSING = "#static-preview"
ADDRESS = re.compile(rf"{SERVER}(?:&amp;|[^\"'\s<>&\\])*")
LINK = re.compile(rf'<a\s[^>]*?href="({SERVER}[^"#]*)"')
LOOKUP = re.compile(rf'data-url="({SERVER}[^"]*/relation-lookup)"')
ROW = re.compile(r'<tr[^>]*\sdata-sa-pk="([^"]*)".*?</tr>', re.DOTALL)
CELL = re.compile(r"<td[^>]*\sdata-sa-inline-editable[^>]*>")
INDEX = """<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<title>Preview</title>
<script>
  const languages = LANGUAGES;
  const chinese = (tag) => (/hant|tw|hk|mo/.test(tag) ? 'zh_Hant' : 'zh');
  const known = (tag) => {
    const wanted = tag.startsWith('zh') ? chinese(tag) : tag.split('-')[0];
    return languages.find((code) => code === wanted);
  };
  const found = navigator.languages.map((tag) => known(tag.toLowerCase())).find(Boolean) ?? languages[0];
  location.replace(`${found}/START`);
</script>
<noscript><meta http-equiv="refresh" content="0; url=FIRST/START"></noscript>
<a href="FIRST/START">Preview</a>
"""


def page_of(address: str) -> str:
    """Path and query of a page. `_origin` only says where the user came from."""
    parts = urlsplit(address)
    query = urlencode([(name, value) for name, value in parse_qsl(parts.query) if name != "_origin"])
    return f"{parts.path}?{query}" if query else parts.path


def file_of(page: str) -> str:
    """`/admin/book/list?page=2` is `admin/book/list/index-3f2a81c0.html`."""
    path, _, query = page.partition("?")
    name = unquote(path).strip("/")
    if Path(name).suffix:
        return name
    suffix = f"-{hashlib.sha256(query.encode()).hexdigest()[:8]}" if query else ""
    return posixpath.join(name, f"index{suffix}.html")


class Builder:
    def __init__(self, out: Path, languages: list[str], objects: int) -> None:
        self.out = out
        self.languages = languages
        self.objects = objects

    def build(self) -> int:
        import starlette_admin

        import starlette_admin_oat

        for package in (starlette_admin, starlette_admin_oat):
            shutil.copytree(Path(package.__file__).parent / "static", self.out / "static", dirs_exist_ok=True)
        shutil.copytree(HERE / "preview", self.out / "static/preview")
        self.write_index()
        with multiprocessing.get_context("fork").Pool(min(len(self.languages), os.cpu_count() or 1)) as pool:
            return sum(pool.map(self.build_language, self.languages, chunksize=1))

    def write_index(self) -> None:
        index = INDEX.replace("LANGUAGES", json.dumps(self.languages))
        index = index.replace("FIRST", self.languages[0]).replace("START", file_of(START))
        (self.out / "index.html").write_text(index, encoding="utf-8")

    def build_language(self, language: str) -> int:
        from app import build_app
        from starlette.testclient import TestClient

        self.language = language
        self.pages: dict[str, str] = {}
        self.answers: dict[str, object] = {}
        self.client = TestClient(build_app(), base_url=SERVER, headers={"accept-language": language})
        # The form leads on without a password.
        self.pages[LOGIN] = re.sub(r"\srequired\b", "", self.client.get(LOGIN).text)
        token = self.client.cookies["starlette_admin_csrftoken"]
        self.client.post(LOGIN, data={"username": "admin", "password": "admin"}, headers={"X-CSRFToken": token})
        self.crawl()
        for page, html in self.pages.items():
            self.write(file_of(page), self.rewrite(page, html))
        preview = {"answers": self.answers, "languages": self.languages}
        self.write("answers.js", f"window.PREVIEW = {json.dumps(preview, ensure_ascii=False)};\n")
        return len(self.pages)

    # Collecting

    def crawl(self) -> None:
        """Every page that can be reached, but only the first objects of each list."""
        seen: Counter[tuple[str, str]] = Counter()
        waiting = deque([START])
        known = {START}
        while waiting:
            page = waiting.popleft()
            response = self.client.get(page)
            if response.status_code != 200 or not response.headers["content-type"].startswith("text/html"):
                continue
            html = self.pages[page] = response.text
            for target in [page_of(unescape(link)) for link in LINK.findall(html)]:
                if target not in known and self.is_wanted(target, page, seen):
                    known.add(target)
                    waiting.append(target)
            if "?" not in page or "pk=" in page:
                self.store_answers(page, html)

    def is_wanted(self, page: str, source: str, seen: Counter[tuple[str, str]]) -> bool:
        path, _, query = page.partition("?")
        if not path.startswith(START) or path.startswith((f"{START}_", f"{START}log")):
            return False
        if "pk=" in query:
            if "?" in source:
                return False
            seen[source, path] += 1
            return seen[source, path] <= self.objects
        # A list that is sorted or on its second page, but no combinations
        return not query or source == path

    def store_answers(self, page: str, html: str) -> None:
        for address in LOOKUP.findall(html):
            path = page_of(address)
            if path not in self.answers:
                items = self.client.get(path, params={"skip": 0, "limit": 1000}).json()["items"]
                self.answers[path] = json.loads(ADDRESS.sub(MISSING, json.dumps(items)))
        if not page.endswith("/list"):
            return
        editor = f"{START}_api/{page.split('/')[-2]}/inline-edit"
        for row in ROW.finditer(html):
            for cell in CELL.findall(row[0]):
                field = re.search(r'data-sa-field="([^"]*)"', cell)[1]
                address = f"{editor}?{urlencode({'pk': row[1], 'field': field})}"
                self.answers[address] = self.rewrite(page, self.client.get(address).text)
                self.store_answers(address, self.answers[address])

    # Writing

    def rewrite(self, page: str, html: str) -> str:
        """Relative addresses of files."""
        html = ADDRESS.sub(lambda match: escape(self.target(page, unescape(match[0]))), html)
        html = re.sub(r'(name="csrftoken"\s+value=")[^"]*', r"\1", html)
        return html.replace("</head>", f"{self.scripts(page)}\n</head>", 1)

    def target(self, source: str, address: str) -> str:
        page = page_of(address)
        path = page.partition("?")[0]
        if path.startswith("/admin/static/"):
            return self.relative(source, f"../{path.removeprefix('/admin/')}")
        if path.startswith("/admin/_files/"):
            file = self.out / self.language / path.strip("/")
            if not file.exists():
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(self.client.get(address).content)
            return self.relative(source, path.strip("/"))
        if path.startswith("/admin/_api/"):
            return self.relative(source, page.strip("/"))
        # Signing in and out are links between pages. The script stops every other form.
        page = {"/admin/logout": LOGIN, LOGIN: START}.get(path, page)
        return self.relative(source, file_of(page)) if page in self.pages else MISSING

    def scripts(self, source: str) -> str:
        folder = self.relative(source, "../static/preview")
        return (
            f'<link rel="stylesheet" href="{folder}/preview.css">\n'
            f'<script src="{self.relative(source, "answers.js")}"></script>\n'
            f'<script src="{folder}/preview.js"></script>'
        )

    @staticmethod
    def relative(source: str, target: str) -> str:
        return posixpath.relpath(target, posixpath.dirname(file_of(source)))

    def write(self, name: str, text: str) -> None:
        file = self.out / self.language / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--languages", nargs="+", help="otherwise all of the example")
    parser.add_argument("--objects", type=int, default=3, help="how many objects of each list get their pages")
    options = parser.parse_args()
    out = options.out.resolve()
    if out.exists() and any(out.iterdir()) and not (out / "static/preview").is_dir():
        parser.error(f"{out} is not empty, and not an earlier preview.")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)

    sys.path.insert(0, str(HERE.parent / "example"))
    import app

    count = Builder(out, options.languages or app.LANGUAGES, options.objects).build()
    print(f"{count} pages in {out}")


if __name__ == "__main__":
    main()
