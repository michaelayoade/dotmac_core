# K19b · Independent cases before the design

Author: Claude (Opus 5.6), as early reviewer, 31 December 2026, 06:57 WAT and after. Read: `dotmac_core` main at `4c70c8a`, K07b at `2ef6e65`, the K08b design at
`111fddb` (no code yet), the K19a design at `7380db5`. A draft called `K19b-extension.md` exists. I saw its file name and nothing of its text or history.

**These are predictions, not acceptance evidence.** Differences with the design are settled in its own paper; this text stays as it is.

## The outcome

A module, or the customer by way of data, adds fields to a DocType that it doesn't own; each such field carries the name of who added it, and nobody can add one in the
name of another. The host gets one assembly in which every DocType has its own fields and those of all that is on, in one order; the declaration, its class and every other
assembly in the process stay what they were. A module that extends, points to or imports what it doesn't say it needs is refused, with the same answer whether the other is on, off or absent.

**The consumer** is the host, and the module whose DocType is extended: it must go on working without knowing by whom. After it: K09a (codecs for every source), K13a (rights on added
fields), K18a, and P4.2, where `tag` adds one text to `decision.placement` in one of two assemblies.

## What the row must leave out

Storing added values, columns, and what happens to rows written before: **K09a**, **K09b**, **K09d**. Who may see or write an added field: **K13a**, **K13b**. Taking it in a request: **K14b**, **K14c**.
Switching a module, and its stored values afterwards: **K19c**, proved in **K19d**. Which kinds data may choose: **K05.1c**. Whether links fit: **K08b**. A name for the way back: **K07b**. Versions, circles,
namespaces: **K19a**. Entry, gate and place gate: **K16d**. Finding packages and hashes: the [production plan](../../product-line/PRODUCTION.md). **Keeping and changing a customer's field definitions: no row has it** (see Faults).

## Which rows it must depend on

| Row | Why | Reached by |
|---|---|---|
| K19a | the module, its needs, what is on or off, both judgements, the order of the sources | **the one immediate edge** |
| K08b, K07b | an added link is resolved, and its field may collide with a way back | K19a |
| K08a, K07a, K06a | the registry of the extended DocTypes; `link_of`; `define(..., schema=)` | K08b |
| K05.1c, K05, K04 | a field made from data; `record_from` and `part_of`; `Schema.extended` | K06a |
| not K11 to K13, K09, K14, K16 | nothing in the outcome needs an actor, a right, a table or an operation | – |

**Compared with the queue: no difference.** `After` says K19a. Below it stand K09a, K13a and K18a, as derived. **Not a clean observation:** a command of mine showed the `After` cell of K19b before I had
derived anything, and the roadmap shows the route too. The row isn't ready for building: K19a and K08b have no code, K07b is in review.

## Cases

Modules as in [T02](../TESTS.md), and `alpha` and `beta`, whose authors don't know each other; both need `sample`. Each says a namespace and is on, unless said. "Adds" is always to `sample.node`.
**"Refused"** is one `DefinitionError`, no result, and all that existed before as it was. **†** rests on a recommendation below. "Tried" means on main's code, with 3.12.

### The outcome, and isolation

| | Situation | Expected | Forbidden effect | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| X1 | one process, four assemblies of the same `sample`: alone; with `measure`; with a customer's `custom.shade`; with both | four schemas; `schema_of(Node)`, `NODE` and `repr` of both as before; an unknown field stays an `UnknownField` in each that lacks it | a field in an assembly that didn't ask for it | extends the class, or keeps a list by key | compare each with one made in a new process; all orders of making; two threads | CP04, CP06 |
| X2 | `alpha` adds `near` as text in one assembly, and as a number in another (its next version) | each judges by its own | the first one wins | a cache by key, or by `DocType.__hash__`, which is equal for both (tried) | a value that only one of them accepts, in turns | CP06 |
| X3 | a record made in one assembly, given to the DocType of the other | refused by `checked` (tried) | it passes since class and key fit | compares the class only | both directions | CP06, CP10 |
| X4 | the DocType out of a finished assembly, handed over in a `Module` for a second one | refused by K19a, 1a | fields that arrive without their module | takes the registry's DocType for the declaration | K19a's exact words | CP03 |
| X5 | the last rule fails while an older assembly of the same modules exists | no result; the older one, the modules and the classes unchanged; a corrected input works | a module marked as used, a half-extended registry | extends while it judges | before and after, compared | CP09 |

### Two authors, each right

