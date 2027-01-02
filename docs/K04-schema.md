# K04 Schema

Several fields together are the description of a record. K04 describes, and
judges a set of values by that description. Making a record and holding its
values is K05.

    class Example(Record):
        name: Declared[str] = field(TextField(max_length=100))
        note: Declared[str | None] = field(Nullable(TextField(max_length=100)))
        active: Declared[bool] = field(BooleanField(), default=True)

    schema = schema_of(Example)
    schema.validate({"name": "Ada", "note": None})

It knows no storage, page, right, or business.

## Definition

| Rule | Refused with `DefinitionError` when the class is made |
|---|---|
| a record has at least one field | none |
| every field has its type written beside it, that of the field and nothing wider | `name = field(...)`, `Declared[int]` or `Declared[str | None]` for text |
| only declared fields, and a description of the class | `name: str`, `name = TextField(...)`, methods, other values, slots |
| **`field(...)` is called in the class itself, and used once** | a declaration prepared elsewhere, made by a helper, or used again |
| a name is declared once, and isn't one of Python's own | `name` twice, `__doc__` |
| a default is a value that the field accepts | any other |
| a field, inside `Nullable` too, [can't change](K05.1a-outside-field.md) | anything else |
| a name is ASCII and doesn't start with an underscore | `_name`, `größe` |
| a record is defined in one piece, directly on `Record` | on another record, or with a second base |

A class that is refused has used nothing: its declarations serve another class. A class that
is stopped from outside while it is written, by a signal or a tracing tool, may leave that
one body unusable, and a fork meanwhile may leave it unusable in the child (DEC-058).

The error names the field, or the record if it is about the whole. Two cases Python
refuses before this package is asked, with its own `TypeError`: a second base that
has a metaclass of its own, such as `ABC`, and `order=True`.

- **A prepared field may be reused, a declaration may not:** `field(NAME)` in ten
  records is fine. A type checker only sees whether a value is needed when
  `field(...)` stands there; so nothing else may stand there.
- **The name of a schema may have letters outside ASCII,** unlike that of a field: it is
  kept and compared exactly as given, so two ways of writing the same accent are two
  names, as [K01.1](K01.1-text-field.md) says of text.
- **A finished definition stays as it is.** `Schema`, `Member` and `Declared` can't
  be changed, and neither can the record class: `Example.name = ...` and
  `del Example.name` raise `AttributeError`. Every kind of field is unchangeable
  too. Equal schemas are equal. The members stand in the order in which they were
  written.
- What was written stays in `__annotations__`, where Python and its tools expect it.
  It is a common dictionary. Nothing reads it any more after the class is made, so
  changing it changes no schema.
- `Record` itself has no schema, and stays as it is too.

## Values

`schema.validate(given)` takes names with values, from wherever they come. `given` is
walked once, every name first and then every value, into a dictionary of our own, and
only that is judged; what a mapping of the host raises while it is walked or asked stays
the host's. TRUST.md's first row is about what is given, not about a fault in the
program's own mapping. A text is taken by its letters alone: nothing of its class is asked. Where
Python can't say that `given` is a mapping, it is `WrongType`.

| Given | Answer |
|---|---|
| every value obeys its field | `Accepted(Values(...))`, in the order of the schema |
| a value that its field refuses | `Refused(name, errors)`, with the errors of the field |
| a needed value left out | `Refused(name, (IsMissing(),))` |
| a name that the schema doesn't have | `UnknownField(name)` |
| no mapping, or a key that is no text | `WrongType()`, and nothing else |

Everything wrong is told at once: first the fields in their order, then the
unknown names.

**Missing, null and default stay three different things.** Each accepted value
says whether it was `given`:

| | left out | `None` said | a value said |
|---|---|---|---|
| a field | refused: `IsMissing` | refused: `IsNull` | the value, given |
| `Nullable` | refused: `IsMissing` | `None`, **given** | the value, given |
| with a default | the default, **not given** | refused: `IsNull` | the value, given |
| `Nullable` with a default | the default, **not given** | `None`, **given** | the value, given |

A default is judged by its field each time it is used, like a value that was given.

"May be left out, and is then empty" is `Nullable` with `default=None`.

A default that somebody says themselves is given. So a later change of a record
can leave alone what nobody mentioned, and empty what somebody emptied.

## Looking into a schema

`schema.members` gives for each field, without knowing its kind:

| | |
|---|---|
| `name`, `field` | as written |
| `value_type` | `str`, `int`, `Decimal`, ..., or the enumeration |
| `takes_null` | whether `None` was an answer when the field was declared |
| `required` | whether leaving it out is refused |
| `default` | the default, or `MISSING` if there is none |
| `basic` | the field without `Nullable`; its settings, such as `max_length`, are its constraints |

What a kind says of itself (`value_type`, the written type, `basic`, null) is asked when
the field is declared and kept (DEC-053): what a schema says was asked then;
it differs from what is judged only where the kind's own `validate` doesn't do what the
kind says, by a mistake or because it reads something that changes
([K05.1a](K05.1a-outside-field.md)).
Where equal kinds answered differently, `record_from` and `part_of` tell the two schemas
apart; Python's `==` doesn't.

## Fields from elsewhere

A schema can be extended without touching its declaration. The result is a new
schema; the first one, and its class, stay as they were.

    class Grading(Record):                       # declared by a module
        grade: Declared[str] = field(TextField(max_length=5))

    colours = Schema("Colours", (Member("shade", TextField(max_length=9)),))  # from data

    full = schema_of(Example).extended("hr", schema_of(Grading))
    full = full.extended("custom", colours)
    full.validate({"name": "Ada", "hr.grade": "A1", "custom.shade": "red"})

| | declared in | known to the type checkers | known when the program runs |
|---|---|---|---|
| native field | the record itself | yes | yes |
| field of a module | a typed class of the module | yes, through that class | yes |
| field made from data, such as a customer's own | data | no: it can't be | yes |

**All three take the same road.** The schema doesn't know what a module or a
customer is; it only knows a source.

| Rule | Refused with `DefinitionError` |
|---|---|
| an added field is called by its source and its name: `hr.grade` | |
| a source is used once | a second time |
| a source and a name are ASCII letters, digits and `_`, not starting with a digit or `_` | anything else, a point too |
| what is added is a `Schema` itself | a record class, or what only looks like a schema |
| what is added has no sources of its own | an extended schema |
| a schema has at least one member, each name once | none, a name twice |
| a member is a field that can't change | anything else |

- Because the source is in the name, a field that the record or another module
  gets later never meets one that was added.
- A schema made from data obeys the same rules as a declared one, and is judged
  by the same code: there is no second, weaker road.
- Without the module its field doesn't exist: a value for it is an
  `UnknownField`.
- `member.source` says where a field comes from, `""` for the record itself;
  `schema.part("hr")` gives exactly the members that the module declared.

**Reading a value whose type only shows when the program runs:**
For the classes of our own kinds, `values.read("custom.shade", str)` gives `str | None` to the type checkers. It
raises `TypeError` if the value is of another type, `True` for a number too, and
`KeyError` for an unknown name. Nothing is converted.

Not here: where such definitions are kept, who may make or change them, what
happens to existing records then, and how they look. Which source belongs to
whom, so that nobody poses as a module, is settled by composition (K19).

## What both type checkers must agree on

For each of the eight kinds of K01, plain, `Nullable`, with a default, and both:

| | |
|---|---|
| `Example.name` on the class | `Declared[str]` |
| `one.name` on a record | the type of the value: `str`, `str | None`, `bool`, ... |
| `Example(name=...)` | takes exactly that type, by name only |
| a field left out | refused, except with a default |
| a wrong type, null where it isn't allowed, an unknown name | refused |
| a default of a wrong type | refused |
| `one.name = ...` | refused |
| a written type that is wider or other than that of the field | refused |
| a field without `field(...)` | refused |

The same holds for a kind that this package doesn't know, as long as it stands on
`FieldType`. The type checkers need no list of kinds.

## Not refused by a type checker

Python's types can't say these. They are refused when the class is made or the
values are judged:

- `True` for a whole number and a moment for a day: Python counts them as such;
- unknown or missing names in `Example(**values)`.

## Our own static check

**This is not a guarantee of the type checkers.** Python lets a class say
`name: Declared[str] = PREPARED`, and both type checkers take that for a default:
a forgotten value isn't seen, after one single indirect use. They have no setting
against it. So `tools/declarations.py` reads the source and refuses it:

| Refused | Example |
|---|---|
| anything in a record but `name: Declared[...] = field(...)` | `= PREPARED`, `= helper()`, `= Other.name`, `= field(a) if x else b`, a field inside `if` |
| `field` anywhere else | `PREPARED = field(...)`, `return field(...)`, `make = field` |
| another name for `Record`, `Declared` or `field`, or their whole module | `import ... as`, `Base = Record`, `import dotmac_core.schema` |

`tests/refused/declared_indirectly.py` proves both halves: the type checkers say
nothing about it, and this check refuses exactly the marked lines.

- It is part of `tools/check.py`. **Every package that declares records has to run
  it on its own code;** the guarantee reaches no further than where it runs.
- It reads one file at a time. A name passed on by a third module is not followed.
- In a file that uses ours, `field`, `Record` and `Declared` mean nothing else.
- It doesn't follow a class through a collection, a function or a loop.
- The second line is the program, and it knows no detours: a declaration that
  wasn't made in this very run of the class statement is refused when the class
  is made. What is left to the static check: an expression around a call in the class
  itself, such as `[field(NAME)][0]`, and a `field(...)` inside `if`, a loop or `try`.

## Known limits

- **Which kinds an application allows** is not asked of code: every kind that obeys
  [the rules](K05.1a-outside-field.md) is taken. K05.1c asks it for data.
- Reading or setting a declaration through an object that is no record raises
  `AttributeError`.
- A field named `date` or `field` hides that name for the lines below it in the
  same class. That is Python: choose another name.
- With `from __future__ import annotations` the written type is only text. Then
  only `Declared[...]` is checked when the program runs, and what stands between
  the brackets is for the type checkers.
- Python 3.12 and 3.13. Python 3.14 keeps written types differently.

## Accepted when

1. both type checkers accept `tests/typing_schema.py` and refuse the wrong
   examples, each for its reason;
2. our own check refuses every indirect declaration, and only those;
3. every rule above has a test, and the tests failed before the code was there;
4. every deliberate fault is noticed; every line and branch is tested;
5. all tests of K01.1 to K01.8 pass unchanged;
6. it loads alone; no `Any`, no suppression;
7. an independent review of the three roads, native, contributed and made from
   data: every finding repaired, or declined with a reason.

## Review

Codex, 30 December 2026, on the first version: **change**. Repaired in this one:
a prepared field counted as a default for both type checkers; a written type could
be wider than its field; a changeable field of an unknown kind got in through
`Optional`; what type checkers can't see was not said.

Codex, 30 December 2026, on the factory form, all three roads: **change**. The
roads answered alike in 8,192 combinations, and all of K01 as before in 406,186
comparisons. Repaired: a declaration reused by running the same class statement
again; a name declared twice, or one of Python's own; kinds, sources and names that
only say they are equal; `Declared` as text without brackets; a field called `field` that our own check refused.

A third look at the repairs led to: `__slots__` refused as a name like the others,
and `Record` closed for good once Python has finished it. A protected
`__annotations__` was taken back: `inspect.get_annotations` no longer worked.

The last look closed every finding and named one more, of low weight, repaired as
proposed: a declaration put under one of Python's own names with `locals()`.
That one condition, with its test, came after the review.

With K01.8 reopened on the same day, one more was found and repaired: an omitted
value took the default without asking the field again.

Declined: a name that is declared, and written again below without a value,
is refused by our own check only; it changes nothing. Relative imports in our own
check: they reach this package only from inside it, where `tools/architecture.py`
refuses every one of them. Types with brackets came with K05.1b.

## Reopened: D-133 (2 January 2027)

An honest mapping with a key that can't be hashed, and an input that raises when it is asked what it is, got an exception
instead of `WrongType`. The expected answers were written first, by somebody else
([table](kernel-plan/evidence/D-133-table.md)), and the four open choices are decided in
[DEC-067](engineering/DECISIONS.md). This section says what was done; it doesn't say that the row is accepted again.

**Test impact, written before the code.** New: `tests/units/test_outside_input.py`, one case for each row of the table, and
its line in `test_calls_inside.py`. No expectation of an earlier test is expected to change: the cases of `test_record.py`
hold mappings with plain names, their errors and "looked at once" stay. The changed code, `_copied` and `_is_mapping` of
`schema.py` and `is_data` of `same.py` with `problems`, stands under `record_from` (K05), the records of K06a to K08b, K15a
and the tool of K05.1c: their unit tests are the check. Not covered by a case: E5 (a dictionary that grows while it is
read), which the table leaves open, and G10 (a class that lies), which has no promise.

**Red before the repair:** 40 cases on 3.12.15 and 39 on 3.13.16, and they are the rows that the table says differ today:
K1 to K3 (the list), K5, K7, K9 to K12, K14, K15, K17, K18, G1, G4, G5 (3.12 only), G6 to G8, R1 where a key is no text,
P1, P2, and the plain text of an unknown name (section 5). The other cases held before. Cases for `KeyboardInterrupt`,
`SystemExit` and `GeneratorExit` came after the repair and hold on both.

**The repair,** in `schema.py`: the question whether something is a mapping is asked under `Caught`; the names are walked
once, all judged before any value is asked, and kept as plain text. No new name, no new fault type.

**A limit near the recursion limit** (DEC-067, C): there an honest mapping may get `WrongType` where `RecursionError`
came out before.

**Planted** in the repaired program, each alone, judged by `tools/faults.py` over all unit tests: the table's eight and
fourteen more, also those of `same.py` and `conformance.py`: 22 of 22 noticed by an assertion, on each version; after
the review, with six more for what it found, each another mistake: 28 of 28 on each version;
with twelve more, for D-135 and for the words "by its letters alone" (a text whose every special method raises): 40 of
40 on each; with 31 more, one for each side of each sentence about what raises: 71 of 71 on each.

**The sentences about what raises** are held in `tests/units/test_every_exception.py`, each asked of every built-in
exception: this page's on a mapping and on a text taken by its letters alone, and K05.1c's on what is a refusal, what
gives a line and what comes out.
**Known faults** of the three modules, from their D-094 papers: 52 of 52 noticed on each version. 22 more rows, which
the script could not replay, were planted by hand in today's form by the reviewer: 24 of 24 noticed on both versions.
**Generated faults** of the three modules, one at a time, on 3.12.15: 466 of 466 noticed (schema 290, same 58,
conformance 118; the last two again on `7c49378`, `schema.py` unchanged since).

**Time,** best of seven, one computer, `Schema.validate`, before and after: a record of 2 fields 5.7 to 5.8 and 6.0
microseconds on 3.12, 5.3 and 5.5 on 3.13; of 100 fields 247 to 250 and 249, 229 and 230 to 231. About 0.2 microseconds
a call, which is the guard.

**Start page:** D-129's words are in; printed as [0.1.md](releases/0.1.md) says, four pages on A4 and on Letter, before
and after (the page rendered by python-markdown, not by the release tool).

Kept outside the repository: `planted.py`, SHA-256 `0fe96af527524b0249f00dd01b2f8c256390d21638ffc79846ab4264f50f5225`, which reads `every_plants.py`,
`e24db6c96b615614722cc8ae91910aa268498e6917ded7f78ed85abbf5be47de`; `known.py`, `a2ee147251dd9743e0bea7c1beba0126b3aa6ca2d56c88a0b2facd40b09fa26a`; `generated.py`,
`fdf14f3c3d672270fd5f569e87f3a2ea95408bc9616daccfc1663d0c6056d40f`; `timing.py`, `2dd28dcfe3d317d1d55baf5a310440f15521f1b8c23e4b6f6f2baae83c2f2095`.

**On GitHub:** run 53231987535 on `1c46533` was green and counted (GitHub's merge `840e9b6`; 2,074 of 2,074 per version,
29 of 29 controls, 14 checks, closest to the limit 0.58). A later head needs its own.

Not done here: the generated faults in full.

**The 14 checks without faults,** on 3.12.15 and then on 3.13.16, with `test_every_exception.py` in: all pass,
100% coverage; 5331 and 5345 unit tests.

### Decision after D-133

**Accepted again on 2 January 2027, with the merge of pull request 13 to `main` (`38c6dd5`),** base `233ab89`, candidate
`8608001`. It stands on run [53247919363](https://github.com/michaelayoade/dotmac_core/actions/runs/53247919363)
on `8608001`, as GitHub's merge `c9ddaa1` (the same tree): green and counted by the coordinator, 2,075 of 2,075
deliberate faults on each version, 29 of 29 controls, 14 checks, closest to the limit 0.57.

**Built** by a Claude Sonnet builder. **Review** of exactly `8608001`, by an independent reviewer: D-133 may be accepted once that run is green and counted.
The final reviewer of Core 0.1 asked the repaired source (`1c46533`; `schema.py` hasn't changed since) 6,356 hostile
questions on each version: always a typed answer, except what the mapping itself raises.

**Rows that stand on it** (K05, K05.1a, K05.1b, K06a, K06b, K06c, K07a, K08a) were judged one by one by the reviewer: no
promise, answer or assumption of theirs changes. **Prevention of D-130:** every new catch was watched during all unit
tests; no older test rests on an exception that it now swallows.

How [TRUST.md](TRUST.md)'s first row is read here is the coordinator's reading, which the owner has been told and hasn't
confirmed ([DEC-067](engineering/DECISIONS.md)).
