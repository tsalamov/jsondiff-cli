"""Public surface for the JSON structure differ."""

from .core import (
    Change,
    diff_documents,
    flatten,
    format_text,
    parse_ignore,
    summarise,
)

__all__ = [
    "Change",
    "diff_documents",
    "flatten",
    "format_text",
    "parse_ignore",
    "summarise",
]

__version__ = "0.2.0"
