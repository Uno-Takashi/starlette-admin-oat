import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from app import build_app
from starlette.testclient import TestClient

from starlette_admin_oat import OatTheme

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="session")
def sign_in() -> Callable[..., TestClient]:
    """`sign_in(OatTheme(...))` starts the example with this theme and returns a client for the user "admin"."""

    def sign_in(theme: OatTheme | None = None) -> TestClient:
        client = TestClient(build_app(theme))
        client.get("/admin/login")
        client.headers["X-CSRFToken"] = client.cookies["starlette_admin_csrftoken"]
        client.post("/admin/login", data={"username": "admin", "password": "admin"}).raise_for_status()
        return client

    return sign_in


@pytest.fixture(scope="module")
def client(sign_in) -> TestClient:
    return sign_in()


@pytest.fixture(scope="session")
def preview(tmp_path_factory) -> Path:
    """The example as static pages."""
    folder = tmp_path_factory.mktemp("preview")
    command = [sys.executable, ROOT / "scripts/build_preview.py", folder]
    subprocess.run([*command, "--objects", "1", "--languages", "en", "de", "zh_Hant"], check=True)
    return folder
