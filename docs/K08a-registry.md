# K08a Registry

The DocTypes of one application, by owner, to be found by their key or by their class. It
is a value that somebody makes and passes on: there is no global one, and nothing puts
itself in it.

    HERE = Registry((Owner("sample", (NODE, ITEM)), Owner("measure", (POINT,))))

    HERE[Node].doctype          # DocType[Node], for both type checkers
    HERE.find("sample.node")    # Accepted[AnyDocType] | Rejected[UnknownDocType]
    HERE.doctypes               # all of them, in the order of their keys

## Signatures

`src/dotmac_core/registry.py`

    class UnknownDocType:         # final, frozen, slots
        key: str                  # "" if it wasn't text

    class Owner:                  # final, frozen, slots
        name: str                 # what stands before the point in its keys
        doctypes: tuple[AnyDocType, ...] = ()

    class Registry:               # final, frozen, slots
        owners: tuple[Owner, ...]            # kept in the order of their names
        @property
        def doctypes(self) -> tuple[AnyDocType, ...]: ...   # read from the owners, not stored
        def __getitem__[R: Record](self, record: type[R]) -> Defined[R]: ...
        def find(self, key: object) -> Accepted[AnyDocType] | Rejected[UnknownDocType]: ...

| Rule | Otherwise `DefinitionError` |
|---|---|
| it is made of a tuple of owners, which may be empty | `owners: must be a tuple of owners` |
| **an owner is there once** | `sample: must be an owner once` |
| an owner has a name (any that K04 allows, a Python keyword too) and a tuple of DocTypes | `a b: must be ASCII letters, digits and _, starting with a letter`; `sample: must have a tuple of DocTypes` |
| a DocType stands with the owner in its key | `measure: must not own sample.node` |
| a key is there once, whatever its revision | `sample.node: must be there once` |
| a class has one key, whatever its revision or extension | `Node: must have one key, not other.node and sample.node` |
| `HERE[...]`: the class is there | `Node: must be in the registry` |

- What stands in `HERE[...]` and is no class is named as every refused value is: a text as
  itself, `None` or a whole number as written, anything else by its class. `HERE[1.5]`
  gives `float: must be in the registry`.
- `HERE[Node]` is for code: asking for a class that isn't there is a mistake of the program.
  `find` is for a key from outside, so an unknown one is an answer, never an exception.
- The order in which owners and DocTypes are given changes nothing: not `doctypes`, nor
  equality, nor which message comes first (the lowest name, then the lowest key).
- A fact that follows from others isn't stored a second time: `owners` is the only part of
  a registry, so only it is compared and hashed.
- An owner may have no DocTypes. Then it is known that it is there, which K08b needs.
- There is no adding, removing or freezing. Another composition is another registry,
  and two of them can hold the same DocType, or another one under the same key.
- A DocType is compared as K06a says, by `is_same`. A class is looked for by identity.
- Nothing is asked of a kind, and nothing is read. `repr` shows names and keys, no schema:
  that would show the defaults.

## What it must never do

Each line is an effect, held by a test of the row ([which](kernel-plan/evidence/D-094-registry.md));
`!!` is the message of the `DefinitionError`. Text or a tuple of a class of one's own doesn't
count as one: `find` answers with `""`, `Owner` and `Registry` refuse it. An `Owner` refuses only
its name and what is no tuple of DocTypes; the rest is judged by the `Registry`. The order is
Python's own for text, by code points: `B` before `a`, `a10` before `a2`, no language, no numbers.

| | Never | Example |
|---|---|---|
| 1 | `find` trims, changes case, completes or judges a text; the answer keeps it as asked | `" sample.node"`, `"Sample.node"`, `"node"`, `"sample"` are unknown |
| 2 | `find` asks what isn't text for its text, hash or equality, or raises | `find([])` gives `UnknownDocType("")` |
| 3 | an `Owner` keeps or counts the order given, for keys that are there once; a doubled key is refused by the `Registry`, in either order, with the same words | `(NODE, ITEM)` equals `(ITEM, NODE)` |
| 4 | a kind is called, or a default judged again, after `define` (K06a) | a `validate` that counts stays at 0 |
| 5 | a registry knows what it wasn't given (CP06) | a new `Registry(())` doesn't find `sample.node` |
| 6 | `owners` or `doctypes` leave anything out, or an empty one is refused | `Registry(()).doctypes` is `()` |
| 7 | `HERE[...]` asks a class for more than which it is (K05) | a class alike in name and fields !! `Node: must be in the registry` |
| 8 | equality or hash leave out a part of an owner, or follow from the order or what was asked; a registry is without a hash | without an empty owner, with revision 7, or with `1.0` for `1.00`: unequal |
| 9 | `repr` shows a schema or a default | `"secret"` is not in it |
| 10 | an owner's name of K04 is reserved | `Owner("class")`, `Owner("version")`, key `class.tenant` |
| 11 | two classes are one because they look alike | both under their own keys are accepted |
| 12 | one class has two keys, whatever revision or extension | !! `Node: must have one key, not other.node and sample.node` |
| 13 | what is twice there is merged, or one revision chosen | `(NODE, NODE)` !! `sample.node: must be there once`; revision 7 alone is made |
| 14 | another container or part is converted | a `Defined` !! `sample: must have a tuple of DocTypes` |
| 15 | an owner owns what only begins with its name, or differs in case | !! `sample: must not own Sample.node` |
| 16 | a key, a class and a position stand for each other | `find(Node)` is unknown; `HERE[0]` !! `0: must be in the registry` |
| 17 | a wrong owner counts as a doubled DocType, or the first given is told | !! `zz: must not own sample.node`; with `aa` twice, `aa` first |
| 18 | a copy stands behind `HERE[...]` or `find` | `HERE[Node].doctype is NODE` |
| 19 | a link's target is asked for (K08b) | a link to `other.gone` is accepted |
| 20 | the source of an added field is asked for (K19b) | a source `hr` without an owner `hr` is accepted |
| 21 | modules (K19a) or rights (K13a) are asked, or "not allowed" answered (CP06) | `find` needs no actor, tenant or module |

