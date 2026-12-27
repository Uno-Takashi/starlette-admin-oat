"""An application with every page of starlette-admin.

uv run python example/app.py    # http://localhost:8000/admin/, user "admin", password "admin"
ACCENT=teal BASE=slate RADIUS=0.25rem uv run python example/app.py
"""

from __future__ import annotations

import enum
import os
from collections.abc import Awaitable, Callable, Sequence
from datetime import date, datetime

import gallery
import uvicorn
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Select,
    String,
    Table,
    Text,
    create_engine,
    func,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from sqlalchemy.pool import StaticPool
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse
from starlette.routing import Route
from starlette_admin import CustomView, DropDown, Link, action, flash, row_action
from starlette_admin.actions import ActionSelection
from starlette_admin.auth import AdminUser, AuthProvider, FormValidationError, LoginFailed
from starlette_admin.contrib.sqla import Admin, InlineModelView, ModelView
from starlette_admin.i18n import I18nConfig, TimezoneConfig
from starlette_admin.theme import BaseTheme
from starlette_admin.types import RowActionsDisplayType
from starlette_admin.widgets import CardRowWidget, ColumnWidget, StatWidget, TableWidget

from starlette_admin_oat import OatTheme

# Every language of starlette-admin.
LANGUAGES = ["en", "de", "fr", "pt", "ru", "tr", "zh", "zh_Hant"]

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)


class Base(DeclarativeBase):
    pass


class Status(enum.StrEnum):
    draft = "draft"
    published = "published"
    archived = "archived"


book_tag = Table(
    "book_tag",
    Base.metadata,
    Column("book_id", ForeignKey("book.id"), primary_key=True),
    Column("tag_id", ForeignKey("tag.id"), primary_key=True),
)


class Author(Base):
    __tablename__ = "author"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(200))
    books: Mapped[list[Book]] = relationship(back_populates="author")

    async def __admin_repr__(self, request: Request) -> str:
        return self.name


class Tag(Base):
    __tablename__ = "tag"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))

    async def __admin_repr__(self, request: Request) -> str:
        return self.name


class Book(Base):
    __tablename__ = "book"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[Status] = mapped_column(Enum(Status), default=Status.draft)
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True)
    published_on: Mapped[date | None] = mapped_column(Date)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime)
    summary: Mapped[str | None] = mapped_column(Text)
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"))
    author: Mapped[Author] = relationship(back_populates="books")
    tags: Mapped[list[Tag]] = relationship(secondary=book_tag)
    reviews: Mapped[list[Review]] = relationship(back_populates="book", cascade="all, delete-orphan")

    async def __admin_repr__(self, request: Request) -> str:
        return self.title


class Review(Base):
    __tablename__ = "review"

    id: Mapped[int] = mapped_column(primary_key=True)
    reviewer: Mapped[str] = mapped_column(String(100))
    text: Mapped[str] = mapped_column(Text)
    book_id: Mapped[int] = mapped_column(ForeignKey("book.id"))
    book: Mapped[Book] = relationship(back_populates="reviews")


class ReviewInline(InlineModelView):
    model = Review
    fields = ["reviewer", "text"]
    extra = 0


class BookView(ModelView):
    fields = [
        "id", "title", "author", "status", "tags", "in_stock", "published_on", "updated_at", "summary",
    ]  # fmt: skip
    exclude_fields_from_list = ["updated_at", "summary"]
    searchable_fields = ["title", "summary"]
    sortable_fields = ["id", "title", "status", "published_on"]
    inline_editable_fields = ["title", "status", "in_stock", "author"]
    row_actions_display_type = RowActionsDisplayType.KEBAB
    inlines = [ReviewInline]
    page_size = 10
    page_size_options = [10, 25, 50, -1]
    column_visibility = True
    row_actions = ["view", "edit", "publish", "delete"]
    actions = ["publish_all", "count_books", "delete"]

    @action(
        name="publish_all",
        text="Mark as published",
        confirmation="Publish the selected books?",
        submit_btn_text="Yes, publish",
        icon_class="lu lu-book-open",
    )
    async def publish_all(self, request: Request, selection: ActionSelection) -> None:
        self._publish(request, await selection.rows())

    @action(name="count_books", text="Count the books", allow_empty_selection=True)
    async def count_books(self, request: Request, pks: list[int]) -> str:
        return f"{request.state.session.scalar(select(func.count()).select_from(Book))} books."

    @row_action(
        name="publish",
        text="Publish",
        confirmation="Publish this book?",
        submit_btn_text="Yes, publish",
        icon_class="lu lu-book-open",
    )
    async def publish(self, request: Request, pk: str) -> None:
        self._publish(request, [await self.find_by_pk(request, pk)])

    def _publish(self, request: Request, books: Sequence[Book]) -> None:
        for book in books:
            book.status = Status.published
        request.state.session.commit()
        flash(request, f"{len(books)} book(s) published.", "success")


class AuthorView(ModelView):
    fields = ["id", "name", "email", "books"]
    row_actions_display_type = RowActionsDisplayType.ICON_LIST


class TagView(ModelView):
    fields = ["id", "name"]
    row_actions_display_type = RowActionsDisplayType.INLINE_LINKS
    show_goto_page = True


