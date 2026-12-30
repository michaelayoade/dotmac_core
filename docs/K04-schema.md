# K04 Schema

Several fields together are the description of a record. K04 describes, and
judges a set of values by that description. Making a record and holding its
values is K05.

    class Example(Record):
        name: TextField = TextField(max_length=100)
        note: Optional[str, TextFault] = Optional(TextField(max_length=100))
        active: WithDefault[bool, BooleanFault] = WithDefault(BooleanField(), default=True)

    schema = schema_of(Example)
    schema.validate({"name": "Ada"})    # Accepted[Values] | Rejected[SchemaFault]

It knows no storage, page, right, or business.

## Definition

| Rule | Refused with `DefinitionError` when the class is made |
|---|---|
| a record has at least one field | none |
| every field has its type written beside it | `name = TextField(...)` |
| every written type has a field | `name: str`, `name: str = "a"` |
| the written type is that of the field | `name: IntegerField = TextField(...)` |
| only fields, and a description of the class | methods, other values, slots |
| a field is one of the known kinds: the eight of K01, `Optional`, `WithDefault` | anything else |
| a name doesn't start with an underscore | `_name` |
| a record is defined in one piece, directly on `Record` | on another record, or with a second base |

The error names the field, or the record if it is about the whole.

- **A finished definition stays as it is.** `Schema` and `Member` can't be
  changed, and neither can the record class: `Example.name = ...` and
  `del Example.name` raise `AttributeError`. Equal schemas are equal. The members
  stand in the order in which they were written.
- The written type is compared by kind when the program runs. What stands
  between the brackets is for the type checkers.
- `Record` itself has no schema.
- One field may be used in several places: it remembers no name or record.

## Values

`schema.validate(given)` takes names with values, from wherever they come.

| Given | Answer |
|---|---|
| every value obeys its field | `Accepted(Values(...))`, in the order of the schema |
| a value that its field refuses | `Refused(name, errors)`, with the errors of the field |
| a needed value left out | `Refused(name, (IsMissing(),))` |
| a name that the schema doesn't have | `UnknownField(name)` |

Everything wrong is told at once: first the fields in their order, then the
unknown names.

**Missing, null and default stay three different things.** Each accepted value
says whether it was `given`:

| | left out | `None` said | a value said |
|---|---|---|---|
| a field | refused: `IsMissing` | refused: `IsNull` | the value, given |
| `Optional` | `None`, **not given** | `None`, **given** | the value, given |
| `WithDefault` | the default, **not given** | refused: `IsNull` | the value, given |
| both | the default, **not given** | `None`, **given** | the value, given |

A default that somebody says themselves is given. So a later change of a record
can leave alone what nobody mentioned, and empty what somebody emptied.

## Looking into a schema

`schema.members` gives for each field, without knowing its kind:

| | |
|---|---|
| `name`, `field` | as written |
| `value_type` | `str`, `int`, `Decimal`, ..., or the enumeration |
| `takes_null` | whether `None` is an answer |
| `required` | whether leaving it out is refused |
| `default` | the default, or `MISSING` if there is none |
| `basic` | the field without `Optional` and `WithDefault`; its settings, such as `max_length`, are its constraints |

## What both type checkers must agree on

For each of the eight kinds of K01, plain, in `Optional`, in `WithDefault`, and
in `WithDefault(Optional(...))`:

| | |
|---|---|
| `Example.name` on the class | the field itself, with its own type |
| `one.name` on a record | the type of the value: `str`, `str | None`, `bool`, ... |
| `Example(name=...)` | takes exactly that type, by name only |
| a field left out | refused, except with a default |
| a wrong type, an unknown name | refused |
| `one.name = ...` | refused |
| a written type that is not that of the field | refused |

An optional value must be said, `note=None`: only a default may be left out.

## What a field gained for this

Every field now says which type its value has, `value_type`, and what it is
without the parts around it, `basic`. Its rules, answers and equality are those
of K01. Read or set through an object, a
field raises `AttributeError`, because no record holds values before K05; so does
making a record, with `TypeError`. The type checkers already know how a record
will be made: that proves the design, and is not K05.

## Known limits

- The type checkers must be given the list of known kinds. A kind that is not on
  it is refused, not half understood. How an application adds one of its own is
  open, and has to be settled before K06.
- The written type of an optional value names its faults too:
  `Optional[str, TextFault]`. Python 3.12 can't derive that.

- A field named `date` hides the type `date` for the lines below it in the same
  class. That is Python; choose another name, or import the type under one.
- With `from __future__ import annotations` the written type is only text. It is
  compared by name, so a kind imported under another name is refused.
- Python 3.12 and 3.13. Python 3.14 keeps written types differently.

## Accepted when

1. both type checkers accept `tests/typing_schema.py` and refuse the wrong
   examples, each for its reason;
2. every rule above has a test, and the tests failed before the code was there;
3. every deliberate fault is noticed; every line and branch is tested;
4. all tests of K01 pass unchanged;
5. it loads alone; no `Any`, no suppression;
6. an independent review: every finding repaired, or declined with a reason.
