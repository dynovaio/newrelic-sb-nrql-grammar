from __future__ import annotations

from lark import Lark, LarkError

from tests.conftest import ExternalCorpus


def test_external_corpus_valid_queries(nrql_ast_parser: Lark, external_corpus: ExternalCorpus) -> None:
    failures: list[str] = []
    for rec_id, query in external_corpus.valid_queries:
        try:
            nrql_ast_parser.parse(query, start="start")
        except LarkError as exc:
            first_line = str(exc).splitlines()[0]
            failures.append(f"{rec_id}: {first_line}")
    assert not failures, f"{len(failures)}/{len(external_corpus.valid_queries)} valid queries failed:\n" + "\n".join(
        failures[:20]
    )


def test_external_corpus_invalid_queries(nrql_ast_parser: Lark, external_corpus: ExternalCorpus) -> None:
    unexpected_passes: list[str] = []
    for rec_id, query in external_corpus.invalid_queries:
        try:
            nrql_ast_parser.parse(query, start="start")
            unexpected_passes.append(rec_id)
        except LarkError:
            pass
    assert not unexpected_passes, (
        f"{len(unexpected_passes)} invalid queries unexpectedly passed: {unexpected_passes[:20]}"
    )


def test_external_corpus_workbooks(nrql_script_ast_parser: Lark, external_corpus: ExternalCorpus) -> None:
    failures: list[str] = []
    for wb_name, content in external_corpus.workbooks:
        try:
            nrql_script_ast_parser.parse(content, start="start")
        except LarkError as exc:
            first_line = str(exc).splitlines()[0]
            failures.append(f"{wb_name}: {first_line}")
    assert not failures, f"{len(failures)}/{len(external_corpus.workbooks)} workbooks failed:\n" + "\n".join(
        failures[:20]
    )
