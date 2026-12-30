from __future__ import annotations

import json
from pathlib import Path

import pytest
from lark import Lark, LarkError

from tests.conftest import build_lalr_parser_with_capture


def _split_fixture_queries(text: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        if line.strip().startswith("###"):
            if current:
                q = "\n".join(current).strip().rstrip(";")
                if q:
                    blocks.append(q)
                current = []
            continue
        if line.strip().startswith("//") and not current:
            continue
        current.append(line)
    if current:
        q = "\n".join(current).strip().rstrip(";")
        if q:
            blocks.append(q)
    return blocks


def test_nrql_ast_and_cst_zero_conflicts() -> None:
    _, ast_conflicts = build_lalr_parser_with_capture("nrql")
    assert ast_conflicts == []

    comments: list[str] = []
    cst_parser, cst_conflicts = build_lalr_parser_with_capture(
        "nrql",
        keep_all_tokens=True,
        lexer_callbacks={
            "SINGLE_LINE_COMMENT": lambda tok: comments.append(str(tok)),
            "MULTI_LINE_COMMENT": lambda tok: comments.append(str(tok)),
        },
    )
    assert cst_conflicts == []

    tree = cst_parser.parse(
        "/* header */\nSELECT count(*) -- inline\nFROM Transaction // tail",
        start="query_nrql",
    )
    tokens = list(tree.scan_values(lambda v: hasattr(v, "type")))
    token_types = {t.type for t in tokens}
    assert len(comments) == 3
    assert {"OPEN_PAREN", "CLOSE_PAREN", "STAR"}.issubset(token_types)


def test_interactive_parser_autocomplete(nrql_ast_parser: Lark) -> None:
    interactive = nrql_ast_parser.parse_interactive("SELECT ", start="query_nrql")
    interactive.exhaust_lexer()
    accepts = interactive.accepts()
    assert len(accepts) > 0
    assert "IDENTIFIER" in accepts
    assert "STAR" in accepts


def test_public_snippets_fixture(nrql_ast_parser: Lark, fixtures_dir: Path) -> None:
    text = (fixtures_dir / "queries_snippets.nrql").read_text(encoding="utf-8")
    queries = _split_fixture_queries(text)
    assert len(queries) >= 20
    for query in queries:
        nrql_ast_parser.parse(query, start="query_nrql")


def test_feature_matrix(nrql_ast_parser: Lark, fixtures_dir: Path) -> None:
    cases = json.loads((fixtures_dir / "queries_matrix.json").read_text(encoding="utf-8"))
    assert len(cases) == 60
    for case in cases:
        tree = nrql_ast_parser.parse(case["query"], start=case["entrypoint"])
        if "futureUnknownFunc" in case["query"]:
            assert any(node.data == "unknown_function_call" for node in tree.iter_subtrees())


def test_negative_cases_rejected(nrql_ast_parser: Lark, fixtures_dir: Path) -> None:
    cases = json.loads((fixtures_dir / "queries_negative.json").read_text(encoding="utf-8"))
    assert len(cases) == 79
    for case in cases:
        with pytest.raises(LarkError, match=r".+"):
            nrql_ast_parser.parse(case["query"], start=case.get("entrypoint", "query_nrql"))


@pytest.mark.parametrize("call", ["earliestn(duration, 5)", "latestn(duration, 5)"])
def test_internal_stable_functions_parse_as_unknown(nrql_ast_parser: Lark, call: str) -> None:
    tree = nrql_ast_parser.parse(f"SELECT {call} FROM Transaction", start="query_nrql")
    assert any(node.data == "unknown_function_call" for node in tree.iter_subtrees())
