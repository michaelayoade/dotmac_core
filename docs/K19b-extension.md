# K19b Extension

A module can add fields to a DocType of another one, and so can data, such as a
customer's own field. The base knows nothing of it, and only this one application has it.

    MEASURE = Module(name="measure", version=1, needs=(Needs(module="sample", versions=(1,)),),
                     adds=(Adds("sample.node", Size),))
    SHADE = Custom("custom", "sample.node", Schema("Shade", (Member("shade", TEXT, default=None),)))

    ONE = Assembly((SAMPLE, MEASURE), enabled=frozenset({"sample", "measure"}), custom=(SHADE,))
    TWO = Assembly((SAMPLE,), enabled=frozenset({"sample"}))

    full = ONE.registry.of(Node)           # name, parent, measure.high, custom.shade
    TWO.registry.of(Node)                  # name, parent; and so is NODE itself
    answer = record_from(full.record, given, full.schema)
    part_of(answer.value, "measure", Size).high       # int, once it is Accepted

Nothing new is needed to do it: this is `extended` of K04, `record_from` and `part_of` of
K05. This row says who may, and in which order.

## Signatures

Added to `src/dotmac_core/module.py` and `assembly.py`:

    class Adds:                          # final, frozen, slots
        target: str                      # the key of a DocType of another module
        part: type[Record]

    class Custom:                        # final, frozen, slots
        source: str
        target: str
        part: Schema

    class Module:   ...  adds: tuple[Adds, ...] = ()
    class Assembly: ...  custom: tuple[Custom, ...] = ()      # after enabled

| Rule | Otherwise `DefinitionError` |
|---|---|
| **a module can't say a source:** it is always its own name | there is nothing to say |
| data doesn't take the name of an installed module as its source, on or off | `measure: must not be a source of data and a module` |
| a module adds to a DocType once; so does a source of data | `measure: must add to sample.node once` |
| it adds to somebody else's DocType, of a module that it needs | `measure: must need other to add to other.node` |
| a link, in its DocTypes and in what it adds, points to itself or to a module that it needs | `measure.point.node: must need sample` |
| the DocType is there, if its module is enabled | `measure: must have sample.node to add to` |
| **what is added may be left out**: each field has a default | `measure.high: must have a default` |
| `part` is a record with fields, or a schema without sources | `measure: must add a record with fields`; K04's message |

- **A new DocType with the same key, revision and record**, and the extended schema, goes in
  the registry. The base, its class and its schema stay as they are, so nothing can leak
  into another application.
- The order: the modules in `Assembly.order`, then data by the name of its source. So
  the schema is the same however everything was given.
- A module that is off adds nothing. Adding to an optional module that is absent or off
  adds nothing either; the same holds for data and an installed module that is off.
- If data took a name before the module came, installing the module is refused, and both
  are named. A stored value never changes its owner silently.
- Why a default: the base makes records without knowing the addition. A needed field
  from outside would break it, and one module would switch off another.

## Depends on

K19a, K04, K05. It opens the two files of K19a, so it comes after it, not beside it.

## For the type checkers

Tried with both, strict, and run: the example above. mypy wants
`TEXT = Nullable(TextField(max_length=8))` on a line of its own before it goes in a
`Member`.

## Outside

- Which kinds data may choose: `Kinds` (K05.1c); by then `part` is a schema.
- What Python code imports: each package checks that for itself, as ours does.
- Values of a module that was switched off (K09, K19c).
- **Rights:** a field that was added is hidden until K13b says otherwise; `Member.source`
  says whose it is.

## Tests

`tests/units/test_extension.py`, additions to `tests/typing_assembly.py`,
`tests/refused/extension_wrong.py`

| Must succeed | |
|---|---|
| E1 | the example: exact keys in both applications, and `NODE` and `schema_of(Node)` as before |
| E2 | two modules and two sources of data in every order: equal schemas |
| E3 | the same name of a field from two sources |
| E4 | an added link: in the graph of the one application only |
| E5 | the module off: its value is an `UnknownField`; the base goes on |
| E6 | an optional target: absent, off, on |
| E7 | the base makes a record without a word about the addition, and it is accepted |
| E8 | both applications used in turn, with one record each |

| Must refuse | |
|---|---|
| R1 | data with the source `measure`, while it is on and while it is off |
| R2 | adding twice to one DocType, by a module and by data |
| R3 | adding to one's own DocType, to a module that isn't needed, to an unknown key |
| R4 | a link to a module that isn't needed though it is there, in a DocType and in an addition |
| R5 | an added field without a default, plain and `Nullable` |
| R6 | a part that is `Record`, a dictionary, or a schema with sources |
| R7 | after each refusal both earlier applications answer as before |
| R8 | both type checkers: a DocType as `target` or `part`, a record as the part of `Custom` |

## Accepted when

The row K19b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