| | Situation | Expected | Forbidden effect | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| **X6 †** | **`sample` makes a node from its own fields only, in every assembly it can stand in** | accepted everywhere; what others added is filled in, with `given` false | `alpha` is installed and `sample` can't make its own record any more | judges declarations only; each is right | for every set of modules: the smallest input of `sample` alone, judged by the assembled schema | CP05, CP10 |
| X7 | `alpha` adds `notes`; `beta` names its way back `notes`, or adds `notes` too; `sample` later gets an own field `notes` | right: `alpha.notes`, `beta.notes`, `notes`. Only if `beta` does both is it refused, in K08b's words, which name `beta` alone | refusing `alpha` for what `beta` said | looks at local names | all orders, `sample` in both versions | CP05, CP08 |
| X8 | both add the same record class, from a library that is no module | right, two parts; `part_of(one, "alpha", Notes)` and `"beta"` each give their own | "one class, one key", which is for DocTypes | finds a part by its class | tried for the schema | CP05 |
| X9 | `alpha` and `beta` both add to `measure.point`, need `measure` optionally, and it is absent. Then each made for another revision of it | right: both wait. A contribution says a key, no revision | the two are refused together, though nobody is wrong while `measure` isn't there | names the DocType by an object, and so says a revision and a class of what is absent: the question that K08b still has open | with and without `measure` | CP05, CP07 |
| X10 | a module that an outside author calls `custom`, in an application whose customer has own fields | see question 2; told to that author when he declares it | found by the installer, after values are stored | reserves nothing, or checks only what is on | on, off, absent | CP03, CP05 |
| X11 | **Q28 of K19a with real contributions.** `alpha`, `beta` and `custom` in every order; then `alpha` gets a need of `beta` | own fields, then `alpha`, `beta`, `custom`; inside a part the order of its author; one hash and `repr` | input or need moves a field | extends while loading | all orders | CP06, CP08 |
| X12 | `aaa` is added to an application that has `alpha` and `beta` | it stands before them, so theirs **move by one place**; every value is found by its key | a value read by position | takes DEC-019, 3 to mean that nothing ever moves | order before and after; a note for K09a | CP08 |

### Who is the source

| | Situation | Expected | Forbidden effect | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| X13 | `alpha` brings fields and says they are `measure`'s: in the contribution, in a `Member`, by an extended schema | impossible to say, or refused; the source is always the name of the module that hands them over | a second place where a source is written | takes the source as an argument and compares it | each road; `Member(source=)` is refused by K04 (tried) | CP03 |
| X14 | data claims the source `measure`, while `measure` is **on, off and absent** | refused all three times, with the same words | taken while it is absent, so that `measure.point` holds a customer's values when the module comes | refuses only the names of modules that are there. `extended("measure", ...)` alone takes it (tried) | three states | CP02, CP03 |
| X15 | one source adds twice to one DocType: two contributions, the same one twice, data twice | refused, naming `sample.node` and the source | the last one wins, or both are joined in the order given | a dictionary by DocType | exact message, both orders | CP03, CP07 |
| X16 | `sample` adds to its own `sample.node` | refused: such a field belongs in the record | `sample.node` with a field `sample.extra` (`extended` takes it, tried) | only asks whether the module is among the needs, and allows itself | exact message | CP03, DP03 |
| X17 | `alpha` adds to `sample.nod`; to `sample.node` where it doesn't need `sample`; to `sampel.node` | refused: not there; no need of `sample`; no need of `sampel` | the field disappears in silence | an unknown target counts as absent | exact messages; the second in every state of `sample` | CP05, CP07 |
| X18 † | a customer's field of kind `map.point`, and the host's `Kinds` don't offer it | `UnknownKind`, and no assembly without the field | the assembly is made and leaves the field out | skips what it can't build | through `Kinds.build` | CP07 |

### Links and needs