class DemoAuth(AuthProvider):
    """One user with a fixed password. Only for this demo."""

    async def login(self, username: str, password: str, remember_me: bool, request: Request) -> None:
        if not username:
            raise FormValidationError({"username": "Please enter a name."})
        if (username, password) != ("admin", "admin"):
            raise LoginFailed("Invalid username or password")
        request.session["username"] = username

    async def authenticate(self, request: Request) -> AdminUser | None:
        username = request.session.get("username")
        return AdminUser(username=username) if username else None

    async def logout(self, request: Request) -> None:
        request.session.clear()


def add_demo_data() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    gallery.add_demo_data(engine)
    names = ["Ursula K. Le Guin", "Natsume Sōseki", "Italo Calvino", "Octavia E. Butler", "Jorge Luis Borges"]
    titles = [
        "The Dispossessed", "Kokoro", "Invisible Cities", "Kindred", "Ficciones", "The Left Hand of Darkness",
        "I Am a Cat", "If on a winter's night a traveler", "Parable of the Sower", "The Aleph",
        "A Wizard of Earthsea", "Botchan", "The Baron in the Trees", "Dawn", "Labyrinths",
    ]  # fmt: skip
    with Session(engine) as session:
        tags = [Tag(name=name) for name in ("classic", "fiction", "science fiction", "essay")]
        authors = [Author(name=name, email=f"author{number}@example.com") for number, name in enumerate(names, 1)]
        for number, title in enumerate(titles * 2):
            session.add(
                Book(
                    title=title if number < len(titles) else f"{title} (2nd edition)",
                    author=authors[number % len(authors)],
                    status=list(Status)[number % 3],
                    in_stock=number % 4 != 0,
                    published_on=date(1950 + number, number % 12 + 1, number % 28 + 1) if number % 5 else None,
                    updated_at=datetime(2026, 12, number % 26 + 1, 9, 30),
                    summary="A short text about the book.\nIt has a second line.",
                    tags=[tags[number % 4], tags[(number + 1) % 4]],
                    reviews=[Review(reviewer="Mika", text="Read it twice.")] if number % 2 == 0 else [],
                )
            )
        session.commit()


def count(statement: Select) -> Callable[[Request], Awaitable[int]]:
    async def value(request: Request) -> int:
        return request.state.session.scalar(statement)

    return value


async def first_books(request: Request) -> list[list[str]]:
    books = request.state.session.scalars(select(Book).order_by(Book.id).limit(5))
    return [[book.title, book.author.name, book.status.value] for book in books]


async def books_per_week(request: Request) -> list[dict]:
    return [{"name": "Books", "data": [3, 5, 4, 7, 6, 9, 4]}]


async def dashboard(request: Request) -> ColumnWidget:
    books = select(func.count()).select_from(Book)
    return ColumnWidget(
        children=[
            CardRowWidget(
                children=[
                    StatWidget(
                        "Books",
                        count(books),
                        description="4 more this week",
                        color="success",
                        chart_callback=books_per_week,
                        chart_type="area",
                    ),
                    StatWidget("Authors", count(select(func.count()).select_from(Author)), link="author/list"),
                    StatWidget(
                        "Out of stock",
                        count(books.where(Book.in_stock.is_(False))),
                        description="Order soon",
                        description_icon="lu lu-chart-line",
                        color="danger",
                    ),
                ]
            ),
            TableWidget(
                title="First books",
                columns=["Title", "Author", "Status"],
                rows_callback=first_books,
            ),
        ]
    )


def theme_from_environment() -> OatTheme:
    return OatTheme(**{name: os.environ.get(name.upper()) for name in ("accent", "base", "radius")})


def build_app(theme: BaseTheme | None = None, templates_dir: str = "templates") -> Starlette:
    add_demo_data()
    app = Starlette(routes=[Route("/", lambda request: RedirectResponse("/admin/"))])
    admin = Admin(
        engine,
        title="Oat Library",
        secret_key="only-for-this-demo",
        theme=theme or theme_from_environment(),
        templates_dir=templates_dir,
        i18n_config=I18nConfig(language_switcher=LANGUAGES),
        timezone_config=TimezoneConfig(timezone_switcher=["UTC", "Europe/Berlin", "Asia/Tokyo", "America/New_York"]),
        index_view=CustomView(menu_label="Home", icon="lu lu-house", path="/", widget=dashboard),
        auth_provider=DemoAuth(),
        middlewares=[Middleware(SessionMiddleware, secret_key="only-for-this-demo")],
    )
    admin.add_view(BookView(Book, icon="lu lu-book"))
    admin.add_view(
        DropDown(
            "People and tags",
            icon="lu lu-folder",
            views=[AuthorView(Author, icon="fa fa-users"), TagView(Tag, icon="lu lu-tag")],
        )
    )
    for view in gallery.views():
        admin.add_view(view)
    admin.add_view(Link(menu_label="Oat UI", icon="lu lu-external-link", url="https://oat.ink", target="_blank"))
    admin.mount_to(app)
    return app


if __name__ == "__main__":
    uvicorn.run(build_app(), host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
