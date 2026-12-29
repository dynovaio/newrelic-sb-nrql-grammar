from __future__ import annotations

import json
from pathlib import Path

import pytest

from newrelic_sb_nrql_grammar import (
    GRAMMAR_ENTRYPOINTS,
    __version__,
    get_grammar_path,
    get_grammars_directory,
    list_grammars,
    load_grammar_text,
)
from tests.conftest import load_external_corpus


def test_version_is_defined() -> None:
    assert isinstance(__version__, str)
    assert __version__


def test_list_grammars_returns_both_variants() -> None:
    assert list_grammars() == ("nrql", "nrql_script")


def test_get_grammars_directory_contains_assets() -> None:
    grammars_dir = get_grammars_directory()
    assert grammars_dir.is_dir()
    assert (grammars_dir / "nrql.lark").is_file()
    assert (grammars_dir / "nrql_script.lark").is_file()


@pytest.mark.parametrize("variant", ["nrql", "nrql_script"])
def test_get_grammar_path_and_load_text(variant: str) -> None:
    path = get_grammar_path(variant)  # type: ignore[arg-type]
    assert path.is_file()
    text = load_grammar_text(variant)  # type: ignore[arg-type]
    assert text.startswith("// lark-lint:")
    assert variant in GRAMMAR_ENTRYPOINTS


def test_invalid_variant_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Unknown grammar variant"):
        get_grammar_path("nonexistent")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Unknown grammar variant"):
        load_grammar_text("nonexistent")  # type: ignore[arg-type]


def test_load_external_corpus_missing_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(pytest.UsageError, match="does not exist"):
        load_external_corpus(tmp_path / "missing")


def test_load_external_corpus_file_instead_of_dir_raises(tmp_path: Path) -> None:
    f = tmp_path / "file.txt"
    f.write_text("SELECT 1", encoding="utf-8")
    with pytest.raises(pytest.UsageError, match="not a directory"):
        load_external_corpus(f)


def test_load_external_corpus_empty_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(pytest.UsageError, match="No NRQL queries"):
        load_external_corpus(tmp_path)


def test_load_external_corpus_structured_jsonl(tmp_path: Path) -> None:
    (tmp_path / "valid_queries.jsonl").write_text(
        json.dumps({"id": "q1", "nrql": "SELECT count(*) FROM Transaction"}) + "\n\n",
        encoding="utf-8",
    )
    (tmp_path / "invalid_queries.jsonl").write_text(
        json.dumps({"id": "i1", "nrql": "FROM"}) + "\n",
        encoding="utf-8",
    )
    wb_dir = tmp_path / "workbooks"
    wb_dir.mkdir()
    (wb_dir / "workbook_001.nrql").write_text("### Q1\nSELECT 1 + 1\n", encoding="utf-8")

    corpus = load_external_corpus(tmp_path)
    assert corpus.valid_queries == [("q1", "SELECT count(*) FROM Transaction")]
    assert corpus.invalid_queries == [("i1", "FROM")]
    assert len(corpus.workbooks) == 1
    assert corpus.workbooks[0][0] == "workbook_001.nrql"


def test_load_external_corpus_raw_dashboard_and_nrql(tmp_path: Path) -> None:
    (tmp_path / "sample.nrql").write_text("SELECT 1 + 1;\n", encoding="utf-8")
    dash = {"pages": [{"widgets": [{"query": "SELECT count(*) FROM Log"}, {"query": "   "}]}]}
    (tmp_path / "dash.json").write_text(json.dumps(dash), encoding="utf-8")

    corpus = load_external_corpus(tmp_path)
    assert corpus.valid_queries == [("dash.json#1", "SELECT count(*) FROM Log")]
    assert corpus.invalid_queries == []
    assert corpus.workbooks == [("sample.nrql", "SELECT 1 + 1;\n")]
