# K19a · Independent cases before the design

Author: Claude (Opus 5.6), as early reviewer, 31 December 2026, 06:37 WAT and after. Read: `dotmac_core` main at `4c70c8a`, K07b at
`a1522fe`, the K08b design at `01696b9` (it has no code yet). Drafts called `K19a-assembly.md` and `K19b-extension.md` existed already.
I saw their file names and nothing of their text or history. Two hints did reach me from papers I had to read: the roadmap's route
"K08b → K19a → K19b", and K08b's remark that K19a says what may be absent by `Needs(optional=True)`.

**These are predictions, not acceptance evidence.** Differences with the design are settled in its own paper; this text stays as it is.

## The outcome

An application is put together from the modules that the host hands over: each says its name, its version, what it needs, its DocTypes and
structures, and the namespace of its migrations. The result is one unchangeable value with the registry and the graph, and it says of every
module whether it is absent, installed or enabled; the same modules give the same result in every order. If anything doesn't fit there is no
result at all, and one `DefinitionError` names every module that has a part in it.

**The consumer** is the host that assembles, in code, with nothing but the core and the module packages. After it: K19b (adds fields to this
result), K09b (needs the namespaces, also of what is disabled), K13a and K16a (ask which modules are enabled), K19c (makes a new one to switch).

## What the row must leave out

K19a judges what is said and stores, runs and grants nothing. Fields that one module adds to another's DocType, who may be the source of a field, a link to a
module that isn't among one's needs, a provider bound twice, and one extension in one assembly only: **K19b**. Switching a module in a
running application, the right to do so, the record of it, and work that is pending: **K19c**. Running, ordering or checking migrations and what a
namespace must be for the database: **K09b**, upgrades **K09d**. Rights that a module asks for: **K13a**. Operations and their handlers: **K16a**. Events: **K18a**.
Lifecycles: **K15a**, **K15b**. Which kinds data may choose: `Kinds`, **K05.1c**. Finding packages, hashes and package versions, and choosing features:
the host's [production plan](../../product-line/PRODUCTION.md) and **K19e**. Whether links, classes and ways back fit is **K08b**'s, two owners
**K07b**'s, double keys **K08a**'s: K19a calls them and says none of their rules again. A manifest with an empty place "for later" for any of these is a fault too (DP07).

## Which rows it must depend on

Derived from the two outcome columns before `After` was opened:

| Row | Why | Reached by |
|---|---|---|
| K08b | the graph is the last step; needs decide its `may_be_absent` | **the one immediate edge** |
| K08a, K07b | the owners and the structures that a module hands over are their types | K08b |
| K07a, K06a, K04 | links, DocTypes, the rule for a name, and the order in `Schema.extended` | K08b |
| not K11, K12a, K13a, K15a, K16a, K09b | nothing in the outcome needs an actor, a right, a state, a handler or a table | – |

**Compared with the queue: no difference.** `After` says K08b. The impact report has the same rows, and what stands under them, above K19a, and K19b directly below it. Three remarks:

1. The row isn't ready for building: K08b has no code, K07b is in review, and six rows above are held open by D-073 (G4 only). Designing may go on.
2. If the design puts lifecycles into the manifest, K15a becomes a missing edge: K08b doesn't lead to it. Kinds would add none.
3. K11a, K11b and K12a say that "K19" decides which entry, gate and place gate an application has. No K19 row says it. See question 8.

## Cases

Modules as in [T02](../TESTS.md): `sample`; `measure`, which needs `sample`; `separate`, which needs nothing. All at version 1, enabled, each with a namespace of its
own, unless said. **"Refused"** is always one `DefinitionError`, no result, and everything made before as it was. **†** rests on a recommendation below.

### Accepted

