"""Oat UI theme for starlette-admin."""

__version__ = "0.1.0"

from .classes import OatClasses
from .domain.errors import ThemeError
from .icons import OatIcons
from .theme import OatConfig, OatTheme

__all__ = ["OatClasses", "OatConfig", "OatIcons", "OatTheme", "ThemeError"]
