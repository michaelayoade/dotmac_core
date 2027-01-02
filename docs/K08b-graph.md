# K08b Graph

The registry knows every DocType, and each link knows only a key. Together they give
the graph: which DocType points to which. Only now can be seen whether a key exists.

    GRAPH = Graph(HERE, structures=(OWNED, TREE, ITEMS), may_be_absent=frozenset({"measure"}))

    GRAPH.links                 # every link with its other end, what it is, and its way back
    GRAPH.pointing_to(NODE)     # all links that end there: item.node, node.parent, tag.node
    GRAPH.inactive              # links to a module that may be absent, and is

First all DocTypes are there, then all links are looked up. So the order in which they
are given doesn't count, and two DocTypes can point to each other.

## Which DocType is which

**A DocType counts by key, revision and record, not by schema.** It holds both ways. Two that agree in the three count as one,
whichever of them is extended: a structure may be about the DocType without its extensions. Two that differ in one of the three
don't, also with equal schemas. A changed record needs a new revision, and then what was said of the old one fails. This is how
what the [registry](#signatures) has is compared with a structure, with the source of a way back and with what `pointing_to`
is asked.

## Signatures

`src/dotmac_core/graph.py`

    class Bond(Enum): LINK, OWNER, PARENT   # what the end is for the start; LINK: nothing more

    class Connection:                    # final, frozen, slots
        start: AnyDocType                # both ends are those of the registry
        by: str                          # the key of the member: "node", or "measure.near"
        end: AnyDocType
        bond: Bond
        order: str                       # the number that orders the rows of an OWNER, else ""
        reverse: str                     # its way back by its whole name: "items", or "alpha.notes"; "" for none

    class Inactive:                      # final, frozen, slots
        start: AnyDocType
        by: str
        target: str
        reverse: str                     # the whole name of the way back that is gone with it, "" for none

    class Graph:                         # final, frozen, slots
        registry: Registry               # none of the three can be given by name to replace
        links: tuple[Connection, ...]
        inactive: tuple[Inactive, ...]
        def __init__(self, registry: Registry, structures: tuple[Structure, ...] = (),
                     may_be_absent: frozenset[str] = frozenset()) -> None: ...   # names of modules: what stands before the point in a key
        def pointing_to(self, doctype: AnyDocType) -> tuple[Connection, ...]: ...

    def check_waits(where: str, member: Member, target: str) -> None: ...
        # where: the whole place, "sample.node.near"; target: the key, "measure.point"
    def link_at(where: str, member: Member) -> Pointer | None: ...
        # the link of a field, or None; refused if its values are references and it is no Link

`check_waits` and `link_at` are internal: other modules of the core may use them, and no release promises them (DEC-041, 4).

**Judged in this order,** so that every order of the same DocTypes and structures has the same first fault:

| | Rule | Otherwise `DefinitionError` |
|---|---|---|
| 1 | it is made of a registry | `registry: must be a Registry` |
| | `may_be_absent` is a frozen set of names | `may_be_absent: must be a frozen set of names` |
| 2 | the structures go together | those of `check_structures`, in its order (K07b) |
| 3 | **each field that points,** by the key of its DocType, then as the schema has them, all of one field before the next: | |
| | it is a `Link`, also in `Nullable` | `sample.item.home: must be a Link, since its values are references` |
| | its target is there | `sample.item.node: must have its target sample.node` |
| | or its module may be absent, and the link may be null | `sample.item.node: must be optional, since measure may be absent` |
| | and then its field has no default, or null | `sample.tag.near: must not have a reference as its default, since measure may be absent` |
| | the class in `Ref[...]` is that of the target, see below | `sample.item.node: must be written as the class of sample.node` |
| 4 | **the ends of all structures,** one rule after the other: an owned row or a tree is about a DocType that is there | `sample.item: must be in the registry` |
| | a way back doesn't dangle: both its ends are there, or it goes with an inactive link | `sample.node.items: must have both ends, and sample.item isn't there` |
| | every DocType that a structure names, and that is there, has the same revision | `sample.item: must be described in revision 2, not 1, as sample.item.node says`: the first number is the registry's, then the lowest other one, and of the structures that say it the one whose place comes first as text: an owned row or a tree has the whole name of its link as its place, a way back its own |
| | of one that isn't there all say the same revision | `measure.point: must be described in one revision, not 1, as measure.point.alpha.bs says, and 2, as measure.point.alpha.as says`: the two lowest, each with the lowest structure that says it |
| | and the same record | `sample.item: must be described with the class that is in the registry, unlike sample.item.node`: the lowest that says another |
| | of one that isn't there all say the same class | `measure.point: must be described with one class, not those of measure.point.sample.fars and sample.mark.near` |
| | the whole name of a way back is no field of the DocType as it is in the registry, those of other sources included | `sample.node.alpha.notes: must not be a field too` |

In 4 each rule tells its lowest: by key, or key and name; of two ends the lower key; of two revisions of one key the lower.
The two rules about a revision are one rule here, with one lowest key, and so are the two about a class. Who says a revision or a class is named by the link,
`sample.mark.near`, or by the way back, `measure.point.sample.fars`: a structure's name is its place. Of an absent DocType the lowest two classes that differ are told.
What a structure names, the source of a way back too, is held against the registry as [Which DocType is which](#which-doctype-is-which) says.
`pointing_to` refuses a DocType that isn't in the registry, as counted there: `sample.tag: must be in the registry`.

- **One graph for every order** of the owners, the DocTypes and the structures, as long as the schemas are the same. The order
  in which a schema was extended is a part of it (`Schema.extended`), and so of the graph: see the note for K19a. The structures are used and not kept:
  a link says what they said of it, as `bond`, `order` and `reverse`. So a tree that is said twice, about the plain and about the extended DocType, is one `PARENT`, and there is
  no first or second. What was allowed to be absent isn't kept either: `inactive` says what is. Two graphs
  are equal if registry, links and inactive links are.
- `start` and `end` are DocTypes and not keys: whoever follows a link needs the record and the schema, and `find` would
  give an answer for "not there" that can't be. They are the registry's own objects, so no other can stand there ([which is which](#which-doctype-is-which)).
- `replace` is refused: without the structures it would give a graph that has forgotten them.
- **Everything or nothing.** A graph is there when all of this holds; there is no half
  of one. The registry, the structures and every graph that was made before stay what they were.
  Nothing is kept outside a graph.
- **A right graph doesn't promise that an empty application can be filled.** A required link to itself, and two types that each require the other, are right here; K07c and K14b decide how the first records are made, or refuse such a graph.
- **Absent, and only said so:** a link to an unknown key is refused, unless the owner of
  that key stands in `may_be_absent` and is absent. If that owner is there, its keys must
  exist: a misspelt name isn't an absent module.
- **Whether a link can wait for its module** is said by `check_waits`: null first, then the default. `Graph` asks it for a link whose
  target is absent, and `Module` (K19a) for each link to an optional need (DEC-021, 12): one source (CP03, DP03). `Graph` keeps both rules for
  graphs that are made without modules. `where` is given whole, since a field that isn't added yet doesn't know its source (K19b).
- **An inactive link has no other default.** `Graph` judges it only while the owner is absent: once it is there, the default is a right one. The
  default is only looked at, by identity with `None` and `MISSING`; no kind is asked. Without a default the field must be
  given.
- **A way back goes with its link.** `Reverse(NODE, "marks", MARK, by=Mark.near)` stands in `measure`, the module of `Mark`. If
  `sample`, the module of `Node`, may be absent and is, the link is inactive, and so is its name there: `Inactive.reverse` says
  `measure.marks`. Refusing it would make the optional module compulsory (CP05).
- An inactive link stays a field of the schema, so what was stored isn't lost.
- **A way back has a whole name in the graph** ([DEC-020](engineering/DECISIONS.md)): the plain one if its link belongs to the module of the DocType
  it points to, as `items` of `sample.node`; otherwise with that module before it, as `alpha.notes`. The module is the first part of the
  key of the DocType with the link (`source` in `Reverse`). A `Reverse` is given the plain name; `reverse` in both classes and every message show the
  whole one. The reason is the same everywhere: `alpha` and `beta` may both say "notes", and whoever reads the graph has to tell the two apart, as `by` does
  for an added field. **It is read from `Reverse.key` (K07b),** for links, for inactive links and
  for messages, never from `.name`, and isn't made here again (CP03).
- **The whole name of a way back is judged against the fields here, and last.** `alpha` never
  meets `beta`, nor a field that `sample` adds later (CP05, CP08). For a DocType that isn't there it is judged once it is.
- A name for the way back is given by a `Reverse` (K07b). Which links end somewhere is
  derived for every link, with or without one.
- Names are compared exactly: `crm`, `crmplus` and `CRM` are three modules, and none stands for another.
- **A module is what stands before the point in a key.** The registry calls it `Owner` (K08a), and "the owner of a key" or "an absent owner" in this paper is that module; a DocType that owns rows is something else. A module in `may_be_absent` is absent when the registry has no `Owner` of that name; one without DocTypes is there.
- Nothing is asked of a kind, and no file, database, clock or environment is read. `repr` shows keys and names, no schema.
- **A reference is a `Link`** ([DEC-043](engineering/DECISIONS.md), 1). A kind from outside (K05.1a) may have `Ref` as the type of its values, or a class built on it. It says no target, so the graph would miss a
  link, and nobody would notice a need that wasn't said (CP05, CP07). `link_at` refuses it, whether a module may be absent or not: without a target nothing can wait. What type a field has was asked when it was declared, and its
  `Member` keeps the answer. **A reference deeper inside a value,** as in a tuple or a part of a data class, isn't seen: the graph promises nothing about it. Neither is one that is written as text or as a UUID.
- `links` and `inactive` stand in the order of the keys, then of the schema.

## What is said of a DocType that isn't there

Several say something of an absent DocType: a way back says its revision and its class, a link the class in its `Ref[...]`.
**All that is said of one key has to agree:** one class, and for the ways back one revision. Each key is judged by itself
([DEC-010](engineering/DECISIONS.md)). `Ref[Record]` says nothing of the class. A quoted name says a module and a name, and agrees
with the class that has both. Once the DocType is there, the registry says what it is, and each is judged against that.

**That a class has one key is the rule of the registry (K08a), for what is installed.** It isn't said here again. So two modules
of which one is chosen may come with one class. `Mark` has two optional links written `Ref[Point]`:

| Installed | `near`, to `measure.point` | `far`, to `survey.point` |
|---|---|---|
| neither | inactive | inactive |
| `measure` | active | inactive |
| `survey` | inactive | active |
| both | no registry: `Point: must have one key, not measure.point and survey.point` (K08a) | |

With ways back it is the same: each goes with its link. **The limit:** two such modules can't both be installed.

**What can't be found before the module is there** (CP07). It is refused later, never followed in silence. The first four when the module is installed:

- a target that is misspelt within an absent owner: `measure.pont`;
- the same typing mistake on both sides, in the link and in the DocType of the way back;
- a quoted name that no class has; and a revision or a class that is said in one way only, and isn't the one of the module;
- a way back that has the whole name of a field which its own module adds to the absent DocType;
- one class that is said of two keys, or that has another key in the registry, the record's own class too: refused when both keys are
  installed with that class, and not before (DEC-010).

Until then `inactive` shows what was said: the field, the target, and the whole name of the way back. So a misspelt name, `measure.mraks`
for `measure.marks`, gives another graph; whether it is wrong nobody can know but the author, installed or not. Found at once:
an owner that is misspelt (it isn't in `may_be_absent`), and a misspelt `by` (K07b).

Two modules that say different things of one absent key are refused together, although each is taken alone:
`measure.point: must be described in one revision, not 1, as ... says, and 2, as ... says`, and so too with two classes ([DEC-020](engineering/DECISIONS.md)).

## Which class is meant

| Written | The class of the target must be |
|---|---|
| `Ref[Node]` | that class itself |
| `Ref[Record]` | any |
| `Ref["Node"]` in `Node` itself | the record that declares the link, itself |
| `Ref["Tag"]` in another record | `Tag` at the top level of the module of that record, which stands at the top level too: `__module__` and `__qualname__` both fit, **and those of no other record in the registry** |
| quotes in a record that stands directly in another class, none of it in a function | the class of that name at the top level of its module, as both type checkers read it; never the record itself, see below. So `Outer.Point` with `Ref["Point"]` for `measure.point` is **right**: inactive while `measure` is absent, active once `measure.point` is that `Point`, and refused if it is another class |
| quotes in a record that stands in a function, however deep (a method is one) | refused, but for a record that stands **directly** in the function and names itself. In a class in a function a type checker looks in the function first, the core could only at the top level, and the function can run twice |
| quotes in an added field (`source`) | refused: its class comes after the others, so quotes are never needed |

**A link whose target is absent is refused all the same if quotes can't be used there at all:** in an added field, and in a record
that stands in a function, but for one that stands directly in it and names itself. No class could ever fit, and otherwise the fault would show only when somebody installs the module.

A refusal by this table is `must be written as the class of ...`: with the class itself, or as `Ref[Record]`. A second
class of one name that isn't in the registry isn't seen here.

So a class with the same name from another module doesn't pass. The rule only needs what
the classes say of themselves: no module is searched, and no name is imported. For records
made inside a function quotes are refused as well, but for a record that stands directly in it
and names itself: such a function can run twice, and then nothing tells the two results apart. Whoever needs a
class of another module imports it and leaves the quotes out; two files that point to
each other become one file, or one side says `Ref[Record]`.

## Depends on

K08a, K07b (`check_structures`, its three classes, `Reverse.key`), K07a (`link_of`, `may_be_null`), K06b (`Ref`), K06a (`AnyDocType`, `check_doctype`),
K05.1a (`derives`), K04 (`check_name`, `Member`).

## For the type checkers

Mypy and Pyright strict, on 3.12 and 3.13, accept the signatures, a graph with all three structures, `links` read by `bond`,
and `pointing_to` as a `tuple[Connection, ...]`.
As in K08a, a tuple made of a list needs a function with a written type.

| Must be refused by both | mypy |
|---|---|
| `Graph()` | `call-arg` |
| `()` as the registry; a list, one structure or a tuple of DocTypes as structures; a set, a text or a frozen set of numbers as `may_be_absent`; a key for `pointing_to`; a text as the member of `check_waits` or `link_at` | `arg-type` |
| `graph.structures` | `attr-defined` |
| a change of `links` | `misc` |

## Note for K19a: the order of extensions

`Schema.extended` adds at the end (accepted). So `alpha.near` before `beta.near`, or after it, are two schemas, and
the registries and the graphs of the two aren't equal; if both targets are missing, the first fault is another one too. The graph
doesn't hide that: a schema is also the order of the columns and of the fields of a form. T02 asks for "same resolved graph, rights,
type keys and schema order" in either order of the modules. **So whoever assembles the modules extends each schema in one
fixed order, whatever order was given,** for example that of the source names. That is K19a's to design; G12 shows the boundary.

## Outside

- Who decides what may be absent: the needs of a module, K19a. Pointing to a module
  that isn't in one's needs: K19a; with an added link K19b.
- Declaring such a field, and making or judging its record alone: allowed, as before (K04, K05.1a). Only a graph refuses it.
- Using an inactive link in a new record: refused by K14b, at `Graph.inactive`.
- **Revisions are looked at for structures only.** A link asks for none, since an ID
  outlives it. A target in another revision, with another record, fails by its class:
  `Ref[Node]` isn't the new one. Versions of modules: K19a.
- **Rights:** who may follow a link, in either direction, is K13b's.

## Tests

`tests/units/test_graph.py`, `tests/typing_graph.py`, `tests/refused/graph_wrong.py`

| Must succeed | |
|---|---|
| G1 | **with the same schemas: item, node, tag in every order, with every order of five structures: 720 equal graphs,** with one hash and one `repr`. Among the five an owned row, two ways back, and one tree twice: about the plain node and about the extended one |
| G2 | to itself, to each other, two links to the same target |
| G3 | `bond` is `OWNER` with its `order`, `PARENT`, or `LINK`, and `order` is `""` for these two; a DocType that is owned and a tree as well; `reverse` is `items` for the owner, `tags` for an ordinary link, both plain since all is `sample`'s, and `""` without one |
| G4 | `pointing_to`: all of them in order, those of an extension too, and `()` for none; asked with the plain DocType where the registry has the extended one |
| G5 | an optional link to an absent owner, with null as its default and with none: in `inactive`, not in `links`; once it is there, the other way round |
| G5a | the link of R2a while `measure` is there: right, and in `links` |
| G5b | **a way back to a DocType of an absent owner that may be absent:** right, its link is inactive; `Inactive.reverse` is `measure.marks`, and `""` without one; `measure.marks`, `measure.mraks` and none are three graphs. With that owner there, `Connection.reverse` is the same whole name |
| G5f | **`alpha.mark` and `beta.mark`, each with a way back `notes` to `sample.node`, and `sample.item` with one too:** in every order one graph with `alpha.notes`, `beta.notes` and `notes`. Also with `sample` absent and optional: in `inactive`, without `sample.item` |
| G5g | the way back `alpha.notes` beside an own field `notes` that `sample.node` gets later, and beside a field `notes` that `beta` adds: right, both |
| G5c | two links to one absent key with two ways back that agree; the class once as itself and once between quotes in its own module; one of them written `Ref[Record]` |
| G5d | **two modules of which one is chosen,** with one class, as in the table above: neither, `measure`, `survey`, and both, which K08a refuses with its own message. Each without ways back and with two, in every order; and with `Ref["Point"]` |
| G5e | taken while the target is absent: one class for `measure.point` and `measure.spot`, a record's own name for another key, and a class that `sample` has under another key. Refused once that DocType is there with that class: by K08a |
| G6 | an empty registry; a registry without links |
| G7 | `Ref[Node]`, `Ref[Record]`, `Ref["Node"]` for itself, also in a function, and `Ref["Tag"]` for a later class of the file |
| G8 | a structure about the plain DocType, the registry with the extended one |
| G8a | a `Reverse` whose source is in revision 2, and the registry too |
| G9 | `assert_fixed` for all three; `repr` doesn't hold the default `"secret"` |
| G10 | made of DocTypes made apart, and all made in one call: equal graphs |
| G11 | a kind that counts its calls, the one for `value_type` too: none by a graph, also by one that refuses the kind |
| G12 | **the boundary:** `alpha.near` and `beta.near` added in the two orders: the registries aren't equal, nor are the graphs, and with both targets missing each tells its own first. With the DocTypes and structures in every order each of the two stays one graph |
| G13 | `Outer.Point` with `Ref["Point"]` for `measure.point`: inactive while `measure` is absent, active when the top-level `Point` has that key, refused when another class has it |
| G14 | the controls of R11: a `Link`, also in `Nullable`, is judged as ever in all three states; a kind whose values are `tuple[Ref[Record], ...]` gives a graph without that field |
| G15 | a `Member` asks its kind for the type when it is declared and keeps the answer: not again by `value_type`, `validate`, `extended` or `part`, and it stays equal with the same `hash` and `repr` |
| G16 | **required circles** (DEC-042): a required link to itself, two types that require each other, and a circle that an extension closes with a link that has a default: each is a graph |

| Must refuse | |
|---|---|
| R1 | an unknown target, required and optional, with null as its default |
| R2 | a required link to an absent owner that may be absent |
| R2a | **an optional link to an absent owner, whose default is a reference:** refused. Without the rule `record_from(Tag, {}, schema)` gives a record that points to `measure.point`. Both faults at once: null is told first. `check_waits` alone gives the same two messages for the same members, and nothing for a right one |
| R3 | an unknown name of an owner that is there, although it may be absent |
| R4 | another class under the key; `Ref["Node"]` and `Ref["Tag"]` when a class of that name from **another module** has the key; a name that is misspelt; quotes for another record in a function; quotes in a class that stands in a function, also two classes deep or in a method, even for itself |
| R4b | **with the owner of the target absent, and again with it there:** quotes in an added field, quotes for another record in a function, quotes in a class that stands in a function. One refusal, the same both times |
| R4c | **what is said of an absent `measure.point` and can't hold:** `Mark` with two links to it, and ways back about revisions 1 and 2, or about two classes; one way back with another class than its own link; two links with two classes, without any way back. The same verdict with another optional module there or not. Exact messages for every combination in `test_r4c_a_small_world` |
| R4a | **a `Node` inside `Outer` with `Ref["Node"]`,** beside a `Node` at the top level: right for the key of the one at the top level, refused for its own key; without one at the top level, refused. Two records called `Tag` of one module, under two keys: refused for `Ref["Tag"]` to either, right for `Ref[Tag]` |
| R4d | **`alpha` adds a field `notes` to `sample.node`, and names the way back of `alpha.mark` "notes":** `sample.node.alpha.notes: must not be a field too`, with the `Reverse` about the plain and about the extended DocType. While `sample` is absent it is taken; two such names: the lowest |
| R5 | an owned row, a tree and a way back about another revision, another record, and a DocType that isn't there; for a way back a source that isn't there, also if its owner may be absent, and a stale source of G5b |
| R5a | **the order of the rules, two faults at a time, and every order of what is given:** 1 before 2, 2 before 3, 3 before 4, each rule in 4 before the next; within one rule two links, two DocTypes, two names, two ends, and one tree in revisions 2 and 3 against 1; ways back in revisions 1, 2 and 3 of an absent DocType, beside a wrong revision of one that is there. Exact messages |
| R6 | two owners, and a circle, through K07b |
| R7 | after each refusal the registry and the structures are as they were, and so is a graph of another assembly with other classes under the same keys. **Where the fault is in the structures or in `may_be_absent`,** an earlier graph of the same registry, made with right ones, is as it was too, and the same registry gives a right graph again. Where it is in the registry itself, say a required link to nothing, there never was a graph of it; a corrected registry gives one |
| R7a | a registry, a structure and a name that can't be shown, or are a reference to something gone: `DefinitionError` |
| R8 | a list as structures, a set of numbers, text as `may_be_absent`; `pointing_to` something unknown, another revision, no DocType |
| R9 | `replace`, with and without a change: Python's own error, on each version |
| R10 | both type checkers: each line of their table |
| R11 | **a reference that is no `Link`:** a strange kind alone, in `Nullable`, around a real link, and with values of a class built on `Ref`; with `measure` there, absent and it may be, absent and not said: the same words. The same for an added field. The first such field is told, before rule 4 |
| R12 | **who says it** (DEC-043, 4): the registry has `sample.item` in revision 2; an owned row and a way back say revision 1, 3, one too long to show, or another class, in both orders; two ways back of an absent DocType in two revisions: the lowest revision and the lowest structure, by name |

## The small world

DEC-023: `tests/units/test_world_graph.py` compares each answer of `Graph`, links, inactive links or the words of the
refusal, with a reckoning on names alone that calls no part of the core. The values:

| What | Its values |
|---|---|
| Owners | `alpha`, `beta`, `sample`, and `measure`, which `alpha` and `beta` don't need to know: there; absent and it may be; absent and it may not |
| Link of `alpha.mark` to `measure.point` | required, no default, null by default or a reference by default; each with the right or the wrong class |
| Link of `beta.mark` to it | null by default: right class, wrong class, `Ref[Record]`, the right or the wrong name between quotes, the right name in another Python module; required: right class |
| Way back that `alpha` declares for its link | none; right; revision 2; another class |
| Way back that `beta` declares | none; right; another class |
| What `sample` declares (two of them add a field to `sample.node` or `alpha.note`) | nothing; `sample.row` owned; twice; in revision 2; an owned row that isn't there; a tree; a tree with another class; a dangling way back; a way back to the rows; the same about revision 2; owned and tree; a way back with the name of an added field; two that aren't there; two dangling; two in revision 2; a way back of `sample.node.parent` to itself |

**Cut, to keep it small** (the fault run uses it for faults that no other test notices): every pair of the two
links goes with every pair of ways back while `sample` declares nothing; all that `sample` declares goes with every pair of
ways back beside four pairs of links (both right; one right and one `Ref[Record]`; one without a default and wrong; both
required). Each with all three values of `measure`, the structures in **every** order (up to four) and the owners forwards
and backwards in turn: 19,224 cases, of which 584 give a graph. What was given holds the same objects afterwards.

Two further worlds, each case with the structures and the owners forwards and backwards:

| World | Its values | Cases, with a graph |
|---|---|---|
| Two modules that may be absent | `measure` and `survey` (another class, revision 2), each there, may or may not be absent; `alpha` and `beta` each link to both, `beta` also with a wrong class for either; `alpha` describes `measure.point` in revision 1, 2 or with another class, `survey.point` in revision 2; `beta` describes `measure.point` in revision 1, `survey.point` in revision 2, 3 or with another class; or not | 4,608, 162 |
| Three modules in a row | `alpha` links to `beta`, `beta` to `measure`; `beta` and `measure` each there, may or may not be absent; each link right or wrong; each of the two ways back not said, said, the same object twice, or two equal ones, but while `beta` is absent only the one that `alpha` says: the other is `beta`'s own | 576, 56 |

**What is compared.** The reckoning gives plain tuples of texts and calls no class or function of the program. The answer is
taken apart: each connection and inactive link by `type(x) is C`, each field by value and type, `start` and `end` by `is`
with the DocTypes of the registry, `links`, `inactive` and `pointing_to` as tuples by their length, `registry` by `is`.
Each graph is asked again after the next one is made. That one is mostly of another registry; 106 times in the first world
it is of the same.

**Equality.** Graphs, connections and inactive links are equal exactly if every field is, and equal ones have one hash. The
same file compares 18 graphs of the three worlds, each made twice, all with all; takes graphs, connections and inactive
links that differ in one field only; and reads the fields' names, their order and what `repr` shows.

**Outside it**, judged by their own cases: what is no registry, set or tuple; the other places of a record and two classes
of one name (R4 to R4b); revisions too long to show; a way back of a module that is absent; a reference that is no `Link` (R11).

**Known limits** (DEC-023, 3: the core can't see either one from the class):

- A function that says `global Mark` and then declares `class Mark(Record)`: Python gives it `__qualname__ == "Mark"`, the
  name of a class at the top level. The core takes its quoted names as those of such a class, and accepts them, although a
  second run of the function makes a second class.
- In `class Box[Point: Other]`, Pyright reads `Ref["Point"]` of a record inside as `Ref[Other]` for `Box[Other]`, the type
  parameter. The core reads the class `Point` at the top level of the module, and accepts or refuses by that one. Mypy
  refuses such a declaration.

How the contract came to be: [design record](kernel-plan/evidence/K08b-design.md).

## Accepted when

The row K08b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
