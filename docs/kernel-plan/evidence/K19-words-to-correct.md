# K19a, K19b and K19.1 · Words elsewhere that no longer fit

1 January 2027, each held against today's text, after the changes of DEC-062. Proposals for the owner of each file; nothing there is changed by this page.

## TESTS.md

| | Place | It says | Proposed | Why |
|---|---|---|---|---|
| 1 | T01, the first sentence | "Use the same four combinations for every field provider." | "Use all four combinations for a record's own fields, and for a schema that is extended by hand (K04). A field that a module or a customer adds to an application always has a default: use the last two for it, and show that the first two are refused when the addition is declared, naming the DocType and the field (K19b)." | DEC-021, 3; X27, B36 |
| 2 | T02, the row "Duplicate provider, conflicting field, namespace collision, bad version, dependency cycle or missing handler" | "Name the conflicting owners and fail before serving operations. Existing active graph stays usable." | the input: "One module twice, one source that adds twice to one DocType, bad version, dependency cycle; from K16a on a missing handler"; the result: "Name all that have a part and fail before serving operations. Existing active graph stays usable." | DEC-021, 4; A39, B40, B50. A handler is K16a's |
| 3 | T02, a new row after it | – | "The same field name from `measure` and from `custom`, and a later own field of that name" → "Right: each stands under its source, `measure.shade`, `custom.shade` and `shade`. Nobody is refused for a stranger's choice." | DEC-021; B13, B16, B17. The fixture asks for it already |
| 4 | T02, a new row after it | – | "Migration namespaces" → "Each is the name of its module, so two modules can't share one. Two modules of one name are one module twice: refused." | DEC-021 |
| 5 | fixture, `measure` module | "Contributes `measure.point` using an independently packaged field." | add: "The field has a default, and the module says that it stores." | DEC-021, 3; DEC-052 |
| 6 | fixture, `measure` module | "It has a migration namespace distinct from sample." | "Its migration namespace is its name, `measure`." | DEC-021 |
| 7 | T02, the row "Sample + measure, in either input order" | "Same resolved graph, rights, type keys and schema order under the declared ordering rule." | "Same resolved graph, type keys and schema order under the declared ordering rule; from K13a on the same rights." | K19a and K19b know no rights |

## The papers of access

D-082 said that they change when next opened; they still say "K19", and the row is K16d (DEC-019, 8).

| Place | It says | Proposed |
|---|---|---|
| K11a-actor.md, line 126 | "K11b asks it when a context is made, and K19 says which entries those are." | "K11b asks it when a context is made, and K16d says which entries those are." |
| K11a-actor.md, line 205 | "which entries an application has (K19)." | "which entries an application has (K16d)." |
| K11b-context.md, line 177 | "Which gate an application has: K19." | "Which gate an application has: K16d." |

## The plans

| Place | It says | Proposed | Why |
|---|---|---|---|
| ARCHITECTURE.md, the row "`ModuleSpec` / `Registry`" | "Stable namespace and version, dependencies, contributions and migration ownership. Reject name collisions and unresolved required dependencies before publishing the registry. Optional references need an explicit absent behaviour." | the name: "`Module` / `Assembly`"; "Name, version, needs, what it brings and adds, and whether it stores. Its name is its migration namespace. Refuse one module twice and an unmet need before the application is there. Added names stand under their source, so strangers don't collide. An optional reference can be null." | DEC-021; the class is `Module` |
| VARIABILITY.md, V5 | "Delegate declaration and extension validation to K19a/b. Require positive evidence for each binding." | "Delegate declaration and extension validation to K19a/b, and bindings to K16d. Require positive evidence for each binding." | a binding isn't in an `Assembly` |
| the same, last cell | "Duplicate owner, cycle, namespace conflict, incompatible contribution or missing binding" | "Duplicate owner, cycle, one module twice, incompatible contribution or missing binding" | DEC-021: two modules can't share a namespace |
| VARIABILITY.md, the row "Assembly" | "Reconcile the selection with actual installed declarations through K19a/b." | right as it stands | – |
| PRODUCTION.md, step 3 | "Submit declarations to K19a/b for V5. Compare graph, namespaces, bindings and requested rights to the selection." | "Submit declarations to K19a/b for V5. Compare the modules and the graph to the selection, the bindings by K16d and the requested rights by K13a." | the same |
| capability-plan/CONTRACT.md, the line "†" | "K19a and K19b (`108e791`)" | "K19a and K19b (accepted as papers at `f4f5a3f`, corrected since: DEC-065)" | the revision is three rounds old |
| K08b-graph.md on its branch, "Who decides what may be absent" | "Pointing to a module that isn't in one's needs: K19b." | "Pointing to a module that isn't in one's needs: K19a; with an added link K19b." | DEC-065 |

## The queue, WORK.md, row K19.1

- "its cases are in the K19b paper on `work/k19-papers`" → "its paper is K19.1-imports.md on `work/k19-papers`" (DEC-065). The rest of the row fits: "by star" has its case now, B63.

## Done since the last list

2 January 2027, with the close of K19a: rows 2, 3, 4 and 7 of TESTS.md (T02), the row `ModuleSpec` of ARCHITECTURE.md and the line of K08b-graph.md. Rows 1, 5 and 6 of TESTS.md and the others stay.

The queue says that the import of an optional need stands in a function. Whether a module with DocTypes may say `stores=False` is decided (DEC-052). That 0.3's consumer runs `check_imports` stands in the K19b paper.
