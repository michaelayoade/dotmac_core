# K06c Description

Everything that has to know what a DocType holds, such as storage, a form or a list,
reads it in one place. There is no second list that could say something else.

    about = Description(NODE)

    about.fields                      # the members of its schema: what may be said
    about.beside                      # id and version: what only the application says
    constraints_of(about.fields[0])   # (Constraint("max_length", 20), Constraint("min_length", 1))

## Signatures

`src/dotmac_core/description.py`

    class Constraint:             # final, frozen, slots
        name: str
        value: object

    def constraints_of(member: Member) -> tuple[Constraint, ...]: ...

    class Description:            # final, frozen, slots
        doctype: AnyDocType
        @property
        def fields(self) -> tuple[Member, ...]: ...
        @property
        def beside(self) -> tuple[Member, ...]: ...

A `Member` (K04) is the description of a field already. Nothing of it is copied:

| Asked | Read from |
|---|---|
| name, and name in the whole schema | `name`, `key` |
| who added it | `source`, `""` for the record itself |
| type | `written_type`, `value_type`, both without `\| None`: `takes_null` says that |
| required, may be null, default | `required`, `takes_null`, `default` |
| length, range, digits, choices | `constraints_of(member)` |
| key and revision of the DocType | `about.doctype` |
| identity and version | `about.beside`, the members of `BESIDE` (K06b), of the same class |

- `constraints_of` gives the settings of the field without `Nullable`, in the order of
  its class. A kind is a frozen data class (K05.1a), so a kind from outside answers
  in the same way, and no kind is named here. A setting with an underscore isn't given.
  A limit that nobody set is there too, as `None` or as the end of its range.
- `fields` and `beside` stay apart, and an added field may be `hr.version`.
- A record may have a field called `id`. Only `tenant` and `version` are kept free. Such
  a field is an ordinary value of the program; which record it is, is said by the Ref
  alone, and one is never read for the other. It stands once in `fields` (the program's
  own) and once in `beside` (the identity), and the two may differ in kind.
- **Nothing can be said to a description.** It takes a DocType and no more; all else
  is read when it is asked for. So what a description says was asked when the field was
  declared; it differs from what is judged only where the kind's own `validate` doesn't
  do what the kind says, by a mistake or because it reads something that changes
  ([K05.1a](K05.1a-outside-field.md)).

| Rule | Otherwise `DefinitionError` |
|---|---|
| it is made of a `DocType` | `doctype: must be a DocType` |
| the value of a `Constraint` can't change, as `cannot_change` says | `max_length: must have a value that can't change` |
| the name of a `Constraint` is a name, as text | `7: must be a name` |
| `constraints_of` takes a `Member` | `member: must be a Member` |

The name of a `Constraint` may have letters outside ASCII: it is kept and compared exactly
as given, so two ways of writing the same accent are two names, as
[K01.1](K01.1-text-field.md) says of text.

**Equal and shown.** Two constraints are equal when they have the same name and
`is_same` finds their values the same: 1 isn't `True`, and `Decimal("1.0")` isn't
`Decimal("1.00")`. Descriptions are equal when their DocTypes are.

`repr` of a description shows the key and the revision, and **no default**: one made
from data may be a company's own. `repr` of a constraint shows the name only, since
Python can't show every value. A `Member` shows itself as K04 made it.

Making a description and reading it asks no kind and does no I/O.

An extension only adds: among `Description(full).fields`, those without a source are exactly
those of `Description(NODE).fields`, in the same order, and `Schema.extended` puts the added
ones after them. A changed field needs a changed record, and K06a refuses that schema for
the old one.

## For the type checkers

Tried with both, strict: the signatures, and settings read through `getattr` with a
`dict[str, object]` as in `unchangeable.py`. `dataclasses.fields` itself gives an `Any`.

## Depends on

K06b (`BESIDE`, `check_doctype`), K06a, K05.1a (`cannot_change`), K04.

## Outside

- Labels, help and order on a page: they belong to who draws it.
- **Rights:** which of `fields` somebody sees is a selection made by K13b.
- Comparing two revisions, and what an upgrade does (K09b, K09d).

## Tests

`tests/units/test_description.py`, `tests/units/test_description_first_use.py`,
`tests/typing_description.py`, `tests/refused/description_wrong.py`

| Must succeed | |
|---|---|
| D1 | plain, `Nullable`, default, both: `required`, `takes_null` and `default` for each |
| D2 | constraints of all eight kinds of K01, exact; none for a boolean and a UUID |
| D3 | a kind from outside with one setting, and the same inside `Nullable` |
| D4 | a field of a module and one made from data: `source`, `key`, constraints |
| D5 | `beside` is `id`, `version`; both required, not null, and the same objects as in `BESIDE` |
| D6 | a record with a field `id` of text: once in `fields`, as text, and once in `beside`, as a UUID |
| D7 | what the description says is what happens: for each line, leaving it out and null get the answer it foretells |
| D8 | the lines of `Description(full)` without a source are those of `NODE`, by `is_same` and in the same order, wherever others stand; those of `NODE` stay as they were |

| Must refuse | |
|---|---|
| R1 | a record class, a schema, text and `None` instead of a DocType |
| R1a | `Constraint("limit", [])`, and a tuple with a list inside |
| R2 | a change of a description, a constraint or a member: `assert_fixed` |
| R3 | a schema with another type or length for an own field: K06a's message |
| R4 | both type checkers: `Description(Node)`, a second argument, setting `fields`, a constraint's value used as a number |

## Test impact

- New: `tests/units/test_description.py`, `tests/typing_description.py`,
  `tests/refused/description_wrong.py`.
- Existing tests keep their expectations. No accepted module changes.
- Gates: one module in `tools/architecture.py`, one file in `TYPED`. Nothing is weakened.

## Accepted when

The row K06c of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
