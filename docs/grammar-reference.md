# Grammar Reference

`newrelic-sb-nrql-grammar` ships two strict `LALR(1)` Lark grammars with
**zero Shift/Reduce conflicts**, **zero Reduce/Reduce conflicts**, and **zero
regex collisions**.

## 1. `nrql.lark` (Single-Query Canonical Grammar)

`nrql.lark` models the public New Relic Query Language specification as a dual
CST/AST grammar.

### Entrypoints

| Entrypoint | Purpose |
| --- | --- |
| `start` | Optional query (`query_nrql?`) for empty/comment inputs |
| `query_nrql` | Complete NRQL query (`SHOW`, `DELETE`, or `SELECT`/`FROM`) |
| `macro_expression` | Body of an organization-level NRQL Macro definition |
| `evaluable` | Isolated expression (filters, predicates, arithmetic/boolean) |

### Supported Language Features

- **Query variants**: `SELECT ... [FROM ...]`, `FROM ... SELECT ...`, `SELECT`
  without `FROM`, `SHOW EVENT TYPES [SINCE ...] [UNTIL ...]` (at most one
  `SINCE` and one `UNTIL`), and bidirectional Pipeline Control `DELETE`
  (`DELETE ... FROM ...` and `FROM ... DELETE ...`, with 0+ `WHERE` clauses
  and at most one `WITH TIMEZONE`).
- **Bindings**: `WITH` and `EXPAND` require explicit `AS <target>` on general
  expressions and `(WHERE ...)` filters (bare identifiers are allowed in
  `EXPAND`, and named substitutions `{{var}}` / `$macro` are allowed in both).
  Tuple destructuring `WITH aparse(...) AS (a, b)` is supported without mixing
  tuple bindings and bare projections in `macro_expression`.
- **Data sources & joins**: `FROM Event1, Event2`, `FROM (subquery)`,
  `FROM lookup(table)`, and `[LEFT | INNER] JOIN (subquery) ON [expr =] key`.
  Unquoted event types and lookup tables use `event_type_identifier` (a single
  ASCII segment starting with a letter, e.g. `CustomDataTable`); names with
  dots, spaces, colons, hyphens, leading digits, or non-ASCII characters must
  be backtick-quoted (e.g. `` `Custom.DataTable` ``).
- **Grouping & ordering**: `FACET` (single, tuples, `CASES(...)`, `OR`
  coalescing, `AS label IN (...)`, and `FACET ... ORDER BY func(...)` without
  `ASC`/`DESC`), plus table
  `ORDER BY (compound_id | label | substitution) [ASC | DESC]`.
- **Time clauses**: `SINCE` and `UNTIL` accepting relative durations with
  `AGO`, `NOW` / `TODAY` / `YESTERDAY` (unquoted), weekdays with optional
  `AT '...'`, `THIS`/`LAST <singular_unit> [AT '...']`, integer epoch
  timestamps, ISO strings, and simple template variables `{{var}}`.
- **Aggregation & shaping**: `TIMESERIES [duration | INT | MAX | AUTO]
  [SLIDE BY ...]`, `PREDICT [holtWinters(...) | AUTO] [BY ...] [USING ...]`,
  `COMPARE WITH duration AGO`, `WITH TIMEZONE`, `WITH METRIC_FORMAT`,
  `LIMIT (INT | MAX | substitution)`, `OFFSET INT`, and `EXTRAPOLATE`.
- **Expressions & literals**: standard boolean precedence (`NOT > AND > OR`),
  non-chaining comparisons, single-quoted strings `'...'`, lowercase raw regex
  literals `r'...'` (restricted to `RLIKE` and positional function arguments),
  literal arrays/maps with signed numbers (`[-1, -2.5]`, `{a: -1, b: +2}`),
  parenthesized projections (`SELECT (count(*) AS c, max(d) AS m)`), and strict
  tuples without trailing commas.
- **Identifiers & substitutions**: disjoint `IDENTIFIER` (ASCII) and
  `UNICODE_IDENTIFIER` (Latin accented characters such as `Aplicación`),
  backtick-quoted segments (e.g. ``a.`b-c`.d``), contiguous
  `WILDCARD_IDENTIFIER` (`%cpu%`, `disk%`), simple `{{var}}` template
  variables, contiguous `MACRO_IDENT` (`$macro`, `` $`my#Macro` ``), and
  1-based `MACRO_PARAM` (`$1`, `$2`, ...).
- **Hybrid functions**: documented built-in functions and official aliases
  (`fromDateTime`, `fromTimestamp`, `regexCapture`, `anchorParse`, `jsonParse`,
  `irate`, `deriv`, `idelta`) are explicitly declared alongside a
  conflict-free `unknown_function_call` fallback. Wildcard `(*)` is exclusive
  to `COUNT(*)`, positional arguments must precede keyword arguments, and
  `holtWinters(...)` / `lookup(...)` are restricted to `PREDICT` and `FROM`
  respectively (while remaining valid attribute/alias names).

### Intentionally Excluded Syntax

- Legacy non-public keywords absent from New Relic's public NRQL docs: `BEGIN`,
  `BEGINTIME`, `END`, `ENDTIME`, `EVENTTYPES`, `FULL`, `OUTER`, `RIGHT`, and
  backtick-quoted `` `now` `` / `` `today` `` / `` `yesterday` ``.
- Unsupported NRDB syntax: `FROM *`, `.*` wildcards in compound identifiers,
  trailing commas in tuples (`IN (1,)`), arbitrary `JOIN ... ON <expr>`,
  plural units in `THIS`/`LAST`, macros inside `SINCE`/`UNTIL`, and `$1` macro
  parameters in `FROM`/`WITH`/`EXPAND`.
- Beta feature-flagged constructs: lambdas (`->`), double-quoted format strings
  (`"..."`), `TIMESERIES ... SNAPPED` / `SNAP TO`, expressive slicing (`a:b`,
  `[*]`), dynamic array/map expressions, method chaining (`attr.lower()`), and
  scoped/implicit `WITH` bindings.
- Undocumented internal directives: `RAW`, `NOCACHE`, `NR_FEATURES`, and
  `NOOP`.

## 2. `nrql_script.lark` (Multi-Query & Workbook Grammar)

`nrql_script.lark` composes `nrql.lark` via
`%import .nrql (query_nrql, WS, SINGLE_LINE_COMMENT, MULTI_LINE_COMMENT)`
without duplicating rules.

| Entrypoint | Purpose |
| --- | --- |
| `start` | Complete script or workbook (`script_nrql`) |
| `script_nrql` | Zero or more `query_nrql` separated by `;` or `###` |

Empty files and comment-only files are accepted. Juxtaposed queries without `;`
or `###` between them are explicitly rejected.