## For the type checkers

Tried with both, strict, on K06b as built (`c295b2e`): owners with DocTypes of several
records, also made inside the call, and the look-up through a `TypeGuard[DocType[R]]` on
the class, without a cast or an `Any`.

**The look-up is `HERE[Node].doctype`.** `HERE[Node]` gives a `Defined[Node]`, as `define`
does, and the kind is read from it in a second step (D-041). Where the code around a call
asks for `Record`, as `list[Record].extend` does, mypy read the class that stood between the
brackets as `Record`, and a wrong record passed; behind `.doctype` that can't happen, and
both checkers refuse `batch(HERE[Item].doctype, Node(...))` there too. Don't pass the
`Defined` on: read `.doctype`. It stays between square brackets: with `HERE.of(Item)`
Pyright took `save(HERE.of(Item), Node())` for a kind of `Item | Node`, as in D-021.
`Ref(HERE[Item].doctype, id)` where a `Ref[Node]` belongs is refused by both too.
**Limit,** close to the one of K06a: mypy accepts a wide type that the author writes at the
look-up itself, `wide: Defined[Record] = HERE[Item]`; Pyright refuses. What is then done
with `wide.doctype` is judged by the core when it runs.

From a key to a `Ref`: `HERE[found.record].doctype` is a `DocType[Record]`, and says
honestly that the record shows only when the program runs.

## Depends on

K06a (`DocType`, `AnyDocType`, `Defined`), `check_doctype` of K06b, `shown` of `fields.py`. Shares no
file with K07a or K15a.

## Outside

- Whether links find their target (K08b). What else a module brings (K19a).
- **Rights and tenants:** a registry says what there is, not who may use it. K13a asks it
  whether a DocType exists; a refusal for lack of rights is made there.

## Tests

`tests/units/test_registry.py`, `tests/typing_registry.py`,
`tests/refused/registry_wrong.py`

| Must succeed | |
|---|---|
| G1 | by class and by key: the same DocType object |
| G2 | every order of two owners and three DocTypes: equal registries, the same `doctypes` |
| G3 | an empty one, and an owner without DocTypes; `find` answers there too |
| G4 | a DocType with an extended schema is given with that schema |
| G5 | two registries with another DocType under one key know nothing of each other |
| G6 | equal when made of DocTypes made apart; not with a default `1.0` for `1.00` |
| G7 | a kind that counts its calls: none by making, `HERE[...]` or `find` |
| G8 | `assert_fixed` for all three; `repr` doesn't hold the default `"secret"` |

| Must refuse | |
|---|---|
| R1 | one owner twice: with the same, with other and with no DocTypes |
| R2 | one key twice: the same DocType, another class, another revision |
| R3 | a DocType with another owner; one class under two keys; the same message in either order |
| R4 | a list, a class, text and `None`, also inside a tuple; bare DocTypes instead of owners |
| R5 | `HERE[...]`: a record that isn't there, one with the same name and fields, `Record`, `int`, `0` |
| R6 | `find`: an unknown key, `""`, `None`, a number of 5000 digits, a list, a class of text of one's own, a reference to something gone: `UnknownDocType`, no exception |
| R7 | an owner's name, a DocType and a class that can't be shown or are gone: `DefinitionError` |
| R8 | adding, removing or replacing afterwards |
| R9 | both type checkers: `HERE[int]`, `HERE[Node].doctype` as a `DocType[Item]`, `save(HERE[Item].doctype, Node())` and `load(HERE[Item].doctype, Ref(HERE[Node].doctype, id))` with all made in the call, `find(...)` used without asking, `Registry((NODE,))`, a change of `doctypes` |

## Small world

`tests/units/test_world_registry.py` (DEC-023, D-094). No expected answer is made with a class or function of the program.

- **Items:** three owners `aa`, `mm` and `zz` with the DocTypes `.a`, `.b` and `.c`,
  each of a class of its own, and empty owners first, between and last.
- **Faults:** at each of the nine places a key of another owner, the same key again with
  the same DocType, another revision or another class; the class of each place at each
  other place; every owner twice; one fault in each of two owners; in one owner every
  pair of these faults that touches other places, and a key doubled both as it is and in
  another revision.
- **Expected:** all faults of a composition are listed with their owner and key, and the
  lowest is taken; at one place the order of the table above. A class with two keys
  stands at the higher of them.
- **Cases:** 464 compositions, each in three orders: 1,392. Registries that differ, and
  two that are equal but made apart, are asked in turn for every class and key, also a
  key that only another has. Wrong owners and wrong items first, in the middle and last.
- **Since the third review:** every refusal twice running and again after a good call;
  every set of five keys that begin alike, asked for those that are there and near
  ones; equality, hash and a set with exactly one part different.
- **In case and at the end:** keys, names and needs that differ only in case, or end alike,
  stand beside the others (DEC-024).
- **Cut:** faults of at most two owners, and two faults of one. Two faults that need the
  same place aren't built.

## Accepted when

The row K08a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
