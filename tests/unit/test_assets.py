"""What frontend/build.mjs puts into the package."""

import json
import re
from pathlib import Path

import starlette_admin_oat
from starlette_admin_oat.icons import LUCIDE

ROOT = Path(__file__).parents[2]
STATIC = Path(starlette_admin_oat.__file__).parent / "static/starlette_admin_oat"


def read(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


def test_the_stylesheet_of_oat_is_complete():
    css = read("css/vendor/oat.min.css")
    assert css.startswith("@layer theme,base,components,animations,utilities;")
    assert "ot-dropdown" in css
    assert not re.findall(r"url\((?!.?data:)", css), "It refers to a file that is not in the package"


def test_every_icon_is_in_the_stylesheet():
    extra = re.sub(r"^#.*$", "", (ROOT / "frontend/icons.txt").read_text(encoding="utf-8"), flags=re.M).split()
    icons = dict(re.findall(r'^\.lu-([\w-]+)\{--lu:url\("data:image/svg\+xml,(.+)"\)\}$', read("css/lucide.css"), re.M))
    assert icons.keys() == {*LUCIDE.values(), *extra}
    assert not [name for name, picture in icons.items() if re.search(r"[<>\"#]", picture)]


def test_the_notices_name_the_versions():
    packages = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))["devDependencies"]
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    headings = set(re.findall(r"^## (.+)$", notices, re.M))
    names = {"@knadh/oat": "Oat", "tailwindcss": "Tailwind CSS", "lucide-static": "Lucide"}
    assert headings == {f"{names[package]} {version}" for package, version in packages.items()}
