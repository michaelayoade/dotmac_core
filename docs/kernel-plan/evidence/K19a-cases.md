# K19a · The cases, written out

1 January 2027, for the builder of [K19a](../../K19a-assembly.md). You need this page, that paper and the papers of K04 to K08b and K15a. Each case is one test, or one line of a table in a test.
It replaces nothing: the [independent cases](K19a-qa.md) say why, this page says with what and what exactly comes out. `!!` stands for `DefinitionError` with this whole text.
How the answers were found: [tried](../../K19a-assembly.md#tried-and-only-reasoned).

## What the cases are made of

| Name | It is |
|---|---|
| `sample` | version 1, brings `sample.node`, revision 1: one field `name`, text of 20 at most |
| `sample+last` | as `sample`, but its record has one field `last`: a link to `measure.point`, written `Ref[Record]`, null allowed and the default. Needs `measure` 1–2, optionally |
| `measure` | version 2, brings `measure.point`: one field `node`, a required link to `sample.node`, written `Ref[Record]`. Needs `sample` 1–1 |
| `separate` | version 1, brings `separate.thing` with `name`; no needs |
| `alpha`, `beta` | strangers, version 1. Each needs `sample` 1–1 and brings `alpha.mark` or `beta.mark`: a required link `node` to `sample.node`, written `Ref[Node]`, and a way back `notes` |
| `sample+rows` | `sample` that also brings `sample.li` (a required link `node` to `sample.node`, a whole number `place`) and `sample.tr` (a link `up` to itself, `Ref["Tr"]`, null allowed). Structures: `li` is `Owned` by `node` in the order `place`; `tr` is a `Tree` by `up`; the way back of `li.node` is `lis` |
| `OLD` | `sample.node` as an application extended it: with a field of `custom` and one of `measure` |
| `bare x` | a module `x`, version 1, `stores=False`, no DocTypes, with only the needs that are named |

`x 2–3` is a required need of `x` from 2 to 3, `x 2–3?` an optional one. `on` is what stands in `enabled`. Where it isn't said, all are on. Each module that brings a DocType also gives its `NoLifecycle`.

An **answer** names, of the `Assembly`: `installed` and `enabled` by their names; the keys in `graph.registry`; `links` as start, field → end; `inactive` the same. A part that isn't named is the empty tuple.

## Right

| | Handed over | Answer |
|---|---|---|
| A1 | nothing, `on` nothing, with the package of `sample` imported | every part is `()`; `presence("sample")` is `ABSENT` |
| A2 | `sample` | installed and enabled `sample`; key `sample.node` |
| A3 | `separate` | the same with `separate`, `separate.thing` |
| A4 | `sample+last` | key `sample.node`; inactive `sample.node.last → measure.point`; `presence("measure")` is `ABSENT` |
| A5 | `sample+last`, `measure`, on `sample` | installed `measure, sample`; enabled `sample`; keys and inactive as A4; `measure` is `INSTALLED` |
| A6 | the same, both on | enabled `measure, sample`; keys `measure.point`, `sample.node`; links `measure.point.node → sample.node`, `sample.node.last → measure.point`; `measure` is `ENABLED` |
| A7 | `bare alpha` with `beta 1–1?`, `bare beta` with `alpha 1–1` | both enabled: an optional need makes no circle |
| A8 | `bare measure` in version 2, `bare alpha` with `measure 2–2` | both enabled, `graph` empty. What brings nothing is there, and can be needed |
| A9 | `sample+rows` made with its DocTypes and its structures in every order, 6 × 6; `bare alpha` with `sample 1–1`, `separate 1–1`, `hr 1–1?` in all 6 | one value, one `hash`, one `repr` of each module |
| A9a | the first and the last of both, `bare separate` and `bare beta` with `sample 1–1`, in all 24 orders: 96 | one value, one `hash`, one `repr`; enabled `alpha, beta, sample, separate`; keys `sample.li`, `sample.node`, `sample.tr`; links `sample.li.node → sample.node`, `OWNER`, order `place`, way back `lis`, and `sample.tr.up → sample.tr`, `PARENT` |
| A10 | `sample` in version 2, 9 and 10; `bare measure` with `sample 2–10` | each right. In 1 and 11: `!! sample: must have a version that fits, not 1, for measure (2 to 10)`, and `not 11` |
| A11 | `bare Alpha`, `bare alpha` | both, in this order: two modules |
| A12 | modules called `Custom`, `CUSTOM`, `custom2`, `Kernel`, `kernels`, `class`, `version` | each is made |
| A13 | `sample` whose link `near` to `measure.point` has a reference as its default, with `measure 1–2` required | made |
| A14 | `sample`, `alpha`, `beta` | links `alpha.mark.node → sample.node` with the way back `alpha.notes`, and `beta.mark.node → sample.node` with `beta.notes` |
| A15 | `sample`, `bare alpha` with `sample 1–1`, `bare beta` with `sample 1–5` | all enabled: two strangers, two ranges that meet |
| A15a | A9's `sample+rows` alone | right: who owns `li` stands in the same module, which can't need itself |
| A15b | `bare alpha` with `sample 1–1?`, `bare beta` with `sample 2–2?`, no `sample` | both enabled: ranges that don't meet hurt nobody while it is absent |
| A16 | `measure` alone, with `sample 1–1?` and an optional link `x` to the misspelt `sample.nod` | right; inactive `measure.point.x → sample.nod`. Nobody can know it yet; with `sample` there: A50 |
| A17 | A5, asked for `sample`, `measure`, `separate`, `custom`, `kernel`, `Sample` | `ENABLED`, `INSTALLED`, then four times `ABSENT`. For `kernel` that is today's answer, and no promise after K19c |
| A18 | A2 | `graph.registry[Node].doctype is NODE`; for both type checkers it is a `DocType[Node]` |
| A19 | `sample+last`, `measure`, on nothing | installed both, all else `()` |
| A20 | A6; then `Assembly(one.installed, enabled=...)` with `measure` off, and on again | the second equals A5, the third A6; A6 itself didn't change |

## Side by side, in turns, and afterwards

| | What is done | Answer |
|---|---|---|
| A21 | A4, A6, A5, A4, A5, A6 made one after the other, all kept | the twins are equal, the three are not; the `repr` of each is that of one made in a new process |
| A22 | A2, and an application with a module of the same name, key and revision, whose record is another class `Node` with a number `size` | each finds its own class; asked for the class of the other: `!! Node: must be in the registry`; not equal |
| A23 | A4 and A6, a hundred times each, in two threads | two different `repr` in all |
| A24 | the list and the set from which the arguments were built are changed afterwards | nothing changes; `assert_fixed` for all four classes |
| A25 | a kind that counts its calls in every module; a field with the default `"secret"` | none asked; `"secret"` is in no `repr` |
| A26 | A2, with the package of `measure` installed and imported | as A2: `measure` is `ABSENT` |
| A27 | A2 is kept; then `sample`, `measure`, `bare alpha` with `gone 1–1` | `!! gone: must be installed, needed by alpha`; A2 and all modules are as before; without `alpha` it is right |
| A28 | each refusal below twice, then a right one, then again | the same words three times |
| A29 | `replace` of an `Assembly`, with and without a change; `replace(MEASURE, name="sample")` | Python's own error; `!! sample: must not need itself`, so a `Module` is judged again |
| A30 | a package of its own against the built wheel: not handed over, handed over, not handed over | absent, there, absent; the files of the core are unchanged |

## Refused between modules

| | Handed over | Answer |
|---|---|---|
| A31 | `measure` | `!! sample: must be installed, needed by measure` |
| A32 | `measure`, `beta`, `alpha` | `!! sample: must be installed, needed by alpha, beta, measure` |
| A33 | `sample`, `measure`, on `measure` | `!! sample: must be enabled, needed by measure` |
| A34 | `sample`, `bare beta` with `sample 4–4`, `bare measure` with `sample 2–3` | `!! sample: must have a version that fits, not 1, for beta (4 to 4), measure (2 to 3)` |
| A35 | A34 and A31 again, on nothing | the same words: what is off is judged too |
| A36 | `sample+last`, but with `measure 2–2?`; `bare measure` in version 1, on or off | `!! measure: must have a version that fits, not 1, for sample (2 to 2)`; never inactive |
| A37 | `sample`, `measure`, on `sample`, `measur` | `!! measur: must be installed to be enabled` |
| A38 | the same, on `sample`, `Measure` | `!! Measure: must be installed to be enabled` |
| A39 | `sample` twice: the same object, an equal one, one in version 2; and three times | `!! sample: must be installed once` |
| A40 | `sample` in versions 1 and 2, on nothing | the same |
| A41 | bare modules, each needing the next: `alpha`, `beta`; then `alpha`, `beta`, `measure` | `!! alpha, beta: must not need each other`; `!! alpha, beta, measure: must not need each other`. `setting` is all that stands before the rule: `"alpha, beta, measure"` |
| | `beta` and `measure` need each other, `alpha` needs `beta` | `!! beta, measure: must not need each other` |
| | `beta` needs `alpha` and `measure`, and both need `beta` | `!! alpha, beta, measure: must not need each other`: one circle |
| | `sample` and `zeta`, and `beta` and `measure`, on or off | `!! beta, measure: must not need each other`: the lowest of two |
| A42 | A31 to A41 in every order of what is handed over | the same words |
| A46 | `sample`, and `alpha` that brings the class `Node` as `alpha.x`, on nothing | `!! Node: must have one key, not alpha.x and sample.node` |
| A50 | `sample`, and `measure` of A16, on `sample` or both | `!! measure.point.x: must have its target sample.nod` |
| A59 | `sample+last`, `bare measure` | `!! sample.node.last: must have its target measure.point`; never inactive |
| A60 | `sample`, `bare alpha` with `sample 1–1`, `bare beta` with `sample 2–2` | `!! sample: must have a version that fits, not 1, for beta (2 to 2)`: only the one it doesn't suit is named |
| A60a | the same with `sample` in version 3 | `!! sample: must have a version that fits, not 3, for alpha (1 to 1), beta (2 to 2)`: no version suits both, and both are named |
| A60b | A60a, `alpha`'s need optional | the same words |
| A60c | `bare alpha` with `sample 1–1?`, `bare beta` with `sample 2–2`, no `sample` | `!! sample: must be installed, needed by beta` |
| A61 | `bare sample`, `bare alpha` with `measure 1–1?`, `bare beta` with `measure 1–1` | `!! measure: must be installed, needed by beta` |

## Refused when it is declared

| | Declared | Answer |
|---|---|---|
| A43 | `measure` brings `sample.extra` | `!! measure: must not own sample.extra` |
| A44 | `measure.point` twice | `!! measure.point: must be there once` |
| A45 | the class `Point` as `measure.point` and as `measure.spot` | `!! Point: must have one key, not measure.point and measure.spot` |
| A47 | `sample.node` with fields of `measure` and of `alpha` | `!! sample.node: must come without the fields of alpha, measure` |
| A48 | `measure` with the way back whose source is `alpha.mark` | `!! measure: must bring the alpha.mark that it describes` |
| A49 | `measure` with a `Tree` about `sample.node`; `sample` with a structure about its revision 2 | `!! measure: must bring the sample.node that it describes`; the same with `sample` |
| A51 | `sample` with `measure 1–2?` and a required link `near` to `measure.point` | `!! sample.node.near: must be optional, since measure may be absent` |
| A52 | the same, null allowed, with a reference as its default | `!! sample.node.near: must not have a reference as its default, since measure may be absent` |
| A53 | `beta` with `measure 1–2?`; its rows `beta.li` are `Owned` by the link `near` to `measure.point` | `!! beta: must need measure, not optionally, since beta.li.near says who owns each row` |
| A54 | a need of `sample` from 0 to 1, 3 to 2, `True` to 1, `"1"` to 1; 1 to 1000000000, 1 to `True`, `"1"`, `1.0` and null | `!! sample: must be needed from a lowest to a highest version, 1 to 999999999` |
| | `optional=1` | `!! sample: must be optional or not: True or False` |
| A55 | `sample` in version 0, `True`, `"1"`, 1000000000, a number of 5,001 digits | `!! sample: must have a version from 1 to 999999999`; 999999999 is right |
| | `stores=0` | `!! sample: must store something or not: True or False` |
| | `needs` a list, or a module in it | `!! sample: must have a tuple of needs` |
| | a need of `sample` itself; `measure` with two needs of `sample`, one optional | `!! sample: must not need itself`; `!! measure: must need sample once` |
| | `doctypes` a list; `structures` a list, or a tuple with a DocType in it | `!! sample: must have a tuple of DocTypes`; `!! sample: must have a tuple of structures` |
| A56 | `installed` a list, one module, a tuple with a DocType or with the class `Module` | `!! installed: must be a tuple of modules` |
| | `enabled` a set, a tuple, a text, or a frozen set with `""` or `"a b"` | `!! enabled: must be a frozen set of names` |
| A57 | a `Module` or a `Needs` called `custom`; called `kernel` | `!! custom: must not be the name of a module`; `!! kernel: must not be the name of a module`. `Kernel` and `kernels` are right |
| A58 | `"custom "`, `" sample"`, `"sampleé"`, `"a b"`, `""`, as a module, a need, or asked of `presence` | `!! custom : must be ASCII letters, digits and _, starting with a letter`, each with its own text |

## Nothing of another application comes in

`alpha.mark` has a link `near` to `sample.node`, written `Ref[Node]`. What a kind, a default or a choice could hold: B10b to B10g of [K19b](K19b-cases.md).

| | Declared | Answer |
|---|---|---|
| A63 | `alpha` with the way back `marks` from `OLD`; it needs `sample 1–1` | `!! sample.node: must come without the fields of custom, measure` |
| A64 | the same, `near` null allowed, with `sample 1–1?`. `sample` is on, off or absent | the same: no application is asked |
| A65 | `sample` with a way back from its own DocType to itself, the other end extended by `custom` | `!! sample.own: must come without the fields of custom` |
| A67 | the control: A63 with the plain `NODE` | made |
| A68 | `NoLifecycle`, a `Tree`, or the source of a `Reverse`, about the extended form of a DocType that is brought | `!! sample: must bring the sample.node that it describes`, with its key |
| A69 | A63, and the source `alpha.other` isn't brought | `!! alpha: must bring the alpha.other that it describes`: told first |

## A reference that is no `Link`

| | Declared | Answer |
|---|---|---|
| A70 | `beta` brings `beta.h`, whose field `home` has a kind with `Ref` as its values; the same in `Nullable` | `!! beta.h.home: must be a Link, since its values are references` |
| A71 | its values are a tuple of references | made: the limit that the paper names |
| A72 | a record in a function with a link to itself in quotes; two of one Python file in one module, where one names the other in quotes | right, with the link in `links` |

## A link to somebody else's DocType

`beta.li` has a required link `near` to `measure.point`, written `Ref[Record]`. Each is refused when the module is declared, so no application is asked.

| | Declared | Answer |
|---|---|---|
| A73 | `beta` needs nobody, or `measures`, or `alpha`, which needs `measure` | `!! beta: must need measure to point there with beta.li.near` |
| A74 | the same, and `beta.li` is `Owned` by `near` | the same: told before the owner of rows. With `measure 1–1?`: A53 |
| A75 | `alpha` has a link to `kernel.switch`, without the need; then with `kernel 1–1` | `!! alpha: must need kernel to point there with alpha.kl.a`; then the need is refused, `!! kernel: must not be the name of a module`. One case with two answers: they stay or change together, with K19c |
| A76 | the control: `measure 1–1` needed, `near` required, `Owned` or not | made |
| A77 | `alpha.fo` names `Point` in quotes for `measure.point`, at the top of a file or in a function; `measure` needed always, optionally or not at all | `!! alpha.fo.up: must be written without quotes, since measure.point belongs to measure` |
| A78 | the control: the same link with the class `Point`, and with `Record` | made |

## A module that stores nothing

| | | Answer |
|---|---|---|
| A79 | `sample` with `stores=False` brings `sample.query`, one text `text` | made, and right in an application |
| A80 | `bare alpha` with `stores=False` | made: as all bare modules |
| A81 | **two strangers:** A79, and `alpha` that needs it, adds `n` to `sample.query` and says `stores=True` (K19b) | right: fields `text`, `alpha.n`. With `stores=False` in `alpha`: B46 |

## Two faults at once

| | Given | Told first |
|---|---|---|
| A62 | `sample` twice, on `gone` | `!! sample: must be installed once` |
| | `sample`, `bare zeta` with `missing 1–1`, on `gone` | `!! gone: must be installed to be enabled` |
| | `sample`, `bare alpha` with `gone 1–1`, `bare beta` with `sample 2–2` | `!! gone: must be installed, needed by alpha` |
| | `sample`, `bare beta` with `sample 2–2`, on `beta` | `!! sample: must have a version that fits, not 1, for beta (2 to 2)` |
| | `bare alpha` and `bare beta` need each other, on `alpha` | `!! beta: must be enabled, needed by alpha` |
| | the same two both on, and `sample` with `measure` of A50 | `!! alpha, beta: must not need each other` |

In a `Module` the same for each pair of neighbours in the paper's order. Where two rules stand at one place: A82, `alpha.q` has `a` in quotes to `measure.point` and `b`, a reference that is no `Link`: `!! alpha.q.b: must be a Link, since its values are references`;
A83, A77 without the need: the words of A77.

**A84, two faults of one rule,** each in both orders of what is declared. The lowest is told:

| Rule | `beta` has | Answer |
|---|---|---|
| a reference is a `Link` | `beta.b` with `z` and `b`, `beta.a` with `c` | `!! beta.a.c: must be a Link, since its values are references`; `beta.b` alone: `beta.b.b` |
| the need to point | `beta.a` with `z` to `alpha.x` and `y` to `measure.x`, `beta.b` with `q` to `alpha.x`; no needs | `!! beta: must need alpha to point there with beta.a.z`; with `alpha 1–1`: `!! beta: must need measure to point there with beta.a.y` |
| owners of rows | `beta.a` owned by `near` to `measure.point`, `beta.b` by `z` to `alpha.x`; both needs optional | `!! beta: must need alpha, not optionally, since beta.b.z says who owns each row` |
| links that wait | the DocTypes of the second line, their links never null, both needs optional | `!! beta.a.z: must be optional, since alpha may be absent` |
| the other end of a `Reverse` | ways back from `OLD`, and from `measure.point` with a field of `hr` | `!! measure.point: must come without the fields of hr` |
| quotes | A85: `beta.a` names `Node` of `sample.node` in quotes, `beta.b` `Point` of `measure.point` | `!! beta.a.up: must be written without quotes, since sample.node belongs to sample` |

## Lifecycles

`sample` brings `sample.job`, whose field `state` is `NEW` or `READY` with the default `NEW`, and `sample.node`. `LIFE` is its lifecycle: one move `ready`, from `NEW` to `READY`.

| | `lives` | Answer |
|---|---|---|
| L1 | `LIFE` and `NoLifecycle(NODE)` | made; kept as `sample.job`, `sample.node` |
| L2 | the two in the other order | equal to L1 |
| L3 | none, in a module without DocTypes | made |
| L4 | **two authors:** `alpha`, which needs `sample`, gives a lifecycle for `sample.job` | `!! alpha: must bring the sample.job that it describes`, so the two never meet |
| L5 | `alpha` says `NoLifecycle` of `sample.job` | the same |
| L6 | **an older revision:** `sample` brings `sample.job` in revision 2, `LIFE` is about 1 | `!! sample: must bring the sample.job that it describes` |
| L7 | one about revision 1 and one about 2 | the same |
| L8 | **`LIFE` and `NoLifecycle`** for `sample.job` | `!! sample.job: must have one lifecycle` |
| L9 | `LIFE` twice; `LIFE` and one with the move `go` | the same |
| L10 | **none said:** `LIFE` alone; nothing at all | `!! sample.node: must have a lifecycle, or NoLifecycle`; `!! sample.job: must have a lifecycle, or NoLifecycle` |
| L11 | a list; a DocType in the tuple | `!! sample: must have a tuple of lifecycles` |
| L12 | one about `sample.job` with a field of `hr` | as L6 |
| L13 | L1, and another module adds a field to `sample.job` (K19b) | right; `after("ready", State.NEW)` is `Accepted(State.READY)` |
