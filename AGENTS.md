# AGENTS.md - New Relic NRQL Grammar

## Project Overview

**New Relic NRQL Grammar** (`newrelic-sb-nrql-grammar`) is a
zero-runtime-dependency Python data/specification package distributing the
canonical **General Availability (GA)** Lark `LALR(1)` grammars for New Relic
Query Language (NRQL):

- `src/newrelic_sb_nrql_grammar/grammars/nrql.lark` (single-query canonical
  grammar)
- `src/newrelic_sb_nrql_grammar/grammars/nrql_script.lark` (multi-query and
  workbook grammar composing `.nrql`)

## Workflows

### Command execution

#### Python-related commands

Activate the virtual environment in the project root when running multiple
commands:

```bash
source .venv/bin/activate
```

Otherwise, execute Python tools exclusively with `uv run`:

```bash
uv run <command>
```

Prefer Poe tasks listed in `pyproject.toml` under `[tool.poe.tasks]`:

```bash
uv run poe lint
uv run poe lint:format
uv run poe lint:types
uv run poe lint:grammar
uv run poe lint:docs
uv run poe test
uv run poe test --corpus ../.nrql-corpus
uv run poe docs:build
```

### Corpus validation

- By default (and in CI/CD, `tox`, and `pre-commit`), `uv run poe test` runs
  only the minimal public fixture suite in `tests/fixtures/`.
- For extended local validation against the shared sanitized corpus, run:

```bash
uv run poe test --corpus ../.nrql-corpus
```

### Git branching and mirrors

- Always use Git Flow branching starting from `develop`:
  - `master`: production releases and auto-tags (`vX.Y.Z`)
  - `develop`: integration branch (default branch on GitLab `origin`)
  - `feature/<name>`: feature branches created from `develop`
- `origin` (GitLab) is the single source of truth. `github` is a manual
  marketing mirror only (do not configure automated remote mirroring).

### Commit changes

Every time changes are ready to commit, review ALL changes with a plain
`git status`, classify them into atomic Conventional Commits, and propose a
Commit Plan for confirmation before executing `git commit` or `git push`:

```markdown
### **Commit #$number**: short description

- **Type**: type of commit according to conventional commits config
- **Scope**: scope of the commit according to conventional commits config
- **Message**: $type($scope$): short commit message
- **Description**:
    - Long commit message describing changes in a bullet list
    - ...
- **Files included**:
    - The list of files to be committed
    - ...
```

Never use `--no-verify` unless explicitly approved.

### Script creation for task completion

Place any temporary or helper script under `.agents-scripts/`. Never create
utility scripts in `/tmp`, `docs/`, or the project root.

## Constraints

1. Do not use `poetry`.
2. Do not use `pip`.
3. Do not add runtime dependencies to `pyproject.toml` (`dependencies = []`).
4. Prefer `poe` tasks over raw commands.
5. Never commit or push unless explicitly instructed.
6. Do not use `git filter-branch` unless explicitly required.
