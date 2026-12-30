# K04 Schema

Several fields together are the description of a record. K04 describes; making a
record and holding its values is K05.

    class Example(Record):
        name: TextField = TextField(max_length=100)
        note: Optional[str, TextFault] = Optional(TextField(max_length=100))
        active: WithDefault[bool, BooleanFault] = WithDefault(BooleanField(), default=True)

    schema_of(Example)
    # Schema(name="Example", members=(Member(name="name", field=TextField(...)), ...))

It knows no storage, page, right, or business.

## Definition

| Rule | Refused with `DefinitionError` when the class is made |
|---|---|
| a record has at least one field | none |
| every field has its type written beside it | `name = TextField(...)` |
| every written type has a field | `name: str`, `name: str = "a"` |
| only fields, and a description of the class | methods, other values, slots |
| a field is one of the known kinds: the eight of K01, `Optional`, `WithDefault` | anything else |
| a name doesn't start with an underscore | `_name` |
| a record is defined in one piece, directly on `Record` | on another record, or with a second base |

The error names the field, or the record if it is about the whole.

- `Schema` and `Member` can't be changed after they are made; equal ones are
  equal. The members stand in the order in which they were written.
- `Record` itself has no schema.
- One field may be used in several places: it remembers no name or record.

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

Every field now says which type its value has when it stands in a record. Its
rules, answers and equality are those of K01. Read or set through an object, a
field raises `AttributeError`, because no record holds values before K05; so does
making a record, with `TypeError`.

## Known limits

- The type checkers must be given the list of known kinds. A kind that is not on
  it is refused, not half understood. How an application adds one of its own is
  open, and has to be settled before K06.
- The written type of an optional value names its faults too:
  `Optional[str, TextFault]`. Python 3.12 can't derive that.

## Accepted when

1. both type checkers accept `tests/typing_schema.py` and refuse the wrong
   examples, each for its reason;
2. every rule above has a test, and the tests failed before the code was there;
3. every deliberate fault is noticed; every line and branch is tested;
4. all tests of K01 pass unchanged;
5. it loads alone; no `Any`, no suppression;
6. an independent review: every finding repaired, or declined with a reason.