| | Situation | Expected | Forbidden | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| Q1 | no modules | an application with an empty registry and graph; asking for any module says absent | a hidden module, or an error for "nothing" | takes the first module as the base | unit test; the wheel alone | CP05 |
| Q2 | `sample` alone; `separate` alone | works; a value for `measure.point` is an `UnknownField` | a demand for `measure` | a fixed list of known modules | unit test | CP04, CP05 |
| Q3 | `sample` and `measure`; then with `separate` too; every order, every order of needs, DocTypes and structures | equal results, one hash, one `repr`, the same order in everything that can be read | any trace of the order given | sorts the modules, not what they bring | all orders, compared as a whole | CP06 |
| Q4 | the same call with `measure` left out, installed but not enabled, and enabled; `sample` has an optional need of it | three results that differ, and each says which | "disabled" shown as "absent", or its DocTypes offered as usable | switches off by leaving out of the input | one test with the three side by side | CP07 |
| Q5 | `measure` in `sample`'s optional needs, and absent | right; the link is in `inactive`; once `measure` is there, the same declarations give it in `links` | a warning, an invented target | an optional need only silences the error | unit test | CP05 |
| Q6 | a module without DocTypes and without a namespace | it is there, with its version; it can be needed | dropped because it brings nothing | finds modules by their DocTypes | unit test | CP05, CP07 |
| Q7 | version at the lowest and at the highest supported number; 9 and 10 beside each other | right | 10 taken as lower than 9 | compares versions as text | both ends, and one beyond each | CP05 |
| Q8 | `app` and the look-up `registry[Node].doctype` | still a `DocType[Node]` for mypy and Pyright, strict | `Record`, `object` or `Any` on the way through | keeps everything in one untyped dictionary | a typing file and a refused file | CP10 |

### Refused

| | Situation | Expected | Forbidden | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| Q9 | `measure` alone | names `measure` and `sample`, as a **missing module** | `measure` partly there; K08b's "must have its target", which tells the link and not the cause | builds the graph first and lets it complain | exact message; also for a need **without any link** | CP05 |
| Q10 | two modules need an absent `sample` | names all three | only the first that was met | stops at the first | exact message in every order | CP07 |
| Q11 | `sample` in version 1, `measure` needs 2 to 3 | names both, what is there and what is supported | a silent upgrade, or going on | only looks whether the name is there | exact message, below and above | CP05, CP08 |
| Q12 | needs go round: two modules; three; one more that only leads into the circle; two circles | names all in the circle, not who leads to it; of two circles always the same one | an endless walk; a message that depends on the order | reports the edge where it noticed | exact message in every order | CP05 |
| Q13 | three modules with one namespace for their migrations | names the namespace and all three | naming two; the last one wins | a dictionary by namespace | exact message in every order | CP03, CP09 |
| Q14 | one module twice: the same object, another version, other contents | refused by its name, before anything else is asked of it | taking the newer one | a dictionary by name | exact message | CP03 |
| Q15 | `measure` brings `sample.extra`; one key or one class in two modules | the message of K08a | a second rule with other words | repeats K08a's rules | K08a's exact words | CP03 |
| Q16 | a module that needs itself; one need said twice, also as required and optional; an empty range; version `True`, `"1"`, `0` | refused when declared, naming the module | choosing one of two contradicting needs | judges needs only when they fail | exact message | CP02, CP07 |
| Q17 | the host enables `measur`, which isn't installed | names it as not installed | passing over it | intersects the two sets | exact message | CP07 |
| Q18 | the host says nothing of the state of an installed `measure` | refused, or "not enabled" by a written rule; never enabled | enabled because it is installed | installed means active | exact result | CP07, DP10 |
| Q19 | `measure` enabled, `sample` installed and **not** enabled | names both, and says that it is not enabled; other words than Q9 | "missing", which sends the reader to install what is there | knows only "there" and "not there" | the two messages side by side | CP05 |
| Q20 | a list, a set, a class, text, `None`, a look-alike, a reference to something gone, a number of 5,000 digits, in every place | `DefinitionError`, never Python's own | any other exception | trusts what the annotation says | one table over all places (D-020, D-064, D-068) | CP02 |
| Q21 | two faults of different rules at once, in every order | always the same first one, by a written order | the order given decides | judges module by module | every pair of neighbouring rules | CP07 |

### Shown only when the parts are used together (lesson of D-080)

Each part alone passes here; only the whole application shows the fault.

