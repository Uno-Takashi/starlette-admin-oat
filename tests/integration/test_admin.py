"""What an application sets on the admin, in the templates of this theme."""

import re

import pytest
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import PlainTextResponse
from starlette.testclient import TestClient
from starlette_admin import BaseAdmin, CustomView, DropDown
from starlette_admin.auth import AdminUser, AuthProvider
from starlette_admin.exceptions import FormValidationError
from starlette_admin.flash import flash
from starlette_admin.i18n import I18nConfig, TimezoneConfig
from starlette_admin.views import Link

from starlette_admin_oat import OatClasses, OatIcons, OatTheme


class Private(CustomView):
    def is_accessible(self, request: Request) -> bool:
        return False


class Messages(CustomView):
    async def _resolve_widget(self, request: Request) -> None:
        for category in ("success", "warning", "error", "info"):
            flash(request, f"A message: {category}", category)


class Keeper(AuthProvider):
    """Whoever sends a name is that user. The answer to a login is the choice of "Remember me"."""

    async def login(self, username, password, remember_me, request):
        if not username:
            raise FormValidationError({"username": "Please enter a name."})
        return PlainTextResponse(f"{remember_me=}")

    async def authenticate(self, request):
        name = request.headers.get("user")
        return AdminUser(name, photo_url=request.headers.get("photo")) if name else None

    async def logout(self, request):
        return None


@pytest.fixture
def open_admin():
    """`open_admin([view], title="Shop")` gives a client for an admin with these views and options."""

    def open_admin(views=(), **options) -> TestClient:
        admin = BaseAdmin(**{"theme": OatTheme(), "secret_key": "secret", **options})
        for view in views:
            admin.add_view(view)
        app = Starlette()
        admin.mount_to(app)
        return TestClient(app, base_url="http://testserver/admin/")

    return open_admin


def sidebar(html: str) -> str:
    return html[html.index('id="sidebar"') : html.index("</aside>")]


def tag(html: str, pattern: str) -> str:
    [found] = [tag for tag in re.findall(r"<\w[^>]*>", html) if re.search(pattern, tag)]
    return found


def test_only_views_for_this_user_are_in_the_menu(open_admin):
    views = [
        CustomView("Public", path="/public"),
        CustomView("Unlisted", path="/unlisted", add_to_menu=False),
        Private("Private", path="/private"),
        DropDown("Group", [CustomView("Member", path="/member"), Private("Secret", path="/secret")]),
        DropDown("Private group", [Private("Hidden", path="/hidden")]),
    ]
    html = open_admin(views).get("").text
    assert re.findall(r"<span>(.*?)</span>", sidebar(html)) == ["Public", "Group", "Member"]


def test_a_group_is_open_when_it_should_be(open_admin):
    views = [
        DropDown("Closed", [CustomView("One", path="/one")], always_open=False),
        DropDown("Open", [CustomView("Two", path="/two")], always_open=True),
    ]
    client = open_admin(views)

    def groups(path: str) -> list[bool]:
        return [" open" in tag for tag in re.findall(r"<details[^>]*>", sidebar(client.get(path).text))]

    assert groups("two") == [False, True]
    assert groups("one") == [True, True]


def test_a_link_opens_where_it_should(open_admin):
    html = open_admin([Link("Shop", url="https://shop.example", target="_blank")]).get("").text
    assert 'target="_blank"' in tag(html, r'href="https://shop\.example"')


def test_an_admin_without_a_login(open_admin):
    html = open_admin(timezone_config=None).get("").text
    assert 'id="sidebar"' in html
    assert "/admin/logout" not in html
    # Only the one for the colour scheme
    [menu] = re.findall(r'<button[^>]*data-bs-toggle="dropdown"[^>]*>', html)
    assert 'aria-label="Colour scheme"' in menu


def test_logos(open_admin):
    options = {"logo_url": "/logo.svg", "auth_provider": Keeper()}
    client = open_admin(login_logo_url="/large.svg", **options)
    assert 'src="/logo.svg"' in tag(client.get("", headers={"user": "Ada"}).text, "brand-logo")
    assert 'src="/large.svg"' in tag(client.get("login").text, "login-logo")
    assert 'src="/logo.svg"' in tag(open_admin(**options).get("login").text, "login-logo")


