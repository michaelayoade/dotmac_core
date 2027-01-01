# K05 Record

A record holds values that its schema accepted, and never changes. There is no other
way to make one, so whoever has a record needs no further check.

    one = Example(name="Ada", note=None)              # raises RecordError
    answer = record_from(Example, {"name": "Ada"})    # Accepted[Example] | Rejected[SchemaFault]
    one.name                                          # str, for both type checkers

| Way | For | If something is wrong |
|---|---|---|
| `Example(...)` | code; the type checkers see every name and type | `RecordError`, with everything wrong in `.errors` |
| `record_from(Example, given)` | data from outside | `Rejected`, the same faults, no exception but what a mapping of yours raises |

**The schema judges.** K05 has no rule of its own: required, null, defaults, unknown
names and types are those of K04, by the same code, with the same faults; so data that is
no mapping of names is a `WrongType` here too.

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
- Known limit: a record that holds what Python can't hash, such as a choice without a hash,
  has no hash itself, as everywhere in Python. No call of the program hashes a record by
  itself.

## Which class it is

**A class is the same class only if it is that very object.** A metaclass may call two
classes equal; declarations, schemas, kinds and links don't follow it. So that nothing
loses which class it holds, a record, a field, a member, a declaration, a kind and a
`Constraint` are their own copy, by `copy` and `deepcopy`. The limits, for every unit:

- Python may already have lost which class it was before we get it: it remembers
  `Box[A]` and `A | None`, and can hand them out again for a class that is equal to
  `A` and has its hash.
- A data class, such as a kind, is compared by all that it carries, also a part that it
  leaves out of its own `==`, and a `UUID` by its number and `is_safe`. So a schema with
  kinds of its own is another schema where they carry a thing of their own each, a bare
  `object()` for instance.
- A note beside a type (`Annotated`) that is itself a class or a type is compared as the
  type is, and a tuple or list part by part; every other by its class and then by
  Python's own `==`, and what it holds inside isn't judged. So `1`, `True` and `1.0` are
  three notes, while `{"a": 1}` and `{"a": True}` are one, as are `{1}` and `{True}` and two
  values of a data class that Python calls equal. Python also remembers
  `Annotated[int, (1,)]`, and hands it out again for `(True,)`.
- Written types that are nested some hundred deep may end in Python's `RecursionError`.
- Where Python fails before this code runs, as in `Ref[tuple[gone]]`, its error comes out.
- Copying single parts, such as a schema or a tuple of them, may change which object is
  which.
- Python may refuse a copy before it asks us, as of an object whose class has no hash.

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
