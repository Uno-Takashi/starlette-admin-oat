"""The texts that starlette-admin does not translate itself."""

import io
import re
from pathlib import Path

import pytest
from babel.messages.mofile import read_mo
from babel.messages.pofile import read_po
from starlette_admin.i18n import SUPPORTED_LOCALES, translations

import starlette_admin_oat

PACKAGE = Path(starlette_admin_oat.__file__).parent
LANGUAGES = [code for code in SUPPORTED_LOCALES if code != "en"]
TEXT = re.compile(r"""\b_\((["'])(.*?)\1\)""")


def texts() -> set[str]:
    return {text for file in (PACKAGE / "templates").rglob("*.html") for _, text in TEXT.findall(file.read_text())}


def folder(language: str) -> Path:
    return PACKAGE / "translations" / language / "LC_MESSAGES"


def messages(catalog) -> dict:
    return {message.id: message.string for message in catalog if message.id}


def written(language: str) -> dict:
    return messages(read_po(io.BytesIO((folder(language) / "admin.po").read_bytes())))


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_text_is_translated(client, language):
    # Those of core and of this theme, as the application has merged them.
    known = translations[language]
    assert {text for text in texts() if text not in known._catalog} == set()
    assert written(language).keys() - texts() == set(), "No template uses this text any more"


@pytest.mark.parametrize("language", LANGUAGES)
def test_compiled_files_are_up_to_date(language):
    """`uv run pybabel compile -d src/starlette_admin_oat/translations -D admin`"""
    compiled = messages(read_mo(io.BytesIO((folder(language) / "admin.mo").read_bytes())))
    assert compiled == written(language)


@pytest.mark.parametrize(("language", "text"), [("de", "Sprache ändern"), ("zh_Hant", "變更語言")])
def test_the_language_of_the_browser(client, language, text):
    page = client.get("/admin/book/list", headers={"accept-language": language})
    assert f'aria-label="{text}: ' in page.text
