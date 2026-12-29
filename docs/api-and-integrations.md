# Python API & Integrations

`newrelic-sb-nrql-grammar` has **zero runtime dependencies** and exposes a
small, strictly typed resource API built on `importlib.resources`.

## Public API

| Symbol | Description |
| --- | --- |
| `GrammarVariant` | `Literal["nrql", "nrql_script"]` |
| `GRAMMAR_ENTRYPOINTS` | Mapping from variant to supported `start` rule names |
| `list_grammars()` | Returns `("nrql", "nrql_script")` |
| `get_grammars_directory()` | Directory `Path` with packaged `.lark` files |
| `get_grammar_path(variant)` | Filesystem `Path` to the `.lark` file |
| `load_grammar_text(variant)` | UTF-8 source text of the chosen grammar |

## AST Mode (Parsers & Language Servers)

```python
from lark import Lark

from newrelic_sb_nrql_grammar import GRAMMAR_ENTRYPOINTS, load_grammar_text

parser = Lark(
    load_grammar_text("nrql"),
    parser="lalr",
    start=list(GRAMMAR_ENTRYPOINTS["nrql"]),
    propagate_positions=True,
    maybe_placeholders=False,
)

tree = parser.parse(
    "SELECT count(*) FROM Transaction WHERE appName = 'MyApp' SINCE 1 hour ago",
    start="query_nrql",
)
print(tree.pretty())
```

## CST Mode (Lossless Formatters)

All punctuation and operator terminals are declared without leading
underscores, and comments are isolated with `%ignore` for `lexer_callbacks`:

```python
from lark import Lark

from newrelic_sb_nrql_grammar import load_grammar_text

comments: list[str] = []
cst_parser = Lark(
    load_grammar_text("nrql"),
    parser="lalr",
    start="query_nrql",
    keep_all_tokens=True,
    propagate_positions=True,
    lexer_callbacks={
        "SINGLE_LINE_COMMENT": lambda tok: comments.append(str(tok)),
        "MULTI_LINE_COMMENT": lambda tok: comments.append(str(tok)),
    },
)
```

## Multi-Query Scripts & Workbooks (`nrql_script.lark`)

Pass `import_paths=[get_grammars_directory()]` so `%import .nrql` resolves
cleanly from the installed package:

```python
from lark import Lark

from newrelic_sb_nrql_grammar import get_grammars_directory, load_grammar_text

script_parser = Lark(
    load_grammar_text("nrql_script"),
    parser="lalr",
    start=["start", "script_nrql"],
    import_paths=[get_grammars_directory()],
    propagate_positions=True,
)
```

## Interactive Autocomplete (`InteractiveParser`)

Because both grammars are strictly `LALR(1)`, consumers can inspect valid
lookahead tokens at cursor position in `O(1)`:

```python
interactive = parser.parse_interactive("SELECT ", start="query_nrql")
interactive.exhaust_lexer()
expected_tokens = interactive.accepts()
```
