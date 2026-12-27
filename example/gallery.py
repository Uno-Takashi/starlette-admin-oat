"""The fields and widgets that the library of books does not need, on two pages: to see that the theme covers them."""

from __future__ import annotations

import base64
import tempfile
from datetime import time
from pathlib import Path
from typing import Any

from sqlalchemy import JSON, Engine, String, Text, Time
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from starlette.requests import Request
from starlette_admin import (
    CollectionField,
    ColorField,
    ComputedField,
    CustomView,
    EmailField,
    FileField,
    ImageField,
    JSONField,
    ListField,
    SlugField,
    StringField,
    TagsField,
    TimeField,
    TinyMCEEditorField,
    URLField,
)
from starlette_admin.contrib.sqla import ModelView
from starlette_admin.storage import LocalStorage
from starlette_admin.types import RowActionsDisplayType, RowActionsPosition
from starlette_admin.widgets import (
    Breakpoints,
    CardRowWidget,
    ChartWidget,
    ColumnWidget,
    DividerWidget,
    FieldRef,
    FieldsetWidget,
    GridWidget,
    HtmlWidget,
    PanelWidget,
    RowWidget,
    StatWidget,
    TableWidget,
    TabsWidget,
    TextWidget,
)

PIXEL = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
_temporary = tempfile.TemporaryDirectory(prefix="starlette-admin-oat-", ignore_cleanup_errors=True)
FILES = Path(_temporary.name)
STORAGE = LocalStorage(FILES, name="gallery", public=True)


class Base(DeclarativeBase):
    pass


class Sample(Base):
    __tablename__ = "sample"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(100))
    colour: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(200))
    website: Mapped[str | None] = mapped_column(String(200))
    opens: Mapped[time | None] = mapped_column(Time)
    body: Mapped[str | None] = mapped_column(Text)
    settings: Mapped[Any | None] = mapped_column(JSON)
    keywords: Mapped[Any | None] = mapped_column(JSON)
    links: Mapped[Any | None] = mapped_column(JSON)
    address: Mapped[Any | None] = mapped_column(JSON)
    attachment: Mapped[Any | None] = mapped_column(JSON)
    picture: Mapped[Any | None] = mapped_column(JSON)


class SampleView(ModelView):
    fields = [
        "id",
        StringField("name", required=True, help_text="The slug follows this name."),
        SlugField("slug", populate_from="name", required=True),
        ColorField("colour"),
        ComputedField(
            "summary", getter=lambda request, obj: f"{obj.name} ({obj.slug})", help_text="From name and slug."
        ),
        EmailField("email", copy_to_clipboard=True),
        URLField("website"),
        TimeField("opens"),
        TinyMCEEditorField("body", menubar=True, extra_options={"plugins": "code", "promotion": False}),
        JSONField("settings"),
        TagsField("keywords"),
        ListField(StringField("links")),
        CollectionField("address", fields=[StringField("street"), StringField("city", required=True)]),
        FileField("attachment", storage=STORAGE),
        ImageField("picture", storage=STORAGE),
    ]
    exclude_fields_from_list = ["body", "summary"]
    row_actions_display_type = RowActionsDisplayType.DROPDOWN
    row_actions_position = RowActionsPosition.AFTER_COLUMNS
    show_detail_search = True
    form_layout = [
        TabsWidget(
            tabs=[
                (
                    "Basics",
                    [
                        "name",
                        "slug",
                        "summary",
                        ("colour", "opens"),
                        ("email", FieldRef("website", prepend="https://")),
                    ],
                ),
                ("Text and data", ["body", "settings"]),
                ("Lists", ["keywords", "links", "address"]),
            ]
        ),
        PanelWidget("Files", children=["attachment", "picture"], collapsible=True, icon="lu lu-paperclip"),
    ]


async def loans(request: Request) -> list[dict]:
    return [{"name": "Loans", "data": [12, 19, 15, 22, 28, 24]}, {"name": "Returns", "data": [9, 14, 17, 18, 21, 26]}]