def test_the_user(open_admin):
    client = open_admin(auth_provider=Keeper())
    html = client.get("", headers={"user": "Ada"}).text
    assert '<div class="user-name">Ada</div>' in html
    assert re.search(r'class="avatar avatar-sm"\s*>\s*A\s*</span>', html)
    html = client.get("", headers={"user": "Ada", "photo": "/ada.png"}).text
    assert "url(/ada.png)" in tag(html, "avatar")
    assert not re.search(r">\s*A\s*</span>", html)


def test_the_login_form(open_admin):
    client = open_admin(auth_provider=Keeper())
    page = client.get("login").text
    assert "aria-invalid" not in page
    client.headers["X-CSRFToken"] = client.cookies["starlette_admin_csrftoken"]
    answer = client.post("login", data={"username": "", "password": ""})
    assert re.search(r'id="username-error">Please enter a name\.<', answer.text)
    field = tag(answer.text, 'id="username"')
    assert 'aria-invalid="true"' in field
    assert 'aria-describedby="username-error"' in field
    assert "aria-invalid" not in tag(answer.text, 'id="password"')
    form = {re.search(r'name="(.*?)"', field)[1]: "on" for field in re.findall(r"<input[^>]*>", page)}
    assert client.post("login", data=form).text == "remember_me=True"
    del form["remember_me"]
    assert client.post("login", data=form).text == "remember_me=False"


def test_languages_and_time_zones(open_admin):
    """The attributes that core's script reads."""
    client = open_admin(
        i18n_config=I18nConfig(language_cookie_name="tongue", language_switcher=["en", "de"]),
        timezone_config=TimezoneConfig(timezone_cookie_name="clock", timezone_switcher=["UTC", "Asia/Tokyo"]),
    )
    html = client.get("").text
    language, zone = tag(html, 'data-sa-lang="de"'), tag(html, 'data-sa-tz="Asia/Tokyo"')
    assert 'data-sa-hook="language-switcher-item"' in language
    assert 'data-sa-cookie-name="tongue"' in language
    assert 'data-sa-hook="timezone-switcher-item"' in zone
    assert 'data-sa-cookie-name="clock"' in zone


def test_messages_have_the_colour_and_the_icon_of_their_kind(open_admin):
    client = open_admin([Messages("Messages", path="/messages")])
    html = client.get("messages").text + client.get("").text
    alerts = re.findall(r'<div class="alert (.*?)" role="alert">.*?<i class="(.*?)".*?A message: (\w+)<', html, re.S)
    icons = OatIcons.icons
    assert {(kind, classes.split()[-1], icon) for classes, icon, kind in alerts} == {
        ("success", "alert-success", icons["flash.success"]),
        ("warning", "alert-warning", icons["flash.warning"]),
        ("error", "alert-danger", icons["flash.error"]),
        ("info", "alert-info", icons["flash.info"]),
    }


@pytest.mark.parametrize(
    ("name", "block"),
    [("layout.html", "sidebar_footer"), ("login.html", "login_card_footer"), ("base.html", "tail")],
)
def test_templates_of_the_application(open_admin, tmp_path, name, block):
    text = f'{{% extends "@theme/{name}" %}}{{% block {block} %}}{{{{ super() }}}}<p>Version 4.2</p>{{% endblock %}}'
    (tmp_path / name).write_text(text)
    client = open_admin(templates_dir=str(tmp_path), auth_provider=Keeper())
    page = client.get("login").text if name == "login.html" else client.get("", headers={"user": "Ada"}).text
    assert page.count("<p>Version 4.2</p>") == 1
    assert "starlette_admin_oat/css/theme.css" in page


def test_icons_and_class_names_of_a_subclass(open_admin):
    class ShopIcons(OatIcons):
        icons = {**OatIcons.icons, "nav.toggle": "shop-menu"}

    class ShopClasses(OatClasses):
        classes = {**OatClasses.classes, "alert.info": "shop-message"}

    class ShopTheme(OatTheme):
        def get_icon_set(self):
            return ShopIcons()

        def get_class_map(self):
            return ShopClasses()

    client = open_admin([Messages("Messages", path="/messages")], theme=ShopTheme())
    html = client.get("messages").text + client.get("").text
    assert '<i class="shop-menu"' in html
    assert html.count('class="alert alert-dismissible shop-message"') == 1
