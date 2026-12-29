# Contributing to New Relic NRQL Grammar

Thank you for contributing to `newrelic-sb-nrql-grammar`.

## Development Setup

This project uses `uv` and `poethepoet` (`poe`). Do not use `pip` or `poetry`
for local development.

```bash
uv sync --all-groups
```

## Branching Workflow

Follow Git Flow starting from `develop`:

```bash
git checkout -b feature/<name> develop
```

## Quality Checks

Run all linters, type checks, grammar checks, documentation checks, and tests
before submitting changes:

```bash
uv run poe lint
uv run poe lint:format
uv run poe lint:types
uv run poe lint:grammar
uv run poe lint:docs
uv run poe test
```

If you have access to the shared local validation corpus:

```bash
uv run poe test --corpus ../.nrql-corpus
```

## Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/). Commitizen
is configured in `pyproject.toml` for versioning and changelog generation.
