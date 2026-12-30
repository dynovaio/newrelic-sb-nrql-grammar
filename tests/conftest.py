from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from lark import Lark

from newrelic_sb_nrql_grammar import (
    GRAMMAR_ENTRYPOINTS,
    get_grammar_path,
    get_grammars_directory,
    load_grammar_text,
)


@dataclass(frozen=True)
class ExternalCorpus:
    """Loaded NRQL validation corpus from a structured or raw directory."""

    root: Path
    valid_queries: list[tuple[str, str]]
    invalid_queries: list[tuple[str, str]]
    workbooks: list[tuple[str, str]]


def _extract_json_queries(obj: Any) -> list[str]:
    """Recursively extract non-empty string values stored under the ``query`` key."""
    found: list[str] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "query" and isinstance(value, str) and value.strip():
                found.append(value)
            else:
                found.extend(_extract_json_queries(value))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(_extract_json_queries(item))
    return found


def _load_jsonl_records(path: Path) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue
        data = json.loads(stripped)
        rec_id = str(data.get("id", f"{path.name}:{idx}"))
        query = data["nrql"]
        records.append((rec_id, query))
    return records


def _load_normalized_corpus(
    corpus_path: Path, valid_jsonl: Path
) -> tuple[list[tuple[str, str]], list[tuple[str, str]], list[tuple[str, str]]]:
    valid_queries = _load_jsonl_records(valid_jsonl)
    invalid_jsonl = corpus_path / "invalid_queries.jsonl"
    invalid_queries = _load_jsonl_records(invalid_jsonl) if invalid_jsonl.is_file() else []
    workbooks_dir = corpus_path / "workbooks"
    workbooks = (
        [(wb_file.name, wb_file.read_text(encoding="utf-8")) for wb_file in sorted(workbooks_dir.glob("*.nrql"))]
        if workbooks_dir.is_dir()
        else []
    )
    return valid_queries, invalid_queries, workbooks


def _load_raw_corpus(
    corpus_path: Path,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]], list[tuple[str, str]]]:
    workbooks = [
        (str(nrql_file.relative_to(corpus_path)), nrql_file.read_text(encoding="utf-8"))
        for nrql_file in sorted(corpus_path.rglob("*.nrql"))
    ]
    valid_queries = [
        (f"{json_file.relative_to(corpus_path)}#{idx}", query)
        for json_file in sorted(corpus_path.rglob("*.json"))
        for idx, query in enumerate(_extract_json_queries(json.loads(json_file.read_text(encoding="utf-8"))), 1)
    ]
    return valid_queries, [], workbooks


def load_external_corpus(corpus_path: Path) -> ExternalCorpus:
    """Load an external NRQL corpus in either normalized JSONL or raw directory layout.

    Raises:
        pytest.UsageError: If ``corpus_path`` does not exist, is not a directory,
            or contains no discoverable NRQL queries or workbooks.
    """
    if not corpus_path.is_dir():
        raise pytest.UsageError(f"Corpus directory does not exist or is not a directory: {corpus_path}")

    valid_jsonl = corpus_path / "valid_queries.jsonl"
    if valid_jsonl.is_file():
        valid_queries, invalid_queries, workbooks = _load_normalized_corpus(corpus_path, valid_jsonl)
    else:
        valid_queries, invalid_queries, workbooks = _load_raw_corpus(corpus_path)

    if not (valid_queries or invalid_queries or workbooks):
        raise pytest.UsageError(f"No NRQL queries or workbooks found in corpus directory: {corpus_path}")

    return ExternalCorpus(
        root=corpus_path,
        valid_queries=valid_queries,
        invalid_queries=invalid_queries,
        workbooks=workbooks,
    )


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--corpus",
        "--corpus-dir",
        action="store",
        dest="corpus_dir",
        default=None,
        help="Optional path to an external NRQL corpus directory (structured JSONL or raw JSON/NRQL).",
    )


@pytest.fixture(scope="session")
def fixtures_dir() -> Path:
    return Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def external_corpus(pytestconfig: pytest.Config) -> ExternalCorpus:
    corpus_opt = pytestconfig.getoption("corpus_dir")
    if not corpus_opt:
        pytest.skip("No --corpus directory specified (running minimal public suite).")
    return load_external_corpus(Path(corpus_opt).expanduser().resolve())


def build_lalr_parser_with_capture(
    variant: str,
    *,
    keep_all_tokens: bool = False,
    lexer_callbacks: dict[str, Any] | None = None,
) -> tuple[Lark, list[str]]:
    conflicts: list[str] = []

    class _ConflictHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            message = record.getMessage()
            if "conflict" in message.lower() or "collision" in message.lower() or record.levelno >= logging.WARNING:
                conflicts.append(message)

    logger = logging.getLogger("lark")
    prev_level = logger.level
    logger.setLevel(logging.DEBUG)
    handler = _ConflictHandler()
    logger.addHandler(handler)
    try:
        kwargs: dict[str, Any] = {
            "parser": "lalr",
            "start": list(GRAMMAR_ENTRYPOINTS[variant]),  # type: ignore[index]
            "propagate_positions": True,
            "keep_all_tokens": keep_all_tokens,
            "maybe_placeholders": False,
            "import_paths": [get_grammars_directory()],
            "debug": True,
        }
        if lexer_callbacks is not None:
            kwargs["lexer_callbacks"] = lexer_callbacks
        compiled = Lark(load_grammar_text(variant), **kwargs)  # type: ignore[arg-type]
    finally:
        logger.removeHandler(handler)
        logger.setLevel(prev_level)
    return compiled, conflicts


@pytest.fixture(scope="session")
def nrql_ast_parser() -> Lark:
    parser, conflicts = build_lalr_parser_with_capture("nrql")
    assert conflicts == [], f"Unexpected LALR(1) conflicts in nrql.lark: {conflicts}"
    return parser


@pytest.fixture(scope="session")
def nrql_script_ast_parser() -> Lark:
    parser, conflicts = build_lalr_parser_with_capture("nrql_script")
    assert conflicts == [], f"Unexpected LALR(1) conflicts in nrql_script.lark: {conflicts}"
    return parser


@pytest.fixture(scope="session")
def nrql_grammar_path() -> Path:
    return get_grammar_path("nrql")