async def per_week(request: Request) -> list[dict]:
    return [{"name": "A week", "data": [3, 5, 4, 7, 6, 9, 4]}]


async def shares(request: Request) -> list[int]:
    return [44, 31, 25]


async def visitors(request: Request) -> int:
    return 1284


async def opening_hours(request: Request) -> list[list[str]]:
    return [["Monday", "10 to 18"], ["Saturday", "10 to 14"]]


def widgets_page(request: Request) -> ColumnWidget:
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    figures = [("Visitors", "azure"), ("Members", "purple"), ("Returned", "green"), ("Late", "orange")]
    return ColumnWidget(
        children=[
            GridWidget(
                breakpoints=Breakpoints(default=1, md=2, lg=3),
                children=[
                    ChartWidget("Loans", "bar", loans, height=220, options={"xaxis": {"categories": months}}),
                    ChartWidget(
                        "By month",
                        "line",
                        loans,
                        height=220,
                        options={"xaxis": {"categories": months, "title": {"text": "Month"}}},
                    ),
                    ChartWidget("Genres", "donut", shares, height=220, options={"labels": ["Novel", "Essay", "Poem"]}),
                ],
            ),
            TabsWidget(
                tabs=[
                    ("Notes", TextWidget("**Bold**, `code` and a list:\n\n- one\n- two", markdown=True)),
                    ("Plain", TextWidget("Only text.")),
                ],
                save_state=False,
            ),
            RowWidget(
                children=[
                    StatWidget("Visitors", visitors, countup=True, link="#", description="This month"),
                    TableWidget("", columns=["Day", "Open"], rows_callback=opening_hours),
                ]
            ),
            CardRowWidget(
                children=[
                    StatWidget(
                        title,
                        visitors,
                        description="4 more this week",
                        color=color,
                        chart_callback=per_week,
                        chart_type="area",
                    )
                    for title, color in figures
                ]
            ),
            TextWidget("### A heading\n\nText on a card.\n\n> A quotation", markdown=True, card=True),
            HtmlWidget("<p>HTML of the application with <a href='#'>a link</a> and <code>code</code>.</p>"),
            DividerWidget(),
            PanelWidget("Open panel", children=[TextWidget("A panel that closes.")], collapsible=True),
            PanelWidget("Closed panel", children=[TextWidget("Hidden.")], collapsible=True, collapsed=True),
            FieldsetWidget("A fieldset", children=[TextWidget("Text in a fieldset.")]),
        ]
    )


def views() -> list:
    return [
        SampleView(Sample, icon="lu lu-shapes"),
        CustomView(
            menu_label="Widgets",
            icon="lu lu-layout-dashboard",
            path="/widgets",
            route_name="widgets",
            widget=widgets_page,
        ),
    ]


def add_demo_data(engine: Engine) -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    (FILES / "report.txt").write_text("A small file.\n")
    (FILES / "picture.png").write_bytes(base64.b64decode(PIXEL))

    def stored(key: str, content_type: str) -> dict:
        size = (FILES / key).stat().st_size
        return {"storage": "gallery", "key": key, "filename": key, "content_type": content_type, "size": size}

    with Session(engine) as session:
        session.add(
            Sample(
                name="First sample",
                slug="first-sample",
                colour="#0f766e",
                email="mika@example.com",
                website="https://example.com",
                opens=time(9, 30),
                body="<h2>A title</h2><p>Some <strong>rich</strong> text with <a href='#'>a link</a>.</p>",
                settings={"theme": "oat", "levels": [1, 2, 3], "nested": {"on": True}},
                keywords=["small", "quiet"],
                links=["https://example.com/a", "https://example.com/b"],
                address={"street": "1 Main Street", "city": "Sapporo"},
                attachment=stored("report.txt", "text/plain"),
                picture=stored("picture.png", "image/png"),
            )
        )
        session.add(Sample(name="Empty sample", slug="empty-sample", email="", keywords=[], links=[]))
        session.commit()