| | Situation | Expected | Forbidden effect | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| X19 | **N2 of K19a.** `beta` links to `measure.point` and says no need: `measure` on, off, absent; `beta` on, off; the link required, or null; another module needs `measure` optionally, or nobody does | refused in all of them, one message that names `beta`, the field and `measure`, before K08b is asked | "must have its target", or taken because of the other's need | judges what the graph shows, or uses the common `may_be_absent` | all 24, exact message | CP05, CP07 |
| **X20** | **an added link belongs to who added it.** `beta` adds `near` to `sample.node`, pointing to `measure.point`. (a) `sample` needs `measure`, `beta` doesn't. (b) the other way round | (a) refused, naming `beta`; (b) right | (a) taken, (b) refused | asks the needs of `start.key`, which says `sample`; the source is in `by` | both, beside X19 | CP03, CP05 |
| X21 | `beta` needs `alpha`, `alpha` needs `measure`; `beta` links to `measure` | refused: a need isn't inherited | `alpha` drops its need later, and `beta` breaks | follows the needs of needs | exact message | CP05 |
| X22 | `beta` adds a link to a DocType of its own, or of `sample` | right: its own needs no need, and `sample` it needs already | a demand that a module needs itself | asks every target alike | unit test | CP05 |
| X23 | an added link to an optional `measure`: on, off, absent; then with a reference as its default, or never null | in `links`; `inactive`; `inactive`. Then right, refused, refused, in K08b's words | judged once, and filtered afterwards | Q34 of K19a, solved for own fields only | three states, through the whole assembly | CP05, CP07 |
| X24 | the way back of an added link | none can be named: K07b takes own links only, and K19a only a `source` that the module brings (tried). `pointing_to(POINT)` shows it, as `beta.near` | a second road for a name | takes the first part of the DocType's key: `sample.nodes` for `alpha` **and** `beta`, D-084 again | K07b's words; `pointing_to` | DP07, CP03 |
| X25 | Python: `beta` imports the package of `measure` without a need, also inside a function; imports it when it loads, with an optional need; imports a library that is no module | refused; refused; right | the claim that the assembly sees imports | looks at `__module__` of what was declared | a check of the source, with each as a refused file; `beta` installed with only what it says | CP04, CP05 |

### Off, absent, compulsory, upgraded

| | Situation | Expected | Forbidden effect | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| X26 | `measure` off, then absent, and values of `measure.point` are stored | off: not in the DocTypes that are on, `UnknownField` in a request, and still to be read in what is installed, so K09a knows what the column is. Absent: nothing is known, and nothing claims it | "off" looks like "absent", and a store would take the column for a stranger's | drops what is off before anybody can see it | the three states side by side | CP07, CP08 |
| X27 † | `alpha` adds a field that must be given: without a default; with null allowed and no default | refused when it is declared, naming the field: must have a default | X6 fails for every caller of `sample`, and a row made while `alpha` was off lacks it for good | "K04 allows it" (tried: `IsMissing` for both) | exact message; each of the four declarations of T01 | CP05, CP07 |
| X28 | a fault in a contribution of a module that is off | refused, as if it were on | found when somebody enables it | extends only what is on | K19a's rule 6, with a contribution | CP08 |
| X29 | `sample` goes to its next version: an own field `point`; the DocType gone; a version outside the need of `measure` | right beside `measure.point`; refused as in X17; K19a's 3b | the extension is dropped with a warning | compares revisions that nobody promised | three versions | CP08, CP10 |
| X30 | `measure` changes its fields, and `sample.node` stays in revision 1 | two different schemas, and one can read which version of `measure` each has | revision 1 taken as proof of the same fields | keys a codec by DocType and revision. Tried: same revision and hash, not equal | both assemblies side by side; a note for K09a | CP08 |

### Only with the parts together (D-080), types, and from outside

| | Situation | Expected | Forbidden effect | A wrong design that it catches | Evidence | Principle |
|---|---|---|---|---|---|---|
| X31 | `sample`'s structures say the plain `NODE`, the registry has the extended one | right (K08b, G8) | a module must know who extends it | builds the structures anew | one assembly with an owned row, a tree, a way back and two sources | CP05 |
| X32 | `sample`'s own code: `NODE.checked(...)`, or `Node(name="a")` given to the assembled DocType | both refused (tried). There is one public road: the DocType of the assembly, and `record_from` with its schema | the module works alone, and fails with the first extension | hands out the DocType, and never uses it | X6 written as a module's own code, in a package outside | CP10 |
| X33 | both type checkers, strict | `registry[Node].doctype` is `DocType[Node]`; `part_of(one, "measure", Near).point` is a `Point`; `values_of(one).read("custom.shade", str)` is `str` or null; no cast, no `Any`. `one.point` and `Node(point=...)` are refused (tried) | the claim that a value given by its key is checked before it runs | a result typed as `Record` | a typing file and a refused file | CP10 |
| X34 | `part_of` for a source that is off | `DefinitionError`; the program asks `presence` first | null, as if nobody had filled it in | one answer for "empty" and "not there" | unit test | CP07 |
| X35 | `alpha` in a package of its own, built against the frozen wheel; in one of two applications | there in one, unknown in the other; the core's files unchanged | the core searches, or has a list of extenders | installing is enough | `tools/outside.py`, both type checkers, hashes | CP04, CP10 |
| X36 | a list, a class, text, `None`, something gone, a look-alike in every place; a kind that counts its calls | `DefinitionError`; none asked beyond what K04 asks when a part is added | Python's own error | trusts the annotation | one table | CP02 |
| X37 | two faults of different rules at once, every order | always the same one | the order given decides | judges module by module | each pair of neighbouring rules | CP07 |