| | Situation | Expected | Forbidden | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| Q22 † | `measure` **requires** `sample` (T02), and `sample` has an **optional** link and need to `measure` (the example of K08b). Both installed | **right**, link active; `sample` alone right too, link inactive | "needs go round" | counts optional needs in Q12. The plan's own two fixtures could then never stand in one application | one test with both, in both orders | CP05, CP10 |
| Q23 | `alpha` needs `measure` optionally, `beta` **requires** it, `measure` is absent | names `beta` and `measure` | accepted, since `alpha` said it may be absent | one common set of "may be absent", asked first | unit test, both orders | CP05 |
| Q24 | `sample` needs `measure` optionally and links to `measure.pont`; `measure` is enabled and has **no DocTypes** | refused by K08b: the target isn't there | the link turns inactive in silence | gives K08a only owners that have DocTypes | through the whole assembly, not on the graph alone | CP07 |
| Q25 | an optional need of `measure` 2; version 1 is enabled | refused as in Q11 | treated as absent, so that all links to it turn inactive | filters by version first, then looks who is there | unit test beside Q5 | CP05, CP07 |
| Q26 † | a **disabled** module has the same namespace as an enabled one | refused as in Q13: its stored rows are still there | accepted until somebody enables it | judges only what is enabled | both states of each | CP08, CP09 |
| Q27 † | `sample` hands over `sample.node` **already extended** by the source `measure`, and `measure` is absent. K08a and K08b take it: tried on main for K08a | refused, naming `sample.node` and `measure` | `measure.point` is a known field without `measure` (against T02) | relies on K08a and K08b to see it | unit test, and Q2 on the result | CP03, CP05 |
| Q34 † | `sample` needs `measure` optionally, but its link there can't be null, or has a reference as its default. `measure` enabled; then installed and **not** enabled | right; then refused by K08b, which judges both only while the owner is absent | the second one passes, with a link to something switched off | judges the graph of all that is installed once, and filters it for what is enabled | the same modules in both states, K08b's exact words | CP05, CP07 |

### Order of extensions, isolation, failure and proof from outside

| | Situation | Expected | Forbidden | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| Q28 † | **G12 of K08b.** `alpha` and `beta` each add `near` to `sample.node`; given in both orders; then `alpha` gets a need of `beta` | one schema order, one graph, one first fault, all three times. Tried on main: the two orders of `extended` aren't equal, so somebody has to fix it | an order that follows the input, or that changes when a need is added | extends in the order of loading, or in the order of dependence | here: the written order, and Q27. With real contributions: K19b, under the same number | CP06, CP08 |
| Q29 | two applications in one process: `measure` enabled in one, not in the other; a third with another module called `sample`, with other classes under the same keys. Made in turns, and in two threads | each as if it were alone; all three equal to what they were | shared state, a cache by name or key | a global registry; a module that enters itself when imported | compare each with one made in a new process | CP06, CP10 |
| Q30 | afterwards: change every attribute of the result and of a manifest; `replace` on both; go on using a list that the program built the input from | impossible or refused; a `replace` never gives a result that wasn't judged | a result with new modules and the old graph | a data class with derived fields that `replace` keeps | `assert_fixed`, `replace` on both versions of Python (D-035, D-049) | CP02 |
| Q31 | a fault in the very last step, a dangling way back in the last module, while an application of the same manifests exists | no result; the old application and the manifests as they were; the corrected input then works | a half-made object that can be reached; a manifest marked as used | fills an object step by step and judges at the end | compare before and after; make it again | CP09 |
| Q32 | a module in a **package of its own**, built against the frozen wheel: installed but not handed over; handed over; then a second assembly without it | absent; there; absent. The core's files are unchanged | the core searches the environment, reads entry points or imports by name | installing is enough to take part | `tools/outside.py` with one more package, both type checkers, wheel hash before and after | CP04, CP10 |
| Q33 | a kind that counts its calls, in every module | none asked; nothing read or written | defaults judged again | makes the DocTypes anew | as K08a G7, K08b G11 | CP09 |

**The discriminating case is Q22.** It needs K08b's example and T02's module at once, and a careful design can miss it: "a dependency cycle is refused" sounds
complete, and every test of cycles alone passes.

