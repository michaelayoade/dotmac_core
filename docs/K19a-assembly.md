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
list of the [independent cases](kernel-plan/evidence/K19a-qa.md), and I agree with it. Those cases are a part of this specification; the table below says where it differs. **One thing is added:** nobody had the rule that a module describes
only the DocTypes that it brings (CP03). Without it `measure` could make the rows of `sample` owned, and so change what deleting does there.

## Used from outside

```python
class Node(Record):  # in the package of sample
    last: Declared[Ref[Record] | None] = field(
        Nullable(Link("measure.point", Ref[Record])), default=None
    )

NODE = define("sample.node", 1, Node).doctype
SAMPLE = Module(
    name="sample", version=1, stores=True, doctypes=(NODE,),
    needs=(Needs(module="measure", lowest=1, highest=2, optional=True),),
)

class Point(Record):  # in the package of measure, which imports that of sample
    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))

POINT = define("measure.point", 1, Point).doctype
MEASURE = Module(
    name="measure", version=2, stores=True, doctypes=(POINT,),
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
| none arrives extended (DEC-019) | `sample.node: must come without the fields of alpha, measure` |
| its structures are a tuple of the three classes of K07b | `sample: must have a tuple of structures` |
| each is about a DocType that it brings, equal to it; for a `Reverse` that is `source` | `measure: must bring the sample.item that it describes` |
| **who owns its rows (`Owned`) is in a module that it needs always,** the lowest first: `Owned` forbids a link that can be null, so the need is what its author can change | `beta: must need measure, not optionally, since beta.li.near says who owns each row` |
| **any other link to a module that it needs optionally** can be null, and has no reference as its default; the lowest module first, then the lowest link | `sample.node.near: must be optional, since measure may be absent`; `sample.node.near: must not have a reference as its default, since measure may be absent` |

In a `Module` they are judged in this order: name, version, `stores`, needs, DocTypes, structures, owners of rows, links; what K19b adds has its place in the list there. **1b and on: the application.**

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
them. It covers a source that is no module, such as `custom`. Here nothing adds fields, so there is no code for it; the rule against extended DocTypes makes sure that no other road exists.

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

K08b (`Graph`, `check_waits`), K08a (`Owner`, `Registry`), K07b (`Structure` and its classes), K07a (`link_of`), K06a (`AnyDocType`), K04 (`check_name`, `whole_name`, `Member`), and `DefinitionError`. Derived from the imports of the prototype. K08b is the one
immediate edge, and leads to all others. **Equal to the queue:** `After` says K08b. No lifecycle, gate, actor or table is in a signature, so no edge to K15a, K11b, K12a or K09b.
The next rows can rely on: both tuples in the order of the names, DocTypes without added fields, one name and so one namespace for each module, on or off, and a graph without what is off.

## Size, and what isn't there

The prototype has 325 lines in two files, 247 of them code; that is what I expect, with four public classes. Left out because no consumer asks for it (DP07): an order by dependence, a second graph of all
that is installed, a property for the registry, a list of all faults, a mark for "installed by", places for rights, lifecycles, operations or added fields, and the version of the package.

**Why a version ends at 999999999.** A message names it and `repr` shows it, and Python refuses to show a number of 5,000 digits. K06a takes any revision and shows a long one by its class; here "not int"
would hide what Q11 asks for. A higher end later breaks nobody.

## Tried, and only reasoned

**Tried** in a throwaway prototype on K07b (`a1522fe`, and again with DEC-021 on `e93e577`), 3.12.15 and 3.13.16, with every message above and the example: Q1 to Q31, Q33, Q34 and N1 to N3, the faults of an application in every order of its modules;
one module in 288 orders; 181 wrong objects for Q20; two threads for Q29. Both type checkers and the linter, without exceptions. **Wrong designs, to see that the cases notice them:** optional needs in a circle fail Q22, one graph
of all that is installed fails Q5, only the enabled judged fails Q15 when a module is off, an extended DocType let in fails Q27. For Q28 a function of the test extended `sample.node` by `alpha`, `beta` and `custom` in the
order above: one graph for every order, also after `alpha` got a need of `beta`; by dependence the fields would have moved.

On `e93e577` only what changed was tried: `stores`, `custom`, Q13, Q26, N4 in every order with all on, one off and both off, and N2 in five states. **Tried once more** after DEC-021, 12, on both versions: Q15, Q34 with an optional and a required need, an owner of rows in both, `check_waits` from both places, N1, and that own is asked before null. Wrong designs: the default not asked, or required needs asked too, fail Q34; an `Owner` without a registry fails Q15.

**Limit:** K08b has no code, and no branch holds its prototype. I used a stand-in for its presence, null, default, revision and way back rules, with its words. So Q24, Q31, N1 and N2 say what K19a hands to K08b, not that K08b
answers so. **Only reasoned:** Q32, and what K08b says about classes. Ask this paper again if its code differs in `may_be_absent` or in the order of its rules (DEC-019).

## What may come in

By DEC-026 (6), before the first test: the rules above against the shared list, `tests/units/lets_in.py` (`06e6751`), `lets_in_access.py` and
`lets_in_place.py` (`f9c6425`). The tests ask every cell with every example. What the table left open is
[decided in the evidence](kernel-plan/evidence/K19a-table.md).

| From the list | A `Module`, a `Needs` | An `Assembly` |
|---|---|---|
| `HOW_MANY` | needs, DocTypes, structures: none to three, in every order, one value. A need twice or three times: `must need sample once`; a DocType: `must be there once` | modules none to three, in every order, one result; so for `enabled`. A module twice or three times, the same object, equal, or another version: `sample: must be installed once` |
| `LIKE_NAMES`, `LIKE_SOURCES` | four modules. A need of `a` is none of `ab` | they stand as `A`, `a`, `ab`, `ba`. `ab` on says nothing of `a`; `A` enabled where only `a` is there: 2a |
| `SOURCES`, `ADDED_ONLY` as names of modules | each is taken but `custom`; `tenant` and `version` are kept free for fields only | `presence("custom")` is `ABSENT` |
| `KEYS`, `LIKE_KEYS` | each by the module before its point. `crm` owns `crm.point` and `crm.points`, not `xcrm.point` or `Crm.point`: `crm: must not own Crm.point` | a link to `crm.points` where only `crm.point` is there: 6 |
| `doctypes()` | plain, revision 2, 9, 10 and the other class: taken. The five extended ones: `sample.node: must come without the fields of hr` (or `custom`). Two of them all: `must be there once`, told first. A structure is about the very one that is brought, or its equal; every other form: `must bring the sample.node that it describes`. The other end of a way back may be any form: K08b | what is there and what others say of it: the next table |
| `schemas()` | `name` alone is taken; both others: `must come without the fields of custom, hr`, whatever their order | can't come: 1a |
| `links()` | taken in all three forms. Their class is K08b's | 6: quotes in a function are refused also while the target is absent; at the top level once it is there and is another class |
| `refs()`, `IDS` | as the default of a link: taken with a required need, refused with an optional one, whatever the ID. That there is such a record isn't asked | the same |
| `VALUES`, `states()`, `KINDS` | as defaults and kinds of fields: taken, and nothing is asked of them. As an argument: `1` is a version and `True`, `1.0` aren't; `0` is no `stores` and no `optional` | as `installed` only a tuple, as `enabled` only a frozen set. The names in it are names: `""` or `"a b"` gives `enabled: must be a frozen set of names` |
| `allowed_kinds()`, `MOVES`, actors, contexts, places, memberships | can't come: no signature takes one, and a module says none (K05.1c, K15a, K16d) | can't come: an application is the same for every person and tenant. Who may switch: K19c |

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

| Example | Line here |
|---|---|
| versions of modules and ends of needs, 1, 2, 9, 10 and 999999999: numbers, not text | 109, 113, 131 |
| a link in each form that waiting asks about: null or not; without a default, with null, with a reference | 121 |
| structures: `Owned`, `Tree`, `Reverse`, each once, twice, and about another form | 118 to 120 |
| modules: without DocTypes, on, off and absent; needs in a circle of two and three, with one who only leads to it | 129 to 133, 140 |
| texts that are no names | 127 |

## Tests

`tests/units/test_module.py`, `tests/units/test_assembly.py`, `tests/typing_assembly.py`, `tests/refused/assembly_wrong.py`: Q1 to Q31, Q33, Q34, N1, N3, N4 and the refused half of N2 under their own numbers, with exact messages, and each pair of neighbouring rules.
Q32 in `tests/outside`. The two modules go in `tools/architecture.py` with the imports named above.

## Accepted when

The row K19a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of [DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
