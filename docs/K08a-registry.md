# K08a Registry

The DocTypes of one application, to be found by their key or by their class. It is a
value that somebody makes and passes on: there is no global one, and nothing puts
itself in it.

    HERE = Registry((NODE, ITEM))

    HERE.of(Node)               # DocType[Node], for both type checkers
    HERE.find("sample.node")    # Accepted[DocType[Record]] | Rejected[UnknownDocType]
    HERE.doctypes                  # in the order of their keys

## Signatures

`src/dotmac_core/registry.py`

    class UnknownDocType:         # final, frozen, slots
        key: str                  # "" if it wasn't text

    class Registry:               # final, frozen, slots
        doctypes: tuple[DocType[Record], ...]
        def of[R: Record](self, record: type[R]) -> DocType[R]: ...
        def find(self, key: object) -> Accepted[DocType[Record]] | Rejected[UnknownDocType]: ...

| Rule | Otherwise `DefinitionError` |
|---|---|
| it is made of a tuple of DocTypes, which may be empty | `doctypes: must be a tuple of DocTypes` |
| a key is there once, whatever its revision | `sample.node: must be there once` |
| a class has one key | `Node: must have one key, not other.node and sample.node` |
| `of`: the class is there | `Node: must be in the registry` |

- `of` is for code: asking for a class that isn't there is a mistake of the program.
  `find` is for a key from outside, so an unknown one is an answer, never an exception.
- The order in which DocTypes are given changes nothing: not the order in `doctypes`,
  nor equality, nor which message comes first (the lowest key).
- There is no adding, removing or freezing. Another composition is another registry,
  and two of them can hold the same DocType, or another one under the same key.

## For the type checkers

Tried with both, strict: a tuple of several DocTypes, `of` through a `TypeGuard` on the
class, and `find`. For mypy the sorted tuple has to come from a function with a
written type before it is put in its place.

## Depends on

K06a, and `check_doctype` of K06b. Shares no file with K07a or K15a.

## Outside

- Whether links find their target (K08b).
- **Two modules with one name.** A registry sees keys and no modules, and two DocTypes of
  one owner are right. Whose a key is, and that an owner is there once, is K19a's.
- **Rights and tenants:** a registry says what there is, not who may use it. K13a asks it
  whether a DocType exists; a refusal for lack of rights is made there.

## Tests

`tests/units/test_registry.py`, `tests/typing_registry.py`,
`tests/refused/registry_wrong.py`

| Must succeed | |
|---|---|
| G1 | by class and by key: the same DocType object |
| G2 | every order of three DocTypes: equal registries, the same `doctypes` |
| G3 | an empty one; `find` answers there too |
| G4 | a DocType with an extended schema is given with that schema |
| G5 | two registries with another DocType under one key know nothing of each other |
| G6 | `assert_fixed` for both classes |

| Must refuse | |
|---|---|
| R1 | one key twice: the same DocType, another class, another revision |
| R2 | one class under two keys; the same message in either order |
| R3 | a list, a class, text and `None`, also inside the tuple |
| R4 | `of` a record that isn't there, and one with the same name and fields |
| R5 | `find`: an unknown key, `""`, `None`, a number, a list: `UnknownDocType`, no exception |
| R6 | both type checkers: `of(int)`, `of(Node)` as a `DocType[Item]`, `find(...)` used without asking, a change of `doctypes` |

## Accepted when

The row K08a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