## Questions, and what settles them

Settled by the plan: a wrong composition is a `DefinitionError` (TRUST 2). One fault is told, the lowest by a written order, as in K08a and
K08b; collecting all faults is the [host tool's](../../product-line/VARIABILITY.md#validation-order-and-diagnostics). "Installed" means handed over by the host: the core does no
input or output and grants nothing for being installed (ARCHITECTURE). Without a full result there is none (ARCHITECTURE, `Registry`).

Left open by the plan; each is within the architecture, so the coordinator's:

| | Choice | Options | Decided by | Recommended |
|---|---|---|---|---|
| 1 | Do optional needs count in a circle? | (a) required ones only; (b) all needs whose target is there | T02 and K08b's example must stand together; CP05 | **(a).** Then no order of modules by dependence is promised. That tables may point both ways is a note for K09b |
| 2 | Who adds the fields? | (a) K19a fixes the order and refuses a DocType that arrives extended, K19b adds the fields; (b) K19a adds them | K19b's row owns extending and the source; one owner per operation (G1, CP03) | **(a).** With (b) a field could enter before anybody judges its source |
| 3 | Which order of extensions? | (a) by the name of the source, as Python orders text; (b) by dependence, then name; (c) said by the host | DP03, CP08: a schema's order is that of columns | **(a).** (b) moves columns when a need is added; (c) brings the input order back. (a) also covers a source that is no module, such as `custom` |
| 4 | What is a version? | (a) a whole number from 1 for the contract, a need gives lowest and highest; (b) three numbers; (c) the package's version | DP03, DP06; no dependencies in the wheel; K06a's revision is such a number | **(a),** both ends said (CP07). Package versions stay with the production plan |
| 5 | Is the namespace the module's name? | (a) always; (b) said by itself, none for a module that stores nothing | the row's own refusal: with (a) two modules can never share one, so it couldn't be tested | **(b).** Further rules, such as length or two names that differ by capitals only, are K09b's |
| 6 | What is judged of a module that isn't enabled? | (a) nothing; (b) all: names, versions, namespaces, needs that are at least installed, and its graph | integrity of stored rows comes first in the hierarchy; K08b refuses a wrong name "when the module is installed"; DEC-010's limit speaks of installed too | **(b).** An enabled one also needs its required modules enabled. The graph is judged twice, of all that is installed and of what is enabled (Q34). So switching (K19c) meets no fault but those that K08b sees by absence. Loosening later breaks nobody, tightening would |
| 7 | State not said by the host (Q18) | (a) refuse; (b) not enabled | CP07 | either, if written; **(b)** where the host names the enabled ones, since that says the rest |
| 8 | Which row says which entry, gate and place gate an application has? | K19a, K16d, K19c | K19a has no edge to K11b or K12a. K16d already refuses a missing mandatory binding (C15) | **K16d;** K19a's paper says "not here". The coordinator corrects the word "K19" in the three papers or the queue |
| 9 | Order of the rules | – | the cause before what follows from it (Q9) | input; modules once; needs: missing, version, not enabled; circles; namespaces; then K08a, K07b, K08b |

**Nothing for the owner:** no choice here revises the architecture, costs money or publishes anything.

**When this prediction must be asked again:** if K08b's code differs from `01696b9` in `may_be_absent` or its order of rules; or if question 1, 2 or 6 is decided
otherwise: then Q22, Q26, Q27, Q28 or Q34 changes.

## Prevention line for DEC-009

```text
DEC-009 / a prerequisite needed by a paper but missing in the queue, since nobody derived it before comparing / K17a → K12a, K11a → K06b / the reviewer derives
the inputs from the outcome before opening After; owner: coordinator / verifier: the independent reviewer of the K19a design / next case: the K19a design, where
its own "Depends on" must again equal K08b and what stands under it, and then the import check at its first code; expected signal: lifecycles or gates in the
manifest show as a missing edge / observed here, 31 December 2026: derived K08b, queue K08b, no input or consumer missing. Weaker than independent, since
the roadmap had shown the route before. Beside it one handoff without a row, question 8. Pending until K19a is assigned for building
```
