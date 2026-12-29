[![Community-Project][repository:banner]][dynova:homepage]

[![PyPI - Supported versions][pypi:badge:python]][pypi:package]
[![PyPI - Package version][pypi:badge:version]][pypi:package]
[![PyPI - Downloads][pypi:badge:downloads]][pypi:package]
[![PyPI - License][pypi:badge:license]][pypi:package]

[![Codacy Grade Badge][codacy:grade]][codacy:dashboard]
[![Codacy Coverage Badge][codacy:coverage]][codacy:dashboard]
[![GitLab Pipeline Status][repository:pipeline]][repository:commits]

# New Relic NRQL Grammar

Canonical **General Availability (GA)** [Lark][href:lark-parser] `LALR(1)`
grammars for the New Relic Query Language ([NRQL][href:nrql]), packaged as a
lightweight, **zero-runtime-dependency** Python library for the SoftButterfly /
Dynova NRQL ecosystem.

## Features

- **Zero runtime dependencies**: pure resource package backed by
  `importlib.resources` (`py.typed` included).
- **Strict `LALR(1)`**: zero Shift/Reduce conflicts, zero Reduce/Reduce
  conflicts, and zero regex collisions.
- **Dual CST/AST design**: compatible with both `lark.ast_utils`
  (`maybe_placeholders=False`) and lossless formatters (`keep_all_tokens=True`
  plus `lexer_callbacks`).
- **Two packaged grammars**:
  - `nrql.lark`: single-query GA grammar (`start`, `query_nrql`,
    `macro_expression`, `evaluable`).
  - `nrql_script.lark`: multi-query workbook grammar composing `.nrql` with `;`
    and `###` delimiters.

## Installation

```bash
pip install newrelic-sb-nrql-grammar
```

Or with `uv`:

```bash
uv add newrelic-sb-nrql-grammar
```

## Quick Start

```python
from lark import Lark

from newrelic_sb_nrql_grammar import (
    GRAMMAR_ENTRYPOINTS,
    get_grammars_directory,
    load_grammar_text,
)

# Single-query parser
parser = Lark(
    load_grammar_text("nrql"),
    parser="lalr",
    start=list(GRAMMAR_ENTRYPOINTS["nrql"]),
    propagate_positions=True,
)
tree = parser.parse(
    "SELECT count(*) FROM Transaction WHERE appName = 'MyApp' SINCE 1 hour ago",
    start="query_nrql",
)
print(tree.pretty())

# Multi-query workbook parser
script_parser = Lark(
    load_grammar_text("nrql_script"),
    parser="lalr",
    start=list(GRAMMAR_ENTRYPOINTS["nrql_script"]),
    import_paths=[get_grammars_directory()],
)
```

## Development

```bash
uv sync --all-groups
uv run poe lint
uv run poe lint:types
uv run poe lint:grammar
uv run poe lint:docs
uv run poe test
```

To run extended local validation against an external NRQL corpus directory
(structured JSONL or raw `.json`/`.nrql` files):

```bash
uv run poe test --corpus ../.nrql-corpus
```

## Documentation

Full documentation is available at
[softbutterfly.gitlab.io/open-source/newrelic-sb-nrql-grammar][href:docs].

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md][href:contributing] and
[CODE_OF_CONDUCT.md][href:code-of-conduct] before opening a merge request.

## License

Licensed under the Apache-2.0 License. See [LICENSE][href:license].

## Disclaimer

This project is not affiliated with or endorsed by New Relic, Inc.

[dynova:homepage]: https://dynova.io
[repository:banner]: https://gitlab.com/softbutterfly/open-source/open-source-office/-/raw/master/assets/dynova/dynova-open-source--banner--community-project.png
[repository:pipeline]: https://gitlab.com/softbutterfly/open-source/newrelic-sb-nrql-grammar/badges/master/pipeline.svg
[repository:commits]: https://gitlab.com/softbutterfly/open-source/newrelic-sb-nrql-grammar/-/commits/master

[pypi:package]: https://pypi.org/project/newrelic-sb-nrql-grammar/
[pypi:badge:python]: https://img.shields.io/pypi/pyversions/newrelic-sb-nrql-grammar
[pypi:badge:version]: https://img.shields.io/pypi/v/newrelic-sb-nrql-grammar
[pypi:badge:downloads]: https://img.shields.io/pypi/dm/newrelic-sb-nrql-grammar
[pypi:badge:license]: https://img.shields.io/pypi/l/newrelic-sb-nrql-grammar

[codacy:grade]: https://app.codacy.com/project/badge/Grade/7fa6a8fefd9f44089256dc9657194bbd
[codacy:coverage]: https://app.codacy.com/project/badge/Coverage/7fa6a8fefd9f44089256dc9657194bbd
[codacy:dashboard]: https://app.codacy.com/gl/softbutterfly/newrelic-sb-nrql-grammar/dashboard?utm_source=gl&utm_medium=referral&utm_content=&utm_campaign=Badge_grade

[href:lark-parser]: https://github.com/lark-parser/lark
[href:nrql]: https://docs.newrelic.com/docs/nrql/get-started/introduction-nrql-new-relics-query-language/
[href:docs]: https://softbutterfly.gitlab.io/open-source/newrelic-sb-nrql-grammar
[href:contributing]: ./CONTRIBUTING.md
[href:code-of-conduct]: ./CODE_OF_CONDUCT.md
[href:license]: https://gitlab.com/softbutterfly/open-source/newrelic-sb-nrql-grammar/-/blob/master/LICENSE
