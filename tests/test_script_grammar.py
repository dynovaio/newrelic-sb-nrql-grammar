from __future__ import annotations

from pathlib import Path

import pytest
from lark import Lark, LarkError

from tests.conftest import build_lalr_parser_with_capture


def test_nrql_script_ast_and_cst_zero_conflicts() -> None:
    _, ast_conflicts = build_lalr_parser_with_capture("nrql_script")
    assert ast_conflicts == []

    comments: list[str] = []
    cst_parser, cst_conflicts = build_lalr_parser_with_capture(
        "nrql_script",
        keep_all_tokens=True,
        lexer_callbacks={
            "SINGLE_LINE_COMMENT": lambda tok: comments.append(str(tok)),
            "MULTI_LINE_COMMENT": lambda tok: comments.append(str(tok)),
        },
    )
    assert cst_conflicts == []

    tree = cst_parser.parse(
        "/* wb */\n### Section 1\nSELECT 1 + 1; -- note\nSELECT 2 + 2 // end\n",
        start="start",
    )
    tokens = list(tree.scan_values(lambda v: hasattr(v, "type")))
    token_types = {t.type for t in tokens}
    assert len(comments) == 3
    assert {"SECTION_HEADER", "SEMICOLON"}.issubset(token_types)


@pytest.mark.parametrize(
    "script",
    [
        "",
        "   \n\t  ",
        "-- single line comment\n/* block comment */",
        "SELECT 1 + 1",
        "SELECT 1 + 1; SELECT 2 + 2;",
        "### Cell 1\nSELECT count(*) FROM Transaction\n### Cell 2\nSELECT * FROM Log; SELECT 1",
        "; ; ### Header only ;",
    ],
)
def test_nrql_script_valid_inputs(nrql_script_ast_parser: Lark, script: str) -> None:
    nrql_script_ast_parser.parse(script, start="start")


def test_nrql_script_parses_public_snippets_workbook(nrql_script_ast_parser: Lark, fixtures_dir: Path) -> None:
    workbook = (fixtures_dir / "queries_snippets.nrql").read_text(encoding="utf-8")
    tree = nrql_script_ast_parser.parse(workbook, start="script_nrql")
    queries = [n for n in tree.iter_subtrees() if n.data == "query_nrql"]
    assert len(queries) >= 20


def test_nrql_script_rejects_juxtaposed_queries_without_separator(
    nrql_script_ast_parser: Lark,
) -> None:
    with pytest.raises(LarkError):
        nrql_script_ast_parser.parse("SELECT 1 + 1 SELECT 2 + 2", start="start")
