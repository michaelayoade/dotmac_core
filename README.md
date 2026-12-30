# dotmac-core

A typed, composable application framework without a business domain.
It grows one accepted unit at a time.

| Unit | What | State |
|---|---|---|
| K00 | Engineering enforcement | accepted locally; enforcement by GitHub waits for the repository there |
| K01.1 | [Text field](docs/K01.1-text-field.md) | accepted |
| K01.2 | [Integer field](docs/K01.2-integer-field.md) | accepted |
| K01.3 | [Decimal field](docs/K01.3-decimal-field.md) | in progress |

    uv sync
    uv run python tools/check.py

**Every unit:** specification, acceptance criteria, tests that fail,
implementation, strict types and checks, independent review, accepted.

**Admission rule:** would this be needed if no business application had ever
been built, and can it work without knowing the business? Twice yes, or it
stays out.
