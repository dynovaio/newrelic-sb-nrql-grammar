# Grammar Reference

`newrelic-sb-nrql-grammar` ships two strict `LALR(1)` Lark grammars with
**zero Shift/Reduce conflicts**, **zero Reduce/Reduce conflicts**, and **zero
regex collisions**.

## 1. `nrql.lark` (Single-Query Canonical GA Grammar)

`nrql.lark` models the **General Availability (GA)** New Relic Query Language
specification as a dual CST/AST grammar.

### Entrypoints

| Entrypoint | Purpose |
| --- | --- |
| `start` | Optional query (`query_nrql?`) for empty/comment inputs |
| `query_nrql` | Complete NRQL statement (`SHOW`, `DELETE`, or `SELECT`/`FROM`) |
| `macro_expression` | Body of an organization-level NRQL Macro definition |
| `evaluable` | Isolated expression (filters, predicates, arithmetic/boolean) |

### Supported GA Features

- **Query variants**: `SELECT ... [FROM ...]`, `FROM ... SELECT ...`, `SELECT`
  without `FROM`, `SHOW EVENT TYPES` / `SHOW EVENTTYPES`, and bidirectional
  Pipeline Control `DELETE` (`DELETE ... FROM ...` and `FROM ... DELETE ...`).
- **Bindings**: `WITH expr AS alias`, tuple destructuring
  `WITH aparse(...) AS (a, b)`, and `EXPAND array_attr [AS item]`.
- **Data sources & joins**: `FROM Event1, Event2`, `FROM *`, `FROM (subquery)`,
  `FROM lookup(table)`, and
  `[INNER | LEFT [OUTER] | RIGHT [OUTER] | FULL [OUTER]] JOIN (subquery) ON`.
- **Grouping & ordering**: `FACET` (single, tuples, `CASES(...)`, `OR`
  coalescing, `AS label IN (...)`, and `FACET ... ORDER BY func(...)` without
  `ASC`/`DESC`), plus table
  `ORDER BY (compound_id | label | substitution) [ASC | DESC]`.
- **Time clauses**: `SINCE` / `BEGIN` / `BEGINTIME` and `UNTIL` / `END` /
  `ENDTIME` accepting relative durations with `AGO`, `NOW` / `TODAY` /
  `YESTERDAY` (including backtick-quoted forms), weekdays with optional
  `AT '...'`, `THIS`/`LAST <unit> [AT '...']`, integer epoch timestamps, and
  ISO strings.
- **Aggregation & shaping**: `TIMESERIES [duration | INT | MAX | AUTO]
  [SLIDE BY ...]`, `PREDICT [holtwinters(...) | AUTO] [BY ...] [USING ...]`,
  `COMPARE WITH duration AGO`, `WITH TIMEZONE`, `WITH METRIC_FORMAT`,
  `LIMIT (INT | MAX | substitution)`, `OFFSET INT`, and `EXTRAPOLATE`.
- **Expressions & literals**: standard boolean precedence (`NOT > AND > OR`),
  non-chaining comparisons, single-quoted strings `'...'`, lowercase raw regex
  literals `r'...'`, literal arrays/maps with signed numbers (`[-1, -2.5]`,
  `{a: -1, b: +2}`), parenthesized projections
  (`SELECT (count(*) AS c, max(d) AS m)`), SQL-LIKE wildcard identifiers
  (`%cpu%`, `disk%`, `a % _b`), template variables `{{var}}`, and NRQL macros
  (`$macro`, `$macro(args)`, `$1`).
- **Hybrid GA functions**: all GA built-in functions and official aliases
  (`fromDateTime`, `fromTimestamp`, `regexCapture`, `anchorParse`, `jsonParse`,
  `irate`, `deriv`, `idelta`) are explicitly declared alongside a
  conflict-free `unknown_function_call` fallback.

### Intentionally Excluded Syntax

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
| `script_nrql` | Zero or more `query_nrql` statements separated by `;` / `###` |

Empty files and comment-only files are accepted. Juxtaposed queries without `;`
or `###` between them are explicitly rejected.
