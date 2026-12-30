# K08b Graph

The registry knows every DocType, and each link knows only a key. Together they give
the graph: which DocType points to which. Only now can be seen whether a key exists.

    GRAPH = Graph(HERE, structures=(OWNED, TREE), may_be_absent=frozenset({"measure"}))

    GRAPH.links                 # every link with its other end, and OWNED or TREE if it is one
    GRAPH.pointing_to(NODE)     # the other way round: item.node, node.parent, tag.node
    GRAPH.inactive              # links to a module that may be absent, and is

First all DocTypes are there, then all links are looked up. So the order in which they
are given doesn't count, and two DocTypes can point to each other.

## Signatures

`src/dotmac_core/graph.py`

    class Connection:                    # final, frozen, slots
        start: DocType[Record]
        by: str                          # the key of the member: "node", or "measure.near"
        end: DocType[Record]
        structure: Structure | None      # None for an ordinary link

    class Inactive:                      # final, frozen, slots
        start: DocType[Record]
        by: str
        target: str

    class Graph:                         # final, frozen, slots
        registry: Registry
        structures: tuple[Structure, ...] = ()
        may_be_absent: frozenset[str] = frozenset()     # owners of keys
        links: tuple[Connection, ...]                   # not given: derived
        inactive: tuple[Inactive, ...]                  # not given: derived
        def pointing_to(self, doctype: DocType[Record]) -> tuple[Connection, ...]: ...

| Rule | Otherwise `DefinitionError` |
|---|---|
| it is made of a registry | `registry: must be a Registry` |
| `may_be_absent` is a frozen set of names | `may_be_absent: must be a frozen set of names` |
| the structures go together | those of `check_structures` (K07b) |
| the target of a link is there | `sample.item.node: must have its target sample.node` |
| or its owner may be absent, and the link may be null | `sample.item.node: must be optional, since measure may be absent` |
| the class in `Ref[...]` is that of the target, see below | `sample.item.node: must be written as the class of sample.node` |
| a structure is about a DocType that is there | `sample.item: must be in the registry` |
| and that one has the same revision and record | `sample.item: must be described in revision 2, not 1` |
| `pointing_to`: the DocType is there | `sample.tag: must be in the registry` |

- **Everything or nothing.** A graph is there when all of this holds; there is no half
  of one, and the registry stays what it was.
- **Absent, and only said so:** a link to an unknown key is refused, unless the owner of
  that key stands in `may_be_absent`. If that owner is there after all, its keys must
  exist: a misspelt name isn't an absent module.
- An inactive link stays a field of the schema, so what was stored isn't lost.
- No link and no structure is "the other way round": that is derived here, never given.
- A structure may be about the DocType without its extensions: key, revision and record
  count, not the schema. A changed record needs a new revision, and then this fails.
- `links` and `inactive` stand in the order of the keys, then of the schema. Of several
  mistakes the first in that order is told.

## Which class is meant

| Written | The class of the target must be |
|---|---|
| `Ref[Node]` | that class itself |
| `Ref[Record]` | any |
| `Ref["Node"]` in `Node` itself | the record that declares the link, itself |
| `Ref["Tag"]` in another record | `Tag` at the top level of the module of that record, which stands at the top level too: `__module__` and `__qualname__` both fit |
| quotes in an added field (`source`) | refused: its class comes after the others, so quotes are never needed |

So a class with the same name from another module doesn't pass. The rule only needs what
the classes say of themselves: no module is searched, and no name is imported. For two
records made inside a function quotes are refused as well, but for the record itself: such
a function can run twice, and then nothing tells the two results apart. Whoever needs a
class of another module imports it and leaves the quotes out; two files that point to
each other become one file, or one side says `Ref[Record]`.

## Depends on

K08a, K07b, K07a (`link_of`).

## For the type checkers

Tried with both, strict: these signatures, with `links` and `inactive` as parts with
`init=False`. As in K08a, a tuple made of a list needs a function with a written type.

## Outside

- Who decides what may be absent: the needs of a module, K19a. Pointing to a module
  that isn't in one's needs: K19b.
- Using an inactive link in a new record: refused by K14b, at `Graph.inactive`.
- **Revisions are looked at for structures only.** A link asks for none, since an ID
  outlives it. Versions of modules: K19a.
- **Rights:** who may follow a link, in either direction, is K13b's.

## Tests

`tests/units/test_graph.py`, `tests/typing_graph.py`, `tests/refused/graph_wrong.py`

| Must succeed | |
|---|---|
| G1 | item, node, tag in every order: equal graphs |
| G2 | to itself, to each other, two links to the same target |
| G3 | `structure` is the given one for owner and parent, `None` for the rest |
| G4 | `pointing_to`: all of them in order, those of an extension too, and `()` for none |
| G5 | an optional link to an absent owner: in `inactive`, not in `links`; once it is there, the other way round |
| G6 | an empty registry; a registry without links |
| G7 | `Ref[Node]`, `Ref[Record]`, `Ref["Node"]` for itself, also in a function, and `Ref["Tag"]` for a later class of the file |
| G8 | a structure about the plain DocType, the registry with the extended one |
| G9 | `assert_fixed` for all three |

| Must refuse | |
|---|---|
| R1 | an unknown target, required and optional |
| R2 | a required link to an absent owner that may be absent |
| R3 | an unknown name of an owner that is there, although it may be absent |
| R4 | another class under the key; `Ref["Node"]` and `Ref["Tag"]` when a class of that name from **another module** has the key; quotes for another record in a function, and in an added field |
| R5 | a structure about another revision, another record, and a DocType that isn't there |
| R6 | two owners, and a circle, through K07b |
| R7 | after each refusal the same registry still gives a right graph |
| R8 | a list as structures, a set of numbers, text as `may_be_absent`; `pointing_to` something unknown |

## Accepted when

The row K08b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
