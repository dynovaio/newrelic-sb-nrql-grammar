"""Resource access helpers for packaged NRQL Lark grammars."""

from __future__ import annotations

from importlib import resources
from pathlib import Path
from typing import Final, Literal

GrammarVariant = Literal["nrql", "nrql_script"]

GRAMMAR_FILES: Final[dict[GrammarVariant, str]] = {
    "nrql": "nrql.lark",
    "nrql_script": "nrql_script.lark",
}

GRAMMAR_ENTRYPOINTS: Final[dict[GrammarVariant, tuple[str, ...]]] = {
    "nrql": ("start", "query_nrql", "macro_expression", "evaluable"),
    "nrql_script": ("start", "script_nrql"),
}


def list_grammars() -> tuple[GrammarVariant, ...]:
    """Return the supported grammar variant identifiers."""
    return ("nrql", "nrql_script")


def get_grammars_directory() -> Path:
    """Return the filesystem directory containing the packaged `.lark` grammars.

    Useful for passing ``import_paths=[get_grammars_directory()]`` when loading
    ``nrql_script.lark`` or composing custom grammars via ``%import``.
    """
    traversable = resources.files("newrelic_sb_nrql_grammar.grammars")
    directory = Path(str(traversable))
    return directory


def get_grammar_path(variant: GrammarVariant = "nrql") -> Path:
    """Return the filesystem path to the requested NRQL grammar file.

    Args:
        variant: Grammar variant identifier (``"nrql"`` or ``"nrql_script"``).

    Raises:
        ValueError: If ``variant`` is not a recognized grammar variant.
    """
    filename = GRAMMAR_FILES.get(variant)
    if filename is None:
        valid = tuple(GRAMMAR_FILES)
        raise ValueError(f"Unknown grammar variant: {variant!r}. Expected one of {valid}.")
    return get_grammars_directory() / filename


def load_grammar_text(variant: GrammarVariant = "nrql") -> str:
    """Load the UTF-8 source text of the requested NRQL grammar.

    Args:
        variant: Grammar variant identifier (``"nrql"`` or ``"nrql_script"``).

    Raises:
        ValueError: If ``variant`` is not a recognized grammar variant.
    """
    return get_grammar_path(variant).read_text(encoding="utf-8")
