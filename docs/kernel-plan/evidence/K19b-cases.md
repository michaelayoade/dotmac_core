# K19b · The cases, written out

1 January 2027, for the builder of [K19b](../../K19b-extension.md). Words and signs are those of [the cases of K19a](K19a-cases.md): `!!`, `x 2–3?`, `bare x`, `on`, and the modules `sample`, `measure` and `alpha`, **but here each has only what the case says.**
`sample` is version 1 with `sample.node`, one text `name`. `here` is version 1 with `measure.point`, no needs. "`alpha` adds `n`" is a module `alpha` that needs `sample 1–1` and adds to `sample.node` a text `n` that may be null and is null when left out. `SHADE` is the same by a customer, `custom.shade`.
`Size` is a record with a number `high`, null by default. The answers were [tried](../../K19b-extension.md#tried-and-only-reasoned). B60 to B72 are in the paper of [K19.1](../../K19.1-imports.md), and B44 is A73 of K19a.
**Every module that adds says `stores=True`** (DEC-052), a `bare x` too, unless the case says otherwise.

## One base, extended differently

| | Handed over | `custom` | The fields of `sample.node` |
|---|---|---|---|
| `ONE` | `sample`; `measure` needs `sample 1–1?` and adds `Size` | `SHADE` | `name`, `custom.shade`, `measure.high` |
| `TWO` | `sample` | `()` | `name` |
| `THREE` | `sample`; `beta` adds a text `high` with the default `"b"` | `()` | `name`, `beta.high` |

| | What is done | Answer |
|---|---|---|
| B1 | the three made one after the other, all kept | the fields as above, each for its own |
| B2 | afterwards `schema_of(Node)`, `NODE`, `repr` of both | as before; the DocType of `TWO` equals `NODE`, those of the others don't |
| B3 | made in the order `ONE, TWO, THREE, TWO, ONE` | equal to its twin each time; the `repr` of each is that of one made in a new process |
| B4 | `{"name": "a", "custom.shade": "red", "measure.high": 3}` by `record_from` with the schema of `ONE`, `TWO`, `THREE`, `ONE` | `Accepted`; `Rejected((UnknownField("custom.shade"), UnknownField("measure.high")))`; the same; `Accepted` |
| B5 | a record of `{"name": "a"}` from each, given to `checked` of each DocType and of `NODE` | its own gives the very record back, and `NODE` takes that of `TWO`; every other: `!! sample.node: must have a record of this DocType` |
| B6 | `alpha` adds `near` as a text in one application, as a number in another; then `"t"`, `"t"`, `5`, `5`, `"t"` asked of text, number, text, number, text | accepted, refused, refused, accepted, accepted. The two DocTypes aren't equal, though their hashes are |
| B7 | `part_of(one, "measure", Size).high` for a record of `ONE`; the same for `TWO` and `THREE` | null; `!! measure: is not a part declared by Size` |
| B8 | `Ref` of one ID by the DocType of `ONE` and of `TWO` | equal: a reference holds a key and no fields |
| B9 | `alpha` adds `n` in one thread, `beta` adds `n` in another, 200 times each | each always its own |
| B10 | the DocType of `ONE` in a `Module` for another application | `!! sample.node: must come without the fields of custom, measure` |
| B10a | **the same DocType as the other end of a way back** of `alpha`, with `sample` there, off and absent: A63, A64 | the same |
| B10b | a field `pick` of a kind with one setting that holds, of `ONE`: the DocType, its schema, an added member, the tuple or a frozen set of them, the registry, the graph, a `Reverse` or `NoLifecycle` about it, its `Description`, a record of it, or `ONE` itself. Also a copy, a deep copy, and `replace` of the schema | `!! pick: must be a field that can't change`, when the record or the `Member` is declared, so before any module |
| B10c | `Schema("Copied", …)` of `part("custom")` of `ONE`'s schema, in an `Adds` of `alpha` or of a customer; the same after it went through `extended("z", …)` and `part("z")` | `!! sample.node: must be given fields of its own, not those of an application: shade` |
| B10d | `Adds` with the same fields, to `sample.node` and to `sample.tr`; the same twice | not equal; equal |
| B10e | a kind whose values are a `Schema`, with that of `ONE` as its default | `!! pick: the default must be a value that the field accepts`; given as a value: `WrongType` |
| B10f | an enumeration whose member has the DocType of `ONE` as its value, one whose member is that member, and a third: as the values of a kind; in a `ChoiceField`; as a setting | `!! pick: must have values that can't change`; `!! choices: must hold only what can't change`, and for the other two `!! pick: must be a field that can't change`; the last words again |
| B10g | `alpha` links to `other.item`, written `Ref[Other]`, where `Other` has a field of B10b or B10f; `other` isn't there | refused when `Other` is declared, in those words: there is no class to link to |
| B10h | controls: the plain `NODE` in B10b, B10e, B10f and B10g, and an extension made by hand with `define(..., schema=...)` in B10b and B10e | taken: no application made them. Only `ChoiceField` refuses a DocType as the value of a choice, as before (K01.8) |
| B24 | **a twin made by hand:** `define("sample.node", 1, Node, schema=…)` of the plain schema extended by `custom` and `measure` with the fields of `ONE` | not equal to the DocType of `ONE`, though the hashes are; each refuses the other's record: `!! sample.node: must have a record of this DocType`. Two twins by hand are equal, as before. `part_of(…, "measure", Size)` is right for both records |
| | **why:** `alpha` adds `n`, and makes its record with the plain schema that it extended by hand by `alpha`; `sample` and `alpha` alone, then with `beta`, which adds `n` too | refused by `checked` of the application's DocType both times, in those words; so `alpha`'s own first test shows it, and not only whoever installs `beta` |
| B11 | one `Adds` object as that of `alpha` and as `custom`; the same `alpha` in an application without `custom` | `name`, `alpha.n`, `custom.n`; `name`, `alpha.n` |

## None, one, two, many, and in which order

| | Situation | Answer |
|---|---|---|
| B12 | nobody adds; `alpha` adds to `measure.point` and to `sample.node`, where it writes `x`, then `a` | the DocType is `NODE`; `name`, `alpha.x`, `alpha.a`, and `waiting` names `alpha`, `measure.point` |
| B13 | `alpha`, `beta`, `hr` and a customer each add `n`; the modules in all 24 orders; then `alpha` gets a need of `beta` | `name`, `alpha.n`, `beta.n`, `custom.n`, `hr.n`; one value, one `hash`, one `repr` in all orders, and the same fields with the need |
| B14 | `alpha` adds `n`; then `aaa` comes beside it | `name`, `alpha.n`; then `name`, `aaa.n`, `alpha.n` |
| B15 | near names: modules `HR` and `Custom` and a customer each add `n` | `name`, `Custom.n`, `HR.n`, `custom.n`: three sources |
| B16 | `alpha` needs `sample 1–2` and adds `notes`; `sample` in version 1; in version 2, where `sample.node` has a field `notes` of its own | `name`, `alpha.notes`; `name`, `notes`, `alpha.notes` |
| B17 | `alpha` and `beta`, who don't know each other, both add `Size` | `name`, `alpha.high`, `beta.high`; with 1 and 2 given, `part_of` gives 1 for `alpha`, 2 for `beta` |
| B18 | `{"name": "a"}` in every application above | accepted; what others added has `given` false |
| B23 | `ONE` with `measure` off, and on again, each with `custom=old.custom` | `name`, `custom.shade`, and `installed` still shows what `measure` adds; then equal to `ONE` |

## Off, absent, and links

| | Situation | Answer |
|---|---|---|
| B19 | `beta` needs `sample 1–1?` and adds `x`, a customer adds `SHADE`: without `sample`; `sample` off | `waiting` is `beta`, `sample.node` and `custom`, `sample.node`, both times |
| | both on; `beta` off | `waiting` is `()`, and `beta.x` a field; `()`, and no `beta.x` |
| B20 | a customer adds to `sampel.node` | `waiting` is `custom`, `sampel.node` |
| B21 | `beta` needs `measure 1–1?` and adds an optional link `near` to `measure.point`; `here` on, off, absent | in `links`; in `inactive`; in `inactive`, each as `sample.node.beta.near` |
| B22 | `alpha`, which brings `alpha.mark`, adds a link to it and one to `sample.node` | made: one's own, and what it needs already |

## Who is the source

| | Situation | Answer |
|---|---|---|
| B30 | a `Member` with `source="measure"` in an `Adds` of `alpha` or of a customer; `measure` on, off or absent | `!! sample.node: must be given fields without a source, not measure`, before any application |
| B31 | a schema with fields of `measure` and `alpha` | `!! sample.node: must be given fields without a source, not alpha, measure` |
| B32 | `Adds(..., source="measure")` | Python's `TypeError`; both type checkers refuse it |
| B33 | a module called `custom` | A57 of K19a |
| B34 | `to` is `"kernel.switch"`, in the `Adds` of a module or of a customer | `!! kernel.switch: must not be added to, since it is the Kernel's own`, when the `Adds` is made: no application is asked. Also told before `fields` that is no `Schema`. Controls: `"Kernel.switch"`, `"kernels.switch"` and `"sample.kernel"` are right |
| B35 | a link `near` to `kernel.switch`, null allowed and the default, in an `Adds` to `sample.node` of a module or of a customer | `!! sample.node: must be given links that don't point to kernel, unlike near`, when the `Adds` is made: before any need is asked. In quotes: B39's words come first. Controls: the same link to `Kernel.switch` and to `sample.kernel` is right |

## Refused when it is declared

| | Declared | Answer |
|---|---|---|
| B36 | an `Adds` with `high` and `near` without a default, `near` with null allowed, and `ok` with one | `!! sample.node: must be given fields with a default, unlike high, near` |
| B37 | `to`: `"node"`, `" sample.node"`, `"sample.nodé"` | `!! node: must be an owner and a name`, each with its own text |
| B38 | `fields`: the class `Size` | `!! sample.node: must be given fields as a Schema` |
| B39 | a link `near` written `Ref["Node"]` | `!! sample.node: must be given links without quotes, unlike near` |
| B40 | `alpha` adds to `sample.node` twice, also the same `Adds` | `!! alpha: must add to sample.node once` |
| B41 | `sample` adds to its `sample.node` | `!! sample: must not add to its own sample.node` |
| B46 | `alpha` says `stores=False` and adds `n` to `sample.node`; also by `replace(alpha, stores=False)` | `!! alpha: must store something, since it adds to sample.node`, before any application |
| | it adds `n` to `sample.node` and to `measure.point`, and needs both; `adds` in either order | `!! alpha: must store something, since it adds to measure.point, sample.node` |
| | controls: `stores=False` and `adds=()`; `stores=True`, no DocTypes of its own, adds `n` | made; made |
| | control: `sample` alone with `stores=False`, and a customer adds `SHADE` | right: `custom` has no `stores` |
| B59 | two faults, `alpha` with `stores=False`: it adds to its own `alpha.mark` and to `sample.node` | `!! alpha: must not add to its own alpha.mark`: told first |
| | it adds to `sample.node` and needs nobody | `!! alpha: must store something, since it adds to sample.node`: told before the need |
| | `stores=0`, and it adds to `sample.node` | `!! alpha: must store something or not: True or False`, as in A55 |
| B42 | `adds` is a list, or a tuple with a DocType or a `Schema` in it | `!! alpha: must have a tuple of Adds` |
| B43 | `alpha` adds to `sample.node`, and needs nobody, or `Sample` | `!! alpha: must need sample to add to sample.node` |
| | it needs `sample`, and adds to `sampel.node` | `!! alpha: must need sampel to add to sampel.node` |
| B45 | `beta` adds `near`, a link to `measure.point`, without the need, also where `sample` has it | `!! beta: must need measure to point there with sample.node.beta.near` |
| B47 | B45 with `measure 1–1?`, the link never null | `!! sample.node.beta.near: must be optional, since measure may be absent` |
| B48 | the same, null allowed, a reference as its default | `!! sample.node.beta.near: must not have a reference as its default, since measure may be absent` |
| B49 | `alpha` adds `notes` to `sample.node` and calls its way back there `notes` | `!! sample.node.alpha.notes: must not be a field too` |
| B56 | `beta` needs `sample 1–1?` and adds `near`, a kind with `Ref` as its values, in `Nullable`, null by default | `!! sample.node.beta.near: must be a Link, since its values are references`, before any application |
| B58 | the control: `near` as a real link to `measure.point`, `measure 1–1?` needed; neither is there | made; `waiting` is `beta`, `sample.node` |

## Refused by the application

| | Situation | Answer |
|---|---|---|
| B50 | `custom` a list, or a tuple with a module or a `Schema` in it; two `Adds` to `sample.node` | `!! custom: must have a tuple of Adds`; `!! custom: must add to sample.node once` |
| B51 | a customer's link `near` to `measure.point`, never null; then with a reference as its default; `here` on | `!! sample.node.custom.near: must be optional, since measure may be absent`; `!! sample.node.custom.near: must not have a reference as its default, since measure may be absent` |
| B57 | the field of B56 from a customer; `sample` on, off, absent | `!! sample.node.custom.near: must be a Link, since its values are references`, three times |
| B52 | `custom` left out | Python's `TypeError`; both type checkers refuse it |
| B53 | `alpha`, `beta` and a customer add to `sample.nod`, all on or all off | `!! sample.nod: must be there, since fields are added by alpha, beta, custom` |
| B54 | `alpha`, or a customer, adds a link `near` to `measure.pont`; `here` on or off | `!! sample.node.alpha.near: must have its target measure.pont`; the same with `custom` |
| B55 | `sample` twice, and `custom` with `SHADE` twice | `!! custom: must add to sample.node once` |
| | B53 by `alpha` alone, and its link of B54 | `!! sample.nod: must be there, since fields are added by alpha` |

## Four cases that join several rules

`x` is a text that may be null and is null when left out.

| | What is done | Answer |
|---|---|---|
| B80 | **X5, the last rule fails.** `BEFORE` is made of `sample` and `alpha`, which adds `notes`. Then the same two, `here`, and a customer's link `near` to `measure.pont` | `!! sample.node.custom.near: must have its target measure.pont` |
| | afterwards: `BEFORE`, both modules, `schema_of(Node)`; `BEFORE` made again | `repr` and `hash` as before, and equal to the new one |
| | the same with `measure.point` | right: `name`, `alpha.notes`, `custom.near` |
| B81 | **X7, one name three times.** `alpha` adds `notes`; `beta` brings `beta.mark`, whose link `node` to `sample.node` has the way back `notes`; both need `sample 1–2`. All 6 orders, `sample` in version 1, then in version 2 with a field `notes` of its own | one result in all orders. Fields `name`, `alpha.notes`; then `name`, `notes`, `alpha.notes`. The link has the way back `beta.notes` both times |
| | `beta` adds `notes` as well | B49, with `beta`: only `beta` is told |
| B82 | **X24, who points to `measure.point`.** `alpha` and `beta` each add a link `near` to it to `sample.node`; `here` on | `pointing_to(POINT)`: `sample.node` by `alpha.near`, then by `beta.near`, both without a way back |
| | `Reverse(POINT, "nodes", <the extended `sample.node`>, by=<`near` of `beta`'s own record>)` | `!! measure.point.sample.nodes: by must be a link of its own from sample.node to measure.point` |
| B83 | **X31, structures under an extension.** `sample+rows` of K19a; `alpha` adds `x` to `sample.node`, `sample.li` and `sample.tr`, `beta` adds `x` to `sample.li` | links as in A9a, the same structures, and `sample` unchanged. Fields: `sample.li` `node`, `place`, `alpha.x`, `beta.x`; `sample.node` `name`, `alpha.x`; `sample.tr` `up`, `alpha.x` |

## Two faults of one rule

Each in every order of `adds`, `custom` and structures. The lowest is told:

| | Rule, and what is given | Answer |
|---|---|---|
| B84 | the need to add: `alpha` adds to `sample.node`, `measure.point` and `measure.a`, no needs | `!! alpha: must need measure to add to measure.a` |
| | the need to point: it adds `b` to `measure.point` to `sample.node`, and `c` to `zeta.x` to `sample.li`; needs `sample` only | `!! alpha: must need measure to point there with sample.node.alpha.b`: the lowest module, not the lowest place |
| | links that wait: the same, never null, both needs optional | `!! sample.node.alpha.b: must be optional, since measure may be absent` |
| | a reference is a `Link`: `beta.b` has `c`, and `beta` adds `h` to `alpha.z` | `!! alpha.z.beta.h: must be a Link, since its values are references`: own and added together |
| | a way back that is a field too: `ms` on `sample.node` and on `measure.point` | `!! measure.point.alpha.ms: must not be a field too` |
| | two rules: an own link without its need, and an addition without its need | `!! beta: must need sample to add to sample.node` |
| B85 | of a customer: `z` and `b` on `sample.node` and `c` on `sample.li`, no `Link` | `!! sample.li.custom.c: must be a Link, since its values are references` |
| | his links `b` to `measure.point` and `c` to `zeta.x`, never null | `!! sample.node.custom.b: must be optional, since measure may be absent` |