**The discriminating case is X6.** Every declaration is right, the graph is right, every refusal of the row is there, and still `sample` can't make its own record as soon as a
stranger adds one compulsory field. It is D-084 without a name: here the two authors meet in a demand. Tests about declarations never see it, because it needs a record. X20 is the second one.

## Questions, and what settles them

Settled already: the order (DEC-019, 3); all that is installed is judged, then what is on (DEC-019, 6); one fault is told, the lowest; without a full result there is none.
"K08b" says whether the answer holds whichever way K08b settles what two modules say of an absent DocType.

| | Choice | Options | Decided by | Recommended | K08b |
|---|---|---|---|---|---|
| 1 | How is the extended DocType named? | (a) by its key; (b) by the DocType itself, as in a `Reverse` | an optional module must not be imported (CP05); X9 | **(a).** The version range of the need is the promise. A wrong name in an absent module shows when it comes, as for a link | (a) holds both ways; (b) doesn't |
| 2 | How does a customer's field get its source? | (a) one name that the core reserves and no module may take; (b) a name that the host chooses; (c) data says it, and it is compared | X10, X14; whoever can repair it must be told (DEC-020) | **(a),** and no place in data for a source. It adds one line to K19a, 1a. TESTS.md keeps fixture names out of the core, so it is one documented name of the contract, not a fixture. The "two permitted sources" of T02 are then a module and this name | holds |
| 3 | May an added field be compulsory? | (a) no, it has a default; (b) yes; (c) if the module is always on | X6, X27; loosening later breaks nobody | **(a).** What a customer wants filled in is a rule of an operation, not of the declaration. `tag.text` of P4.1 fits | holds |
| 4 | What is a "duplicate binding"? | (a) one source twice on one DocType; (b) also providers and gates | K16d has the bindings of the host | **(a)** | holds |
| 5 | Where is an undeclared import seen? | (a) what is declared: by the assembly. What Python imports: by a check of the source that a module runs on itself; (b) all in the assembly | the core reads nothing (ARCHITECTURE); `tools/declarations.py` is the example | **(a),** with the limit written down | holds |
| 6 | Needs of a customer's field | (a) each link counts as an optional need, so it takes null; (b) none | with (b) one customer field prevents that `measure` is switched off | **(a)** | holds |
| 7 | A contribution to what is absent or off | (a) one readable list, as `Graph.inactive`; (b) nothing | CP07, X26 | **(a)** | holds |
| 8 | A name for the way back of an added link | (a) none; (b) allowed | no consumer (DP07), X24 | **(a).** If ever (b), the whole name takes the source of the link | holds |
| 9 | Typed making of a record with added fields | (a) `record_from`, values judged when it runs; (b) a new typed call | DP03, DP07 | **(a);** K14b asks again. Tried: the values that were given to `Node(...)`, by name, with the assembled schema, pass both type checkers | holds |
| 10 | Place of the new rules | – | the cause first | a contribution's own when it is declared; needs of contributions and links after K19a's 5, before 6 | holds, if K08b's rules keep their order |

**Nothing for the owner:** no choice here revises the architecture, costs money or publishes anything. **Ask this prediction again** if question 1, 2 or 3 is decided otherwise (X6, X9, X10, X14, X27), or if K08b's order of rules changes.

## Faults seen in accepted papers

1. **Namespaces of migrations (K19a rule 5; DEC-019, 5).** Two unknown authors may both say `history`, and can then never be installed together: D-084 once more, and the installer can't repair it. Either the whole name carries the module, or it is written down as a limit. The queue asks for the refusal, so it stays for what is left.
2. **"The module is the first part of the key of the DocType with the link"** (DEC-020, 1; K08b). Not true for an added link, whose module is its source. Not reachable today, since K07b refuses it (X24).
3. **"Which version of the fields this is"** (K06a, of `revision`). Not true for an extended DocType (X30). K09a must not rely on it.
4. **No row keeps a customer's field definitions,** nor says who may change them. K04 and K05.1c both say "not here". No consumer is named yet, so it needs an owner, not code.

## Prevention line for DEC-009

```text
DEC-009 / a prerequisite needed by a paper but missing in the queue, since nobody derived it before comparing / K17a → K12a, K11a → K06b / the reviewer derives
the inputs from the outcome before opening After; owner: coordinator / verifier: the independent reviewer of the K19b design / next case: the K19b design, where
its own "Depends on" must equal K19a and what stands under it, then the import check at its first code; expected signal: a right, a store or an operation in a
signature shows as a missing edge / observed here, 31 December 2026: derived K19a, queue K19a, no input or consumer missing. It doesn't count as independent:
the cell was seen first, by a wrong column in a command. Next time the brief gives the outcome columns as text. Pending until K19b is assigned for building
```
