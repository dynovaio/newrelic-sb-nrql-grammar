"""Canonical GA Lark grammars for New Relic Query Language (NRQL)."""

from __future__ import annotations

from newrelic_sb_nrql_grammar.api import (
    GRAMMAR_ENTRYPOINTS,
    GrammarVariant,
    get_grammar_path,
    get_grammars_directory,
    list_grammars,
    load_grammar_text,
)

__version__ = "0.0.0"

__all__ = [
    "GRAMMAR_ENTRYPOINTS",
    "GrammarVariant",
    "__version__",
    "get_grammar_path",
    "get_grammars_directory",
    "list_grammars",
    "load_grammar_text",
]
