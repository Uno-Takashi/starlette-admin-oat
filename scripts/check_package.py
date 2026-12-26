"""Checks the installed package in an application with nothing but starlette-admin.

`uv run nox -s package` builds the wheel, installs it in an empty environment and runs this.
"""

import asyncio
import re
from importlib.metadata import entry_points, metadata

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from starlette_admin import BaseAdmin, CustomView
from starlette_admin.auth import AdminUser, AuthProvider

import starlette_admin_oat

NAME = "starlette-admin-oat"
FILES = ["css/vendor/oat.min.css", "css/tokens.css", "css/tabler-compat.css", "css/theme.css", "css/lucide.css"]
FILES += ["css/widgets-compat.css", "js/theme-init.js", "js/shell.js"]


class Visitors(AuthProvider):
    """The page of the login for everybody but `?user`."""

    async def authenticate(self, request):
        return AdminUser(username="Ada") if "user" in request.query_params else None


async def get(app: Starlette, address: str) -> tuple[int, bytes]:
    """One request, without a client that would have to be installed."""
    path, _, query = address.partition("?")
    scope = {
        **{"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET", "scheme": "http"},
        **{"path": path, "raw_path": path.encode(), "root_path": "", "query_string": query.encode()},
        **{"headers": [(b"host", b"shop")], "server": ("shop", 80), "client": ("client", 1), "state": {}},
    }
    received = iter([{"type": "http.request", "body": b"", "more_body": False}])
    answered = asyncio.Event()
    sent = []

    async def receive() -> dict:
        for message in received:
            return message
        await answered.wait()
        return {"type": "http.disconnect"}

    async def send(message: dict) -> None:
        sent.append(message)
        if message["type"] == "http.response.body" and not message.get("more_body"):
            answered.set()

    await app(scope, receive, send)
    return sent[0]["status"], b"".join(message.get("body", b"") for message in sent[1:])


def check_installation() -> None:
    assert "site-packages" in starlette_admin_oat.__file__, f"Not the installed package: {starlette_admin_oat.__file__}"
    [theme] = entry_points(group="starlette_admin.themes", name="oat")
    assert theme.load() is starlette_admin_oat.OatTheme
    description = metadata(NAME).get_payload()
    assert "](https://" in description
    assert not re.search(r"\]\((?!http)", description), "The page on PyPI has a link into the repository"


async def check_pages() -> int:
    """The pages answer, look like the theme, and all their files exist."""
    app = Starlette()
    admin = BaseAdmin(
        title="Bookshop",
        secret_key="only-for-this-check",
        theme=starlette_admin_oat.OatTheme(accent="indigo"),
        auth_provider=Visitors(),
        middlewares=[Middleware(SessionMiddleware, secret_key="only-for-this-check")],
    )
    admin.add_view(CustomView(menu_label="Reports", icon="lu lu-book", path="/reports"))
    admin.mount_to(app)
    files = set()
    for address in ["/admin/login", "/admin/?user", "/admin/reports?user"]:
        status, body = await get(app, address)
        html = body.decode()
        assert status == 200, f"{address}: {status}"
        assert "Bookshop" in html
        assert "--primary:" in html
        files |= set(re.findall(r'(?:href|src)="http://shop(/admin/static/[^"]+)"', html))
    for file in files:
        assert (await get(app, file))[0] == 200, f"{file} does not exist"
    for name in FILES:
        assert any(f"/static/starlette_admin_oat/{name}?" in file for file in files), f"No page uses {name}"
    return len(files)


def main() -> None:
    check_installation()
    files = asyncio.run(check_pages())
    core = metadata("starlette-admin")["Version"]
    print(f"{NAME} {starlette_admin_oat.__version__} on starlette-admin {core}: 3 pages, {files} files.")


if __name__ == "__main__":
    main()
