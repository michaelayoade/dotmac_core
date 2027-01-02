# dotmac-core

A typed, composable application framework without a business domain.
It grows one accepted unit at a time.

[Master roadmap](ROADMAP.md) · [Engineering workflow](docs/engineering/README.md) · [Quality and security](docs/assurance/README.md) · [Product line engineering](docs/product-line/README.md) · [Kernel delivery plan](docs/kernel-plan/README.md) · [Kernel work queue](docs/kernel-plan/WORK.md)

[Independent domain libraries · agent guide](docs/domain-plan/README.md) · [Domain assignments](docs/domain-plan/WORK.md#the-next-four) · [Capability proof](docs/capability-plan/README.md)

| Unit | What | State |
|---|---|---|
| K00 | Engineering enforcement | accepted locally. [Core main protection](docs/engineering/GIT.md#core-enforcement-and-transition) is configured and proven for merges into `main`, [D-029](docs/kernel-plan/DEFECTS.md). The process of a release is still to be qualified |
| K01.1 | [Text field](docs/K01.1-text-field.md) | accepted |
| K01.2 | [Integer field](docs/K01.2-integer-field.md) | accepted |
| K01.3 | [Decimal field](docs/K01.3-decimal-field.md) | accepted |
| K01.4 | [Boolean field](docs/K01.4-boolean-field.md) | accepted |
| K01.5 | [Date field](docs/K01.5-date-field.md) | accepted |
| K01.6 | [Datetime field](docs/K01.6-datetime-field.md) | accepted |
| K01.7 | [UUID field](docs/K01.7-uuid-field.md) | accepted |
| K01.8 | [Choice field](docs/K01.8-choice-field.md) | accepted |
| K01.9 | [Null](docs/K01.9-null.md) | accepted with K04 |
| K02 | Constraints | met by K01: required, length, range and precision are settings of the fields |
| K03 | Validation | met by K01: every field answers `Accepted` or `Rejected` with typed faults |
| K04 | [Schema](docs/K04-schema.md) | reopened, [D-133](docs/kernel-plan/DEFECTS.md); before: accepted |
| K05 | [Record](docs/K05-record.md) | accepted |
For all rows after K05 use the [live queue](docs/kernel-plan/WORK.md) and its linked reports. Earlier decisions may be superseded. Run `python3.12 -B tools/assurance.py` to check current state and dependency impact. The [field, schema and record freeze](docs/kernel-plan/evidence/K05.1c.md#freeze) describes the contract. Consult the queue before relying on the evidence.

    uv sync
    uv run python tools/check.py

**Every unit:** specification, acceptance criteria, tests that fail,
implementation, strict types and checks, independent review, accepted.

**Admission rule:** would this be needed if no business application had ever
been built, and can it work without knowing the business? Twice yes, or it
stays out.

**What is protected against what:** [TRUST.md](docs/TRUST.md), binding for every unit
and every review.

**What a field trusts:** a genuine Python object of exactly the right type. Broken
objects that both type checkers already refuse to make, such as `UUID(int=1.5)`,
are not looked for (review of K01.4 to K01.7, 30 December 2026).

**A field is required, always.** The first eight units had a setting
`required=True`. It was taken out on 30 December 2026, with Michael's yes: a
switch inside a field can't be typed without a suppression. May be null
(`Nullable`) and may be left out (`default=`) are said around it.

## Licence

[MIT](LICENSE). Contributions from outside are not accepted for now.
