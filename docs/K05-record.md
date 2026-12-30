# K05 Record

A record holds values that its schema accepted, and never changes. There is no other
way to make one, so whoever has a record needs no further check.

    one = Example(name="Ada", note=None)              # raises RecordError
    answer = record_from(Example, {"name": "Ada"})    # Accepted[Example] | Rejected[SchemaFault]
    one.name                                          # str, for both type checkers

| Way | For | If something is wrong |
|---|---|---|
| `Example(...)` | code; the type checkers see every name and type | `RecordError`, with everything wrong in `.errors` |
| `record_from(Example, given)` | data from outside | `Rejected`, the same faults, no exception |

**The schema judges.** K05 has no rule of its own: required, null, defaults, unknown
names and types are those of K04, by the same code, with the same faults.

| | |
|---|---|
| `one.name` | the value, of the type that was declared |
| `values_of(one)` | all values in the order of the schema, each with `given`: said, or filled in from the default |
| `one == other` | the same class, and equal values; whether a value was given doesn't count |
| a record as a key | possible, as far as its values can be |
| `one.name = ...`, `del one.name`, `one.extra = ...` | `AttributeError`; both type checkers refuse the first and the last, mypy says nothing about `del` |
| `repr(one)` | the names only: a record in a log must not show what it holds |
| changing `given` afterwards | changes nothing |

## Fields from elsewhere

    full = schema_of(Example).extended("hr", schema_of(Grading)).extended("custom", colours)
    answer = record_from(Example, given, full)

| Field | Read by | Type known to the type checkers |
|---|---|---|
| of the record itself | `one.name` | yes |
| of a module | `part_of(one, "hr", Grading).grade` | yes: the module gets its own record |
| made from data | `values_of(one).read("custom.shade", str)` | what the reader says, checked when it runs |

- A schema that isn't that of `Example`, extended, by its name and its fields, is
  refused with `DefinitionError`, also where Python takes a setting for equal, as `1`
  and `True`. In which order it was extended doesn't matter.
- `part_of` refuses with `DefinitionError` when the record has no such source, or when
  its fields are declared otherwise in the class that is asked for.
- `part_of` keeps what was given and what was filled in.

## Outside

Changing a record into a new one, links between records, keeping them, and rights:
each has its own unit. What is protected against whom: [TRUST.md](TRUST.md).

## Accepted when

1. every rule above has a test, and the tests failed before the code was there;
2. both type checkers accept `tests/typing_record.py`, and refuse the wrong examples;
3. every deliberate fault is noticed; every line and branch is tested;
4. the tests of K01 to K04 pass, but for the one that said "comes with K05";
5. it loads alone; no `Any`, no suppression;
6. an independent review within the trust boundary.

## Review

Codex, 30 December 2026, within the trust boundary: **change**. Repaired: a part could
be taken as a class with other types; the schema of another record was accepted if
the fields were the same; equality saw the order in which a schema was extended; and
in K04, a wrong second base of Python gave a `TypeError`. Declined: `Value` and
`Values` are imported from `dotmac_core.values` now, because nothing was released yet.

Accepted on 30 December 2026 at `8b1b583`, together with K01.8 and K04.
