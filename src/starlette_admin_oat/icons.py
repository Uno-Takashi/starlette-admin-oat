"""Lucide icons for the vocabulary of starlette-admin.

Core draws icons as `<i class="...">`, so `css/lucide.css` provides them as masks. FontAwesome is linked as well:
applications name its classes in `ModelView.icon`, and core does so for files. The browser only loads its fonts when a
glyph is used.
"""

from __future__ import annotations

from starlette.requests import Request
from starlette_admin.helpers import static_url
from starlette_admin.theme import CoreIcons

from . import __version__

LUCIDE = {
    "list.new": "plus",
    "list.search": "search",
    "list.filter": "funnel",
    "list.columns": "columns-3",
    "list.import": "file-input",
    "list.export": "file-output",
    "list.row_actions": "ellipsis-vertical",
    "default_actions.view": "eye",
    "default_actions.edit": "pencil",
    "default_actions.delete": "trash-2",
    "pagination.prev": "chevron-left",
    "pagination.next": "chevron-right",
    "sort.none": "chevrons-up-down",
    "sort.asc": "chevron-up",
    "sort.desc": "chevron-down",
    "auth.logout": "log-out",
    "nav.language": "languages",
    "nav.world": "globe",
    "nav.user": "user",
    # Of starlette-admin after 1.0.5
    "nav.sidebar_toggle": "chevrons-left",
    "nav.item_fallback": "circle-dot",
    "flash.success": "circle-check",
    "flash.warning": "triangle-alert",
    "flash.error": "circle-alert",
    "flash.info": "info",
    "action.close": "x",
    "action.copy": "copy",
    "action.copy_done": "check",
    "field.boolean_true": "circle-check",
    "field.boolean_false": "circle-x",
    "list_field.add": "plus",
    "inline.add_row": "plus",
    "inline.delete_row": "trash-2",
    "inline_edit.save": "check",
    "inline_edit.cancel": "x",
    "panel.collapse_toggle": "chevron-down",
    "filter.remove_chip": "x",
    "filter_builder.add_condition": "plus",
    "filter_builder.add_group": "layers",
    "filter_builder.remove": "trash-2",
    "import.preview": "eye",
    "form.cancel": "x",
    "form.save": "save",
    # Only in the templates of this theme
    "nav.toggle": "menu",
    "nav.scheme_light": "sun",
    "nav.scheme_dark": "moon",
    "nav.scheme_auto": "monitor",
    "auth.password_show": "eye",
    "auth.password_hide": "eye-off",
}


class OatIcons(CoreIcons):
    icons = {**CoreIcons.icons, **{name: f"lu lu-{icon}" for name, icon in LUCIDE.items()}}

    def css_links(self, request: Request) -> list[str]:
        return [*super().css_links(request), static_url(request, "starlette_admin_oat/css/lucide.css", v=__version__)]
