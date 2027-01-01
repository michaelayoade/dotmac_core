# K19a Manifest, namespace and dependency compilation

A module says in one value what it is, what it needs and what it brings. The host hands over the modules it has and names those that are
on. Out comes one unchangeable application, or one `DefinitionError`. For what this row judges between modules (rules 2 to 4) it names every module with a part in
the fault. Whether their parts fit together (rules 6 and 7) is said in the words of K08a, K07b and K08b, which name keys, links and classes.

**What this row leaves out, and who owns it.** It judges what is said. It stores, runs and grants nothing. Fields that one module adds to
another's DocType, who may be their source, a link to a module that isn't among one's needs, and undeclared imports: **K19b**. Switching a
module in a running application, the right to, its record, pending work: **K19c**. What the name of a module must be for the database, and running
migrations: **K09b**; upgrades **K09d**. Rights **K13a**, operations and handlers **K16a**, events **K18a**, lifecycles **K15a** and **K15b**, kinds
from data **K05.1c**. Which entry, gate and place gate an application has: **K16d** ([DEC-019](engineering/DECISIONS.md), D-082). Finding
packages, their versions and hashes, and choosing features: the host's [production plan](product-line/PRODUCTION.md) and **K19e**. Whether
links, classes and ways back fit is **K08b**'s, two owners **K07b**'s, double keys **K08a**'s: they are called here and not said again. This is the
list of the [independent cases](kernel-plan/evidence/K19a-qa.md), and I agree with it, but for lifecycles: [see below](#lifecycles). Those cases are a part of this specification; the table below says where it differs. **To build from: [the cases written out](kernel-plan/evidence/K19a-cases.md).** **One thing is added:** nobody had the rule that a module describes
only the DocTypes that it brings (CP03). Without it `measure` could make the rows of `sample` owned, and so change what deleting does there.

## Used from outside

```python
class Node(Record):  # in the package of sample
    last: Declared[Ref[Record] | None] = field(
        Nullable(Link("measure.point", Ref[Record])), default=None
    )

NODE = define("sample.node", 1, Node).doctype
SAMPLE = Module(
    name="sample", version=1, stores=True, doctypes=(NODE,), lives=(NoLifecycle(NODE),),
    needs=(Needs(module="measure", lowest=1, highest=2, optional=True),),
)

class Point(Record):  # in the package of measure, which imports that of sample
    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))

POINT = define("measure.point", 1, Point).doctype
MEASURE = Module(
    name="measure", version=2, stores=True, doctypes=(POINT,), lives=(NoLifecycle(POINT),),
    needs=(Needs(module="sample", lowest=1, highest=1, optional=False),),
    structures=(Reverse(NODE, "points", POINT, by=Point.node),),  # sample.node.measure.points
)

SMALL = Assembly((SAMPLE,), enabled=frozenset({"sample"}))  # in the program
READY = Assembly((SAMPLE, MEASURE), enabled=frozenset({"sample"}))
FULL = Assembly(READY.installed, enabled=frozenset({"sample", "measure"}))

FULL.graph.registry[Node].doctype  # DocType[Node]
```

`presence("measure")` is `ABSENT` in `SMALL`, `INSTALLED` in `READY` and `ENABLED` in `FULL`. The link `last` is in `graph.inactive` of the first two and
in `graph.links` of the third, with the same declarations. That is Q22 as well: the two need each other, one of them optionally.

## Signatures

`src/dotmac_core/module.py`, for who writes a module. All arguments are said by name.

    CUSTOM: Final = "custom"                  # no module has this name: the source of a customer's fields

    class Needs:                              # final, frozen, slots, kw_only
        module: str
        lowest: int                           # both ends are said, and both fit
        highest: int
        optional: bool = False                # so a need is required unless it says otherwise

    class Module:                             # final, frozen, slots, kw_only
        name: str                             # the owner in the keys of its DocTypes
        version: int                          # of what others may rely on, not of its package
        stores: bool                          # whether it stores anything. It has to be said (CP07)
        needs: tuple[Needs, ...] = ()         # kept in the order of the names
        doctypes: tuple[AnyDocType, ...] = () # kept in the order of the keys
        structures: tuple[Structure, ...] = ()     # kept by key, link, kind and name
        lives: tuple[Life, ...] = ()          # one for each DocType, kept in the order of the keys; `Life` is K15a's

`src/dotmac_core/assembly.py`, for the host.

    class Presence(Enum): ABSENT, INSTALLED, ENABLED

    class Assembly:                           # final, frozen, slots; none of the three can be given to replace
        installed: tuple[Module, ...]         # in the order of the names, with those that are off
        enabled: tuple[Module, ...]           # the same
        graph: Graph                          # of the enabled ones only; graph.registry is the registry
        def __init__(self, installed: tuple[Module, ...], *, enabled: frozenset[str]) -> None: ...
        def presence(self, module: str) -> Presence: ...

- `enabled` goes in as names and comes out as modules in one order. A frozen set that is kept would show in its `repr` in which order it was filled (Q3).
- Another choice is another `Assembly(old.installed, enabled=...)`. `replace` is Python's own error, as for a `Graph`. `replace` of a `Module` judges again.
- `==`, `hash` and `repr` are those of a data class. `repr` shows names, versions, keys and revisions, and no default (D-030).
- **The namespace of a module's migrations is its name** ([DEC-021](engineering/DECISIONS.md), D-085), so there is nothing to choose, and two strangers can't choose the same. Two strangers with one module name stay a clash, as with packages (rule 2). `stores` says whether it has any;
  a forgotten one would look like a module that stores nothing. K09b reads `name` and `stores` of all in `installed`, also of what is off. **Note for K09b:** `Alpha` and `alpha` are two modules here. Where a database takes capitals and small letters for the same, its namespaces keep the two apart; to refuse them at installation would blame somebody who can't repair it.
- "Installed" means handed over by the host. Nothing is searched, imported, read or cached, and no kind is asked.

**What the type checkers see.** Both, strict, for 3.12 and 3.13, on the prototype below: `Assembly.graph.registry[Node].doctype` is a `DocType[Node]`, every tuple has its type, and
no `Any` or cast is needed. Both refuse each line of this table.

| Refused by both | mypy | Pyright |
|---|---|---|
| `stores`, `highest` or `enabled` left out; a module by position; `enabled` by position | `call-arg` | `reportCallIssue` |
| text as version; a name or a module as a need; a record as DocType; a DocType as structure or as module; a list for a tuple; a set or a tuple for `enabled`; a module for a name | `arg-type` | `reportArgumentType` |
| a change of `enabled` or of `version` | `misc` | `reportAttributeAccessIssue` |
| `DocType[Point]` for what `registry[Node].doctype` gives | `assignment` | `reportAssignmentType` |

They don't see a wrong name, version or range, nor who owns what. Those are refused when the program runs.

## The rules, in their order

One fault is told. Rules go one after the other over all modules, never module by module. Within one rule the lowest name comes first, as Python orders text,
so the order given changes neither result nor message. **In rules 2 to 4 all that have a part in that fault are named,** in the same order. In 6 and 7 the message is that of the row that owns the rule.

**1a. Input: one declaration, when it is made.** So what is wrong in one of these ways never reaches an application. **What a module alone can show, and what only some applications would show, is told to its author** (DEC-021, 10 and 12). What is left for 6 lies between modules, or shows in every application with that module, so in its author's first one: a link to `sample.nod` in `sample` itself, a class written wrongly, or a row owned twice, in the words of K08b and K07b.

| Rule | Otherwise `DefinitionError` |
|---|---|
| `Needs`: the name is a name (K04) | K04's message |
| two whole numbers from 1 to 999999999, the lowest not above the highest | `sample: must be needed from a lowest to a highest version, 1 to 999999999` |
| `optional` is `True` or `False` | `sample: must be optional or not: True or False` |
| `Module`: the name is a name | K04's message |
| in both, the name isn't `custom`: the core keeps that one for the fields that a customer defines (DEC-021) | `custom: must not be the name of a module` |
| a version between those same ends | `sample: must have a version from 1 to 999999999` |
| it says whether it stores anything | `sample: must store something or not: True or False` |
| its needs are a tuple of `Needs`, none of itself, each module once | `sample: must have a tuple of needs`; `sample: must not need itself`; `measure: must need sample once` |
| its DocTypes are a tuple of them, its own, each key and each class once: `Module` makes a registry of this one `Owner`, so the rules and the order of the keys are K08a's | K08a's: `sample: must have a tuple of DocTypes`; `measure: must not own sample.extra`; `measure.point: must be there once`; `Point: must have one key, not measure.point and measure.spot` |
| none arrives extended (DEC-019), and no setting or default of its own fields holds something that is ([below](#nothing-of-one-application-reaches-another)) | `sample.node: must come without the fields of alpha, measure` |
| its structures are a tuple of the three classes of K07b | `sample: must have a tuple of structures` |
| each is about a DocType that it brings, equal to it; for a `Reverse` that is `source` | `measure: must bring the sample.item that it describes` |
| **the other end of a `Reverse` doesn't arrive extended either,** whether its module is there, off or absent ([DEC-043](engineering/DECISIONS.md), 5); the lowest key first | `sample.node: must come without the fields of custom, measure` |
| [one lifecycle](#lifecycles) for each DocType | four messages, below |
| **a reference in its DocTypes is a `Link`** (DEC-043, 1), by K08b's `link_at`; the lowest place first | `measure.point.home: must be a Link, since its values are references` |
| **who owns its rows (`Owned`) is in the module itself, or in one that it needs always,** the lowest first: `Owned` forbids a link that can be null, so the need is what its author can change | `beta: must need measure, not optionally, since beta.li.near says who owns each row` |
| **any other link to a module that it needs optionally** can be null, and has no reference as its default; the lowest module first, then the lowest link | `sample.node.near: must be optional, since measure may be absent`; `sample.node.near: must not have a reference as its default, since measure may be absent` |

In a `Module` they are judged in this order: name, version, `stores`, needs, DocTypes, structures, lifecycles, references, owners of rows, links; what K19b adds has its place in the list there. **1b and on: the application.**

| | Rule | Otherwise `DefinitionError` |
|---|---|---|
| 1b | the types of the two arguments; in `enabled` each is a name (K04) | `installed: must be a tuple of modules`; `enabled: must be a frozen set of names` |
| 2 | a module is there once | `sample: must be installed once` |
| 2a | what is enabled is installed | `measur: must be installed to be enabled` |
| 3a | what is required is installed, for every installed module | `sample: must be installed, needed by beta, measure` |
| 3b | what is needed, optional too, on or off, has a version that fits | `sample: must have a version that fits, not 1, for beta (4 to 4), measure (2 to 3)` |
| 3c | what an enabled module requires is enabled | `sample: must be enabled, needed by measure` |
| 4 | required needs don't go round | `alpha, beta, measure: must not need each other` |
| 6 | **all that is installed** fits together | the messages of K08a, K07b and K08b, in that order |
| 7 | **what is enabled** fits together | those of K08b; the other two can't fail in a part of what passed |

- **There is no 5.** It was the rule about namespaces, and went with DEC-021. The other numbers stay, and K19b puts one rule there.
- **`custom` is told to the author,** when the module is declared or needed, and not to whoever installs it beside a customer's fields.
- **2a has no place in DEC-019.** It comes before the needs: a misspelt name also makes a module "not enabled", and the cause comes before what follows from it.
- **A circle** is every module that needs itself by way of others, with all that it needs and that need it back. Two circles that share a module are one. Who only leads to it isn't named.
- **In 6 and 7** every module is an `Owner`, with DocTypes or without. `may_be_absent` is the optional needs of the modules that are judged there, and of no others.
- **A link to what may be off or absent** is judged in 1a, whatever the state of the other, so no installer meets it. The two rules, null before default, are one function of K08b's `graph.py`, `check_waits(where, member, target)`, which `Module` imports (CP03). So the words are the same there, for a graph that is made without modules. 7 makes the graph that is kept, that of 6 isn't. All that 7 can still refuse is a link without a need (N2), until K19b.
- **DEC-010's limit holds for what is installed:** two modules with one record class under two keys can't both be handed over, not even with one of them off.

**The order of extensions, for K19b.** The fields added to a DocType stand after its own, by the name of their source, as Python orders text. Neither the order given nor a need moves
them. It covers a source that is no module, such as `custom`. Here nothing adds fields, so there is no code for it; [the next part](#nothing-of-one-application-reaches-another) says how every other road is closed.

## Nothing of one application reaches another

A DocType that an application extended holds the customer's fields and their defaults. Whoever gets hold of it reads them, in `installed` as well as in the graph. So no value that a module hands over may hold a field with a source (DEC-043, 5; CP05, CP08).
**One small function judges it,** `sources_in(value)` in `plain.py`: it goes through the value by `carried` (K05.1a), asks no kind, and names the sources that it meets. I looked at every place where a `Module` takes something:

| What could carry it | Closed by |
|---|---|
| a DocType that is brought | 1a, as before |
| **the other end of a `Reverse`** | **new,** 1a. K08b compares key, revision and record, so it takes the extended one |
| **a setting of a kind of one's own, or a default:** a DocType, a schema, a member, a registry, a graph or a structure in it. All of them are frozen data classes, so K05.1a takes them | **new,** the same function asks the whole DocType, and in K19b the whole `Adds` |
| `Owned`, `Tree`, the source of a `Reverse`, a `Lifecycle`, a `NoLifecycle` | each is equal to the plain DocType that is brought, and its schema counts |
| `Adds` (K19b) | a field with a source is refused when it is made |
| a record or a `Snapshot` as a setting or a default | K05.1a: it isn't a data class, or holds one that isn't |
| `Ref[...]` in a link, and a record class | a class has only its own schema |
| a reference as a default | harmless: a key and an ID, no fields |

**Three things stay open,** and no test may claim them: what hangs on a class or a choice (an enumeration with a DocType as its value), since those are the program's own ([TRUST.md](TRUST.md)); a field that somebody copies and hands over under his own name, `Schema.part` gives one without its source, and then it is his; and a program that keeps an application
in a variable. The price of the second line: no kind can have an extended DocType as a setting. Who needs one gives its key. **A graph made without modules keeps taking an extended end** (K08b, G8): it doesn't keep the structures, and its ends are those of its own registry.

## The cases

| Case | Answer |
|---|---|
| Q1, Q2 | an empty tuple and an empty set are right; `sample` alone too, with `measure.point` as an `UnknownField` |
| Q3 | every tuple is kept in one order, also inside a `Module`, and `enabled` comes out as a tuple |
| Q4, Q5 | the example; `installed` makes the first two differ, `graph` the last |
| Q6 | rule 6: an `Owner` without DocTypes; `stores=False` |
| Q7 | whole numbers, both ends fit; 3b |
| Q8 | `graph.registry[Node].doctype`. There is no second road `app.registry` (DP03) |
| Q9, Q10 | 3a, before any graph is made; also without a link |
| Q11 | 3b: what is there, and what each that it doesn't suit supports |
| Q12 | 4 |
| **Q13** | **answered in another way** (DEC-021): the namespace is the name, and a module is there once, rule 2. Three modules can't say one namespace any more |
| Q14 | 2 |
| Q15 | in K08a's words. `measure` that brings `sample.extra`, or one key or class twice: 1a. One class in two modules: 6, on or off. One key in two can't be, since each owns only its own |
| Q16 | 1a. **A small difference:** a wrong range names the module that is needed. `Needs` is refused when it is made, and can't know who will say it |
| Q17, Q18 | 2a; not named is `INSTALLED`, and leaving out `enabled` is refused by both type checkers and by Python |
| Q19 | 3c, with other words than 3a |
| Q20 | 1a and 1b judge by the exact class before anything is asked. `presence` of what is no name gives K04's message. A version of 5,000 digits is refused by its upper end |
| Q21 | the numbers above |
| **Q22** | right in both orders, and `sample` alone. Only required needs count in rule 4. So `installed` stands by name, and no order by dependence is promised, to K09b either |
| Q23 | 3a asks each need by itself, before `may_be_absent` exists |
| **Q24** | `measure` is an `Owner` without DocTypes, so it is there, and K08b says `sample.node.far: must have its target measure.pont`. Nothing turns inactive |
| **Q25** | 3b judges an optional need as soon as its module is installed. The version is never used to decide who is there, so the links can't turn inactive in silence |
| **Q26** | as Q13: rule 2 looks at all that is installed, on or off. What a disabled module stored is still there, under a name that no other can have |
| **Q27** | refused when `sample` is declared, before anybody asks whether `measure` is there. The message names `sample.node` and every source |
| Q28 | the order above; with real contributions in K19b |
| Q29, Q31 | nothing is kept outside a value, and an `Assembly` gets its parts after the last rule. **Q31 needs another fault:** a way back whose source the module doesn't bring is refused by 1a. One to `sample.node` in another revision fails in 6. What fails in 7, the very last step, is N2 with `measure` and `alpha` off; from K19b on nothing does, and 6 is the last that can |
| Q30 | see the signatures |
| Q32 | nothing searches. To be proved by `tools/outside.py` with one more package |
| Q33 | none asked: a DocType is compared by `is_same` |
| **Q34** | **answered earlier** (DEC-021, 12): 1a, when `sample` is declared, in both its forms and with the messages above, so there is no state to ask about. With a required need both forms are right. That the graph is that of what is on, and not one of all that is installed, shows in Q5: the link is inactive |

**Four more cases.** N1 to N3 were found while trying, N4 came with DEC-020:

- **N1.** `measure` is installed and off, needs `sample`, and has a link to `sample.nod`: refused by 6, `measure.point.x: must have its target sample.nod`, since `measure` alone can't show it. That such a link can be null, if the need is optional, is asked before, in 1a. Without the first judgement it would only show when somebody enables it.
- **N2. A link without a need, not caught here.** `beta` links to `measure.point` and says no need of `measure`. While `measure` is **on** the link is active, and no version of `measure` is judged for `beta`.
  While it is off or absent, the link passes as inactive if an enabled `alpha` has an optional need of it; with `alpha` off, `beta` is refused, and that half is tested here. **Refusing the link in every state is K19b's.**
  Until then it is a known gap: no test may assert that it is accepted.
- **N3.** One tree said twice, about the plain and about the extended DocType: refused by 1a. K08b takes it, and a `Module` would then show the order in which they were given.
- **N4. Two modules, one name for their way back** ([DEC-020](engineering/DECISIONS.md), D-084). `alpha` and `beta` each call theirs to `sample.node` `notes`: right, in every order and on or off, as
  `sample.node.alpha.notes` and `sample.node.beta.notes`. K07b and K08b judge the whole name. This row adds no rule, and hands over the structures of all modules together.

## Depends on

K08b (`Graph`, `check_waits`, `link_at`), K08a (`Owner`, `Registry`), K07b (`Structure` and its classes, and `whole_name`, which it puts in `schema.py`), K07a (`link_of`),
K06a (`AnyDocType`), K05 (`check_name`, `DefinitionError`), K04 (`Member`). Derived from the imports of the prototype. K08b is the
immediate edge to all of these, and K15a (`Life`, its two classes) is the second. K05.1a gives `carried`. **`After` in the queue becomes K08b, K15a** (DEC-043, 2); K15a is accepted. No gate, actor or table is in a signature, so no edge to K11b, K12a or K09b.
The next rows can rely on: both tuples in the order of the names, DocTypes without added fields, one name and so one namespace for each module, on or off, and a graph without what is off.

## Size, and what isn't there

The prototype has 325 lines in two files, 247 of them code; lifecycles and `plain.py` add some 40. Four public classes. Left out because no consumer asks for it (DP07): an order by dependence, a second graph of all
that is installed, a property for the registry, a list of all faults, a mark for "installed by", places for rights, operations or added fields, and the version of the package.

**Why a version ends at 999999999.** A message names it and `repr` shows it, and Python refuses to show a number of 5,000 digits. K06a takes any revision and shows a long one by its class; here "not int"
would hide what Q11 asks for. A higher end later breaks nobody.

## Tried, and only reasoned

**Tried** in a throwaway prototype on K07b (`a1522fe`, and again with DEC-021 on `e93e577`), 3.12.15 and 3.13.16, with every message above and the example: Q1 to Q31, Q33, Q34 and N1 to N3, the faults of an application in every order of its modules;
one module in 288 orders; 181 wrong objects for Q20; two threads for Q29. Both type checkers and the linter, without exceptions. **Wrong designs, to see that the cases notice them:** optional needs in a circle fail Q22, one graph
of all that is installed fails Q5, only the enabled judged fails Q15 when a module is off, an extended DocType let in fails Q27. For Q28 a function of the test extended `sample.node` by `alpha`, `beta` and `custom` in the
order above: one graph for every order, also after `alpha` got a need of `beta`; by dependence the fields would have moved.

On `e93e577` only what changed was tried: `stores`, `custom`, Q13, Q26, N4 in every order with all on, one off and both off, and N2 in five states. **Tried once more** after DEC-021, 12, on both versions: Q15, Q34 with an optional and a required need, an owner of rows in both, `check_waits` from both places, N1, and that own is asked before null. Wrong designs: the default not asked, or required needs asked too, fail Q34; an `Owner` without a registry fails Q15.

**The limit of that first trial is gone.** It had a stand-in for K08b. K08b has code now, its `may_be_absent` and the order of its rules are as designed, so DEC-019's ground to ask this paper again isn't there.
**Tried a third time,** 1 January 2027, 3.12 alone: K08b's `graph.py` (`41d9f73`) and K07b's `structure.py` and `schema.py` (`d133dca`) on the core of `a626601`, with a throwaway `Module`, `Adds` and `Assembly`. Every answer
in [the cases written out](kernel-plan/evidence/K19a-cases.md) comes from that run, but for A26 (imported there, not installed), A30, the new process of A21 and what type checkers say. It is evidence for the paper, not for the row. **Only reasoned:** Q32.
**Tried a fourth time,** after the review, 3.12.15 and 3.13.16, on K07b's tree with the change that K08b gets: A9, A15b, A60 to A60c, A63 to A72, what a kind is asked, and the whole table of roads above.

## What may come in

By DEC-026 (6), before the first test: the rules above against the shared list, `tests/units/lets_in.py`. The table settled open cells, and stays for that. **It is no longer crossed in the tests** (DEC-030, 1): a test asks each
cell once, with an example that tells it from its neighbour. What the table left open is [decided in the evidence](kernel-plan/evidence/K19a-table.md).

| From the list | A `Module`, a `Needs` | An `Assembly` |
|---|---|---|
| `HOW_MANY` | needs, DocTypes, structures: none to three, in every order, one value. A need twice or three times: `must need sample once`; a DocType: `must be there once` | modules none to three, in every order, one result; so for `enabled`. A module twice or three times, the same object, equal, or another version: `sample: must be installed once` |
| `LIKE_NAMES`, `LIKE_SOURCES` | four modules. A need of `a` is none of `ab` | they stand as `A`, `a`, `ab`, `ba`. `ab` on says nothing of `a`; `A` enabled where only `a` is there: 2a |
| `SOURCES`, `ADDED_ONLY` as names of modules | each is taken but `custom`; `tenant` and `version` are kept free for fields only | `presence("custom")` is `ABSENT` |
| `KEYS`, `LIKE_KEYS` | each by the module before its point. `crm` owns `crm.point` and `crm.points`, not `xcrm.point` or `Crm.point`: `crm: must not own Crm.point` | a link to `crm.points` where only `crm.point` is there: 6 |
| `doctypes()` | plain, revision 2, 9, 10 and the other class: taken. The five extended ones: `sample.node: must come without the fields of hr` (or `custom`). Two of them all: `must be there once`, told first. A structure is about the very one that is brought, or its equal; every other form: `must bring the sample.node that it describes`. The other end of a way back may be of any revision and class, which K08b judges, and never extended: 1a | what is there and what others say of it: the next table |
| `schemas()` | `name` alone is taken; both others: `must come without the fields of custom, hr`, whatever their order | can't come: 1a |
| `links()` | taken in all three forms. Their class is K08b's | 6: quotes in a function are refused also while the target is absent, but for a record that stands directly in the function and names itself, which is right (K08b); at the top level once it is there and is another class |
| `refs()`, `IDS` | as the default of a link: taken with a required need, refused with an optional one, whatever the ID. That there is such a record isn't asked | the same |
| `VALUES`, `states()`, `KINDS` | as defaults and kinds of fields: taken, and nothing is asked of them. As an argument: `1` is a version and `True`, `1.0` aren't; `0` is no `stores` and no `optional` | as `installed` only a tuple, as `enabled` only a frozen set. The names in it are names: `""` or `"a b"` gives `enabled: must be a frozen set of names` |
| `MOVES` | only inside a `Lifecycle`, which K15a has judged | can't come |
| `allowed_kinds()`, actors, contexts, places, memberships | can't come: no signature takes one, and a module says none (K05.1c, K16d). Shown by the table of signatures alone: a test of 0.3 doesn't import 0.4 (DEC-038) | can't come: an application is the same for every person and tenant. Who may switch: K19c |

**What `alpha` needs of `measure`,** in every order of the modules; `measure.point` is there in revision 1 or 2:

| `measure` | Optional need | Required need |
|---|---|---|
| on | version asked (3b); the link is active | the same; the link may be of any form |
| installed, off | version asked; inactive | `alpha` on: 3c. Both off: right |
| absent | version not asked; inactive | 3a, `alpha` on or off |
| there, on or off, and `alpha` describes it in the other revision | 6: `measure.point: must be described in revision 2, not 1`, first that of `measure`; with `alpha` off too | the same |
| absent; `alpha` and `beta` describe it alike | right | – |
| absent; one says revision 1, the other 2 | 6: `measure.point: must be described in one revision, not 1 and 2`, also with one or both off: the limit of DEC-020 | – |

**The list lacks, for this row:**

| Example | Rule |
|---|---|
| versions of modules and ends of needs, 1, 2, 9, 10 and 999999999: numbers, not text | the two numbers of a `Needs`, the version of a `Module`, 3b |
| a link in each form that waiting asks about: null or not; without a default, with null, with a reference | the link to an optional need |
| structures: `Owned`, `Tree`, `Reverse`, each once, twice, and about another form; the other end of a `Reverse` extended | those about structures |
| modules: without DocTypes, on, off and absent; needs in a circle of two and three, with one who only leads to it | 2a to 4, and what a circle is |
| texts that are no names | 1b |

## Tests

`tests/units/test_module.py`, `tests/units/test_assembly.py`, `tests/typing_assembly.py`, `tests/refused/assembly_wrong.py`: [the cases written out](kernel-plan/evidence/K19a-cases.md) under their own numbers, with exact messages,
and each pair of neighbouring rules. Q32 in `tests/outside`. Every assembly of a test is made by one helper, so that the `custom=()` of K19b changes one line.

- **What the table of signatures needs** (DEC-033): `tests/units/row_k19a.py`, one table for `module` and one for `assembly`, written from this paper. A right use goes through `gives`, a refusal through `said` or `refuses`.
- **The list below is tested line by line** (DEC-034, 2), and one blind measure comes at the end (DEC-035).
- **The files import nothing of a later release** (DEC-038): no actor, context or place.
- Tests hold the exact words. **A user is promised less** (DEC-041, 3): that it is a `DefinitionError`, its `setting`, and which fault comes first;
  and by DEC-043, 4, that the names of all with a part in a fault are in its text. Never the words around them. `setting` holds the first name only.

## What it must never do

Each line is an effect that a wrong program could have, with the case that would show it.

| | Never | Shown by |
|---|---|---|
| 1 | something takes part that the host didn't hand over: an installed package, a module of another assembly, one that was imported | A1, A26, A30 |
| 2 | a module is on because it is there, or what is off looks absent | A4 to A6 |
| 3 | the graph holds a DocType or an active link of what is off | A5 |
| 4 | the order of modules, needs, DocTypes or structures shows in a result or a message | A9, A42 |
| 5 | a missing, unfit or disabled module that is needed passes, or is taken for "absent" | A31 to A36 |
| 6 | a fault of a module that is off waits until somebody switches it on | A35, A46, A50 |
| 7 | an optional need makes a circle | A7 |
| 8 | one of two modules with one name is chosen | A39, A40 |
| 9 | a name that is only like another stands for it | A11, A12, A38, A58 |
| 10 | a module brings or describes a DocType of somebody else, or its fields under his name | A43, A47 to A49 |
| 10a | **a field that one application added, or its default, can be read in another** by what a module hands over | A47, A63 to A66; B10, B10a and B10b of K19b |
| 11 | a link that can't wait goes to what may be absent, or a reference isn't seen as a link | A51 to A53, A70 |
| 12 | only some of those with a part in a fault are named | A32, A34, A41 |
| 13 | after a refusal there is half a result, or an older application has changed | A27, A28 |
| 14 | a part of a finished application is replaced without judging the whole | A29 |
| 15 | a kind is asked, a file or the clock is read, or a default is shown | A25 |
| 16 | a fault of K08a, K07b or K08b is said in other words | A43 to A46 |
| 17 | a right, an actor or a tenant is asked, or "not allowed" answered (CP06) | the table of signatures |
| 18 | two lifecycles for one DocType, one about an older revision, or none at all, pass in silence | L4 to L10 |

## Lifecycles

**Decided by [DEC-043](engineering/DECISIONS.md), 2.** Two modules could each give a lifecycle for one DocType, or one about an older revision, and nobody would notice. `Graph` can't: it knows no modules and no lifecycles. K19b doesn't
own it: a lifecycle adds no field. K14b would be too late: it sees one DocType, not who said what. **So K19a owns it,** by its own rule that a module describes only what it brings (CP03): then two modules never get to say it about one DocType,
and no rule between modules is needed. One part of `Module`, judged after the structures, so told to the author:

| Rule on `lives`, in this order | Otherwise `DefinitionError` |
|---|---|
| a tuple of `Lifecycle` and `NoLifecycle` | `sample: must have a tuple of lifecycles` |
| each is about a DocType that it brings, equal to it, so of the same revision | `alpha: must bring the sample.job that it describes`, the words for structures |
| one for each | `sample.job: must have one lifecycle` |
| none is forgotten | `sample.node: must have a lifecycle, or NoLifecycle` |

The last is K15a's "said, not forgotten" (CP07): a forgotten one would leave the state an ordinary field that anybody may change. `Assembly` gets nothing: K14b and K15b read `lives` in `enabled`, and find the DocType by key, revision and record, as K08b does, since there it may have added fields.
DocTypes and lifecycles stay two lists, so that a forgotten one shows. Declined: another module, or the customer, giving a lifecycle for a DocType of somebody else: no consumer (DP07), and a second owner of one fact.

## What changed since the design was accepted

Accepted at `e0516c4`. No rule or message of the accepted text went away or got wider. **Stricter:** lifecycles, the two new lines against extended DocTypes, and references.

| Change | By |
|---|---|
| K08b is there, with code; the stand-in and its limit are gone | `work/k08b` |
| `check_name` is of K05, and `whole_name` comes with K07b's change of `schema.py` | the code |
| `CUSTOM` is made here, where it is needed first, and not in K19b | the rule of 1a |
| the list of what may come in is no longer crossed; examples of access aren't imported; rules are named, not line numbers | DEC-030, DEC-038 |
| the table of signatures, uses as claims, the list "never" | DEC-033, DEC-034 |
| what a user is promised of a refusal | DEC-041, 3 |
| `lives`, and K15a as a prerequisite | DEC-043, 2 |
| the other end of a `Reverse`, and what a setting or a default holds, come without added fields | DEC-043, 5 |
| a reference in an own DocType is a `Link`, told to the author | DEC-043, 1 |
| the names in a refusal are promised, the words aren't | DEC-043, 4 |
| corrected: who owns rows may stand in the same module, as in K07b's own example; a record that stands directly in a function may name itself in quotes, as K08b says | the review |

## Impact

| | Files | Owner |
|---|---|---|
| New | `module.py`, `assembly.py`, `plain.py` (`sources_in`, for these two rows only and not promised), the tests above, `tests/units/row_k19a.py` | the builder of K19a |
| Shared, a line or two each | `tools/architecture.py` (`UNITS`), `tools/assurance.py` (`OWNERS`), `tools/check.py` (`TYPED`), `tests/units/test_rows.py` (`ROWS`) | the coordinator joins them |
| Not touched | every accepted module; no expectation of an existing test changes | – |

Waits for the acceptance of K07b and K08b, and for K08b's `link_at`. Side by side with K19b: [there](K19b-extension.md#impact-and-what-can-be-built-side-by-side).

## Nothing left to decide

[DEC-043](engineering/DECISIONS.md) took the recommendations on lifecycles and on the names in a refusal. **Not in this row, nor in K19b:** a module that names a way back on another author's type by its key alone (DEC-043, 6). The graph's `pointing_to` already shows which links end there. A form for it only adds, and waits for a module that needs it.

## Accepted when

The row K19a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of [DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
