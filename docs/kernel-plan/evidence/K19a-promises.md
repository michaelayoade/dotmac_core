# K19a · Its promises, and the case that notices each mistake

2 January 2027, by independent QA, before any test or code of the row. For [DEC-070](../../engineering/DECISIONS.md), as its trial. It reads [the paper](../../K19a-assembly.md), [the independent cases](K19a-qa.md)
and [the cases written out](K19a-cases.md) (A1 to A85, L1 to L13) at `3bac954` against `main` at `deece54`. It adds cases, A86 to A105, and redesigns nothing.

**How each statement is known.** "Seen": in a throwaway reading of the paper in code, on `deece54`, 3.12.15 and 3.13.16, with both giving the same answers; it isn't in the repository and the builder needn't look for it. "Read": from the texts alone.
It is evidence for the paper and the cases, not for the row.

## 1. The last reading

**The paper fits `main` as it is.** Fifty of the written cases, those that bear on what follows, some of them in part, give the answers of the paper on `deece54` (seen). Every name that it builds on is there with the meaning it has in the paper: `Graph`, `check_waits`, `link_at`, `Owner`, `Registry`, the three structures, `Reverse.key`, `link_of`,
`whole_name`, `check_name`, `Life`. A `Lifecycle[State]` is a `Life`, and `graph.registry[Job].doctype` a `DocType[Job]`, for mypy and Pyright, strict (seen). K15a's other words for two moves of one code (D-124) are in no case here.

**DEC-065, point by point** (read):

| Its point | In the paper |
|---|---|
| the Kernel keeps the name `kernel` | yes: rule 1a, A12, A17, A57, A75 |
| a module needs whom its own links point to, checked here | yes: "the need to point", N2, A73 to A78; the queue row says so too |
| different settings for each application aren't shown in 0.3 | yes, in the third paragraph |
| K19.1 has a paper of its own | yes. The queue row K19.1 still says that its cases are in the K19b paper |
| the hold, and that the row starts from K08b's branch | **no longer so**, see the first line below |

**Differences, all in words; none changes a rule, a message or a case:**

| Where | It says | Now |
|---|---|---|
| the paper, "Waits" | K15a is reopened, the hold stands, start from K08b's branch | K08b and K15a are accepted and on `main`; [DEC-076](../../engineering/DECISIONS.md) opens the row; it starts from `main`. That nothing of 0.3 joins before 0.2 is qualified stays |
| the paper, "Impact", shared files | `architecture.py`, `assurance.py`, `check.py`, `test_rows.py` | `tests/units/test_calls_inside.py` too: its table names the test files of each row (DEC-030) |
| the paper, "On today's code" | `f53e5c4` | `deece54`; since then `graph.py` and `structure.py` are as they were, `lifecycle.py` has the words of D-124, `schema.py` the repair of D-133 |
| K08b's paper on `main`, "Outside" | a link to a module outside one's needs: K19b | K19a for an own link, K19b for an added one |
| TESTS.md, ARCHITECTURE.md, VARIABILITY.md, PRODUCTION.md | as in [the list](K19-words-to-correct.md) | the list stands; TESTS.md T02 is the one that a builder would meet |

**Four places where the paper leaves a choice.** Proposed here, so that the tests can be exact; the coordinator may say otherwise:

1. "The lowest name comes first" in rules 2 to 4: the name that stands before the rule, and not that of the module that needs it.
2. Structures "by key, link, kind and name": kinds by the name of their class, so `Owned`, `Reverse`, `Tree`. It shows where an `Owned` and a `Reverse` are about one link, as in `sample+rows`.
3. Two ways back whose other ends have one key but are extended by different sources: then the sources decide, as text. Otherwise the order given would show in the message.
4. The same `Tree` twice in one `Module`: kept as given, one `PARENT` in the graph, as K08b has it. Nothing is promised of it, so no case asks for it.

## 2. The promises

"Whole set" is what the sentence speaks of. **Bold** cases are new and stand in part 3.

| | The sentence | Whole set | The likely mistake | Noticed by |
|---|---|---|---|---|
| 1 | one unchangeable application, or one `DefinitionError` | all four classes; every object in every place of a call | `isinstance` or `str()` lets a look-alike in, or Python's own error comes out | A24, A54 to A56, **A103** |
| 2 | nothing is there but what was handed over; nothing is searched or cached | absent, installed, imported; the same names with other contents | a store by name, or by modules without what is on | A1, A4 to A6, A21, A22, A26, A30, **A105** |
| 3 | `presence` tells the three apart | 3 states; names that are like another; no name | "there" taken for "on" | A4 to A6, A17, A58 |
| 4 | the order given changes neither result nor message | modules, needs, DocTypes, structures, lives: none to three | sorts only the modules | A9, A9a, A42, L2 |
| 5 | each tuple is **kept in the order of** the names, keys, or key, link, kind and name | the four tuples of a `Module`, the two of an `Assembly` | one fixed order, but another one | A5, A11, L1, **A90** |
| 6 | `==`, `hash` and `repr` are those of a data class; no default is shown | each part: 4 of `Needs`, 7 of `Module`, 3 of `Assembly` | a part is left out of `==` | A6, A25, **A101** |
| 7 | "a need is required unless it says otherwise" | said, not said | the other default | **A91** |
| 8 | two whole numbers from 1 to 999999999, and both ends fit | 1, 2, 9, 10, 999999999 in every pair; each against each version | an end left out; text for numbers | A10, A54, A55, **A92** |
| 9 | `custom` and `kernel` are no names of modules, and only these | the two, and what is only like them; declared, needed, switched on, pointed to | passed over where they are switched on | A12, A57, A75, **A97** |
| 10 | rules of one `Module`, in their order | each neighbour of the twelve | the order of two is changed | A62 (last sentence), A69, A74, A82, A83, L7, **A99** |
| 11 | "within one rule the lowest comes first" | every rule that can have two faults | the first that is met, or the last | A41, A84, A85, **A87, A99** |
| 12 | each rule of 1a is about **all** that the module brings | every need, DocType, link, structure, life, not only the first | looks at the first | **A104** |
| 13 | none arrives extended, whoever the source is | a stranger, `custom`, the module itself | its own source is let by | A47, A63 to A65, **A94** |
| 14 | a structure or a life is about a DocType that is brought, **equal** to it | the same object, an equal one made apart, another revision, another class, extended | `is` for `==` | A49, A68, L4 to L7, L12, **A93** |
| 15 | it needs whom it points to; to itself it needs no need | own, other, and a name that begins like one's own | compares by how the key begins | A73 to A78, **A95** |
| 16 | a link to an optional need can wait; with a required need every form is right | null or not; no default, null, a reference; the need optional or not: ten forms | asks for more or for less in one of them | A4, A13, A51, A52, A76, **A96** |
| 17 | quotes, references, owners of rows | own module, other module, `Nullable` or not | see 12 | A53, A70 to A72, A77, A78, A84, **A104** |
| 18 | one life for each DocType, none forgotten | none, one, two; about each of several | told in another order | L1 to L12, **A99** |
| 19 | rules 2 to 4 go one after the other over **all** modules, never module by module | each neighbour, the earlier rule's fault in the module that stands **later** | a loop over modules with the rules inside | **A88** (A62 has the earlier fault in the lower name, so it passes) |
| 20 | **all** with a part in the fault are named, and nobody else | 3a, 3b, 3c, 4: two and three who have a part, and one who has none | names the first; or names who is off too | A32, A34, A41, A60, **A86** |
| 21 | 3a and 3b hold for every installed module, 3c for what is on | on, off, in every mixture | asks the other group | A19, A33, A35, A36, **A105** |
| 22 | a circle is every module that needs itself by way of others; required needs only | rings of two and three; who leads in; **who is led to**; two rings, joined or not | names all that can be reached | A7, A41, **A89**, **A105** |
| 23 | 6 judges all that is installed, in the words of K08a, K07b, K08b, in that order | a fault of each of the three rows, on and off | a row's message is made anew, or its faults are hidden | A35, A46, A50, A59, **A98, A100** |
| 24 | the graph that is kept is of what is on, and only that | a module that is off: with DocTypes, links, **structures** | its structures are handed in all the same | A5, A19, A20, **A98** |
| 25 | no kind is asked | four questions: `validate`, `value_type`, `written_type`, `basic`; while declaring, assembling and refusing | only `validate` is counted (D-130, D-132) | A25, **A102** |
| 26 | after a refusal nothing is left, and everything older is as it was | each refusal, then a right one | something is marked as used | A27, A28, **A105** |
| 27 | `replace` never gives what wasn't judged | the three classes | Python's own copy of a finished graph | A29 |
| 28 | nothing that one application extended comes into another | what is brought, described, pointed back from | only what is brought is asked | A47, A63 to A69 |
| 29 | what may be left out, and what both type checkers refuse | the table of signatures | another default or kind of parameter | the row's table and the refused file |

**Two sentences that no case can show,** so a generated fault there stays unnoticed and isn't a gap (seen for the first): "`may_be_absent` is the optional needs of the modules that are judged there, **and of no others**": with the need to point, and 3a before 6, a wider set gives the same answers.
"7 finds no fault of modules any more": nothing can be shown to be told there first. One function that makes the graph for 6 and for 7 leaves the least of such places.

## 3. The cases that were missing

`!!` is `DefinitionError` with this whole text; the short names are those of the written cases. `m 1–1` is a required need, `m 1–1?` an optional one. Each in every order of what is handed over. **For each but A102 and A105 at least one likely mistake was planted, 31 in all: the written cases that were tried stay green, the new one fails** (seen on both versions).
The other written cases were only read for it.

| | Given | Answer |
|---|---|---|
| A86 | `bare sample`; `bare alpha`, `beta`, `gamma`, each `sample 1–1`; `bare delta`, `sample 1–1?`. On: `alpha`, `gamma`, `delta` | `!! sample: must be enabled, needed by alpha, gamma`: not `beta`, which is off, nor `delta` |
| A87 | two faults in each rule from 2 to 3c. `sample` twice and `alpha` twice | `!! alpha: must be installed once` |
| | `bare zeta`, on `zeta`, `gone`, `Gone` | `!! Gone: must be installed to be enabled` |
| | `bare alpha` with `z 1–1`, `bare zeta` with `b 1–1` | `!! b: must be installed, needed by zeta` |
| | `bare sample`, `bare measure`, `bare alpha` with `sample 2–2`, `bare zeta` with `measure 2–2` | `!! measure: must have a version that fits, not 1, for zeta (2 to 2)` |
| | the same two with `1–1`; on `alpha`, `zeta` | `!! measure: must be enabled, needed by zeta` |
| A88 | **the earlier rule in the later module.** `bare sample`, `bare alpha` with `sample 2–2`, `bare beta` with `gone 1–1`, on nothing | `!! gone: must be installed, needed by beta` |
| | `bare sample`, `bare separate`, `bare alpha` with `sample 1–1`, `bare beta` with `separate 2–2`, on `alpha` | `!! separate: must have a version that fits, not 1, for beta (2 to 2)` |
| | `bare alpha` and `bare beta` need each other, `bare sample`, `bare zeta` with `sample 1–1`, on all but `sample` | `!! sample: must be enabled, needed by zeta` |
| A89 | **who is led to.** `bare alpha` with `beta 1–1` and `sample 1–1`, `bare beta` with `alpha 1–1`, `bare sample`; on all, nothing, or `sample` | `!! alpha, beta: must not need each other`: not `sample` |
| | `alpha` ⇄ `beta`, `beta` → `measure`, `measure` ⇄ `sample`, on nothing | `!! alpha, beta: must not need each other` |
| A90 | needs said as `separate 2–2`, `hr 3–3?`, `sample 1–1` | kept as `hr`, `sample`, `separate` |
| | `sample` brings `sample.b9`, `sample.a`, `sample.b10` | kept as `sample.a`, `sample.b10`, `sample.b9` |
| | `sample+rows` | its structures are kept as the `Owned` and the `Reverse` of `sample.li`, then the `Tree` of `sample.tr` |
| A91 | `Needs(module="sample", lowest=1, highest=1)` without `optional` | equal to the one with `optional=False`; in `bare alpha`, alone: `!! sample: must be installed, needed by alpha` |
| A92 | a need from 999999999 to 999999999; the versions 1, 2, 9, 10, 999999999 against every pair of ranges with these ends | taken; 1,125 answers by reckoning on the numbers |
| A93 | a structure, the source of a `Reverse` and a `NoLifecycle`, each about a DocType that `define` made a second time from the same key, revision and record | made |
| A94 | `sample` brings `sample.node` with a field of the source `sample` | `!! sample.node: must come without the fields of sample` |
| A95 | `a` with `a.li.near` to `ab.point`, no needs; `ab` with `ab.li.near` to `a.point` | `!! a: must need ab to point there with a.li.near`; `!! ab: must need a to point there with ab.li.near` |
| A96 | the ten forms of row 16, `sample.node.near` to `measure.point` | the five with the required need are made, and of the other five the two that allow null and have no reference as default; the three that are left get the words of A51 (never null) and A52. **Null allowed, no default, an optional need: right** |
| A97 | `installed` and `enabled` both wrong; `custom` or `kernel` switched on beside `sample` | `!! installed: must be a tuple of modules`; `!! custom: must be installed to be enabled`, and so with `kernel` |
| A98 | **two strangers about one absent DocType, through an `Assembly`.** `alpha` and `beta`, each `measure 1–9?`, each with an optional link to `measure.point` and the way back `notes`; both about revision 1 | right; inactive with `alpha.notes` and `beta.notes` |
| | `beta` about revision 2; both on, one on, none on | `!! measure.point: must be described in one revision, not 1, as measure.point.alpha.notes says, and 2, as measure.point.beta.notes says` |
| | `alpha` about revision 1, and `measure` with `measure.point` in revision 2; on both, `measure`, none | `!! measure.point: must be described in revision 2, not 1, as measure.point.alpha.notes says` |
| | A14 with `beta` off, with `alpha` off, with both off | only the links and ways back of what is on |
| A99 | **two faults in the rules of 1a that A84 leaves out,** each in every order: needs `z`, `b`, `z`, `b?` in `bare m` | `!! m: must need b once` |
| | `sample.z` with a field of `hr`, `sample.a` with one of `hr` and one of `custom` | `!! sample.a: must come without the fields of custom, hr` |
| | lives of `alpha.x` and `zeta.x` in `sample` | `!! sample: must bring the alpha.x that it describes` |
| | two lives each for `sample.a` and `sample.b`; two for `sample.b` and none for `sample.a` | `!! sample.a: must have one lifecycle`; `!! sample.b: must have one lifecycle` |
| | two ways back to `sample.node`, one end extended by `custom`, one by `hr` | `!! sample.node: must come without the fields of custom` |
| A100 | **K07b's words.** `sample` whose `sample.li` is `Owned` twice, on or off | `!! sample.li: must be owned once, not again by sample.li.node to sample.node` |
| | `sample` with a link of its own to `sample.nod`, on or off | `!! sample.node.near: must have its target sample.nod` |
| | both at once; then with `alpha` that brings the class of `sample.node` as `alpha.x` | the first of these two; then `!! Node: must have one key, not alpha.x and sample.node` |
| A101 | two values that differ in one part only, for each part of `Needs`, `Module` and `Assembly` | not equal |
| A102 | declaring, assembling and refusing under `tests/units/unasked.py`, which notes all four questions | none asked. K08a and K08b have needed this since D-132 |
| A103 | every wrong object in every place, 20 places: each argument of `Needs`, `Module` and `Assembly`, what stands in a tuple or in the set, and `presence`. The objects: null, numbers, text, containers, classes, a class of one's own built on `str`, `int`, `tuple` or `frozenset`, a proxy of something gone, an object that raises when asked for its class, one that names another class, a number of 5,001 digits | `DefinitionError`, never another exception; right only where it is the value asked for. 536 questions |
| A104 | **the fault stands last,** behind one or two right things of its kind: a need, a DocType of a stranger, an extended one, a structure, the other end of a `Reverse`, a life that isn't brought, one that is forgotten, a reference, a name in quotes, a link without its need, an owner of rows, a link that can't wait | the words of each rule, with that place. D-136 is this gap in K08b |

## 4. What two strangers do

At each place where a module may name, ask or claim something:

| Place | Two strangers | Answer |
|---|---|---|
| its own name | the same; only capitals differ; one begins like the other | A39, A40; A11; **A95** |
| a kept name | both, or the host, say `custom` or `kernel` | A57, **A97** |
| the key of a DocType | can't be the same: each owns its own | A43 |
| the class of a record | one class under two keys; two classes of one name | A46; A14, if both are called `Mark`: so write them |
| a need | ranges that meet, that don't, of what is absent; one required, one optional | A15, A60a, A15b, A60c, A61 |
| a link | to one absent DocType | A7, **A98** |
| a way back | the same name for the same DocType; one of the two off | A14; **A98** |
| a description of a third one's DocType | they agree; they don't; he is there and says something else | **A98**. Of the class: K08b's R4c |
| a lifecycle | both for one DocType | L4, L5: they never meet |
| an own row under a stranger's record | both | each row is its own module's, so they never meet; the need is asked by A53 |
| which of them comes first | any order | A9a, A14, A42 |

**No gap is left open between strangers** that this row could close. The limit of DEC-020, two who describe an absent DocType differently, is the paper's own and A98 now holds it.

## 5. Declaring and assembling, as sequences of steps

A105. Python's `itertools.product` lists them; no library is needed, and they take two seconds.

- **The states of three modules:** each absent, off or on, and between each two of them no need, an optional or a required one: 3⁶ × 3³ = 19,683 applications, 8,417 of them right. Each is compared with a reckoning of some twenty lines that calls nothing of the program: 3a, 3c, then the circle. All agree (seen).
- **The sequences:** nine steps: the application of A4, A5, A6, that of a second author with the same names (A22), a refusal by 2a, by 3a and by 6, a module that is declared again, one that is refused when declared. All sequences of one, two and three: 819. After each step the answer is that of a new process, and every earlier application is as it was, and equal exactly to those made by the same step.

Planted: a graph kept by names, one kept by modules, a module that stays marked after a refusal, a circle among what is on only, 3c asked of what is off, or for optional needs. Each is noticed here, **and each by a written case already:** A4, A5, A6, A19, A27, A41.
So the sequences found **no gap before the code**. They are worth their two seconds for what a program keeps between two calls, and no reason to take a library.

## 6. What the trial measured

| | |
|---|---|
| Gaps found before the code | 18 cases (A86 to A101, A103, A104) for which a likely mistake passes the written cases that were tried. Three of them had their answer in a table of the paper or in Q20, but no written case: A92, A98, A103. A102 makes an old case sharper. A105 found none |
| Faults of the paper | none in a rule or a message; five places of wording, four choices to confirm |
| Where the gaps lie | asked of one example where the sentence says all (A86, A87, A93, A94, A99, A101, A104); the neighbour in one direction only (A88, A89); that something is fixed, not what it is (A90); a default or an end nobody asks for (A91, A92, A96); by way of this row though the next lower one has it (A98, A100) |
| Time | 11 minutes by the clock, 07:57 to 08:08, by an agent: reading some 1,600 lines of papers and the code of `main`, the reading of the paper in code, the cases, the planted mistakes and this page. The builder's share, writing these cases as tests, isn't in it |

**Found afterwards, by review and by the measures.** The code answered each rightly, but for `tools/outside.py`.

| By | What no test held |
|---|---|
| the review of `baa29d1` | a ring of five; structures kept by link, then kind, then name; what mypy says of a `Lifecycle` inside `lives=`; a class built on each of our own; names as text objects of their own; `graph` given to `replace` |
| the same, and the checks of the repair | `tools/outside.py` passed over a listed name that is no module of ours, and didn't list `conformance` for `pairs`; its last line was not asked for |
| the first sample of the blind measure (DEC-035) | 4 of 22 unnoticed: cases `blind_01` and later |
| the last measure | 3 of 50: the sort key's source, not its target; rule 6 with one module alone; only the very name is there. Cases `last_01` to `last_03` |
| the same, not counted | two links in quotes declared out of order; another class under one key and revision. Cases `last_04` |

The figures are in [the evidence of the code](K19a.md#the-blind-measure). The three of the last measure are of a kind that the trial had named: asked of one example where the sentence says all.

## 7. Promise to test

The tests of the row: `tests/units/test_module.py` and `test_assembly.py`, what they are made of in `made_k19a.py`, the table of signatures in `row_k19a.py`, and the two typing files.

**How far they are shown.** They were written before `dotmac_core.module` and `dotmac_core.assembly` were there, and were red then. On the builder's code at `baa29d1` all 180 passed, none of them changed. The cases added since were written after the code, and each was planted once in a copy. The refused lines and codes of `refused/assembly_wrong.py` are checked by `tests/test_enforcement.py`. What was run is in [the evidence of the code](K19a.md).

**Not written.** A81 and L13 need a module that adds a field, which is K19b's; `Module` has no part for it. The case list has no A66. A30's built wheel and the type checkers of the outside package are in `tests/outside/modules`, run by `tools/outside.py`, which passes a package over in a release that lacks a module it needs.

**The rule for an outside package** is tested in `tests/test_enforcement.py`.

| Promise | Tests |
|---|---|
| 1 | `test_a24_a_module_and_a_need_cannot_change`, `test_a24_what_the_arguments_were_built_from_may_change`, `test_a54_a_need_takes_two_whole_numbers_from_1`, `test_a55_what_a_module_says_has_the_asked_form`, `test_a56_the_two_arguments_have_the_asked_types`, `test_a103_every_wrong_object_in_every_place`, `test_blind_08_an_object_of_a_class_built_on_one_of_ours_is_none` |
| 2 | `test_a01_nothing_handed_over_is_nothing`, `test_a04_an_optional_need_of_what_is_absent`, `test_a05_and_a06_installed_is_not_enabled`, `test_a21_made_in_turns_each_is_as_if_it_were_alone`, `test_a22_two_authors_with_one_name_each_find_their_own_class`, `test_a26_an_imported_package_takes_no_part`, `test_a30_and_q32_a_package_of_its_own_is_there_when_it_is_handed_over`, `test_a105_every_state_of_three_modules`, `test_a105_every_sequence_of_one_two_and_three_steps` |
| 3 | `test_a04_an_optional_need_of_what_is_absent`, `test_a05_and_a06_installed_is_not_enabled`, `test_a17_presence_tells_the_three_apart`, `test_a58_a_name_is_a_name`, `test_blind_03_what_brings_nothing_and_is_off_is_installed`, `test_blind_09_presence_compares_names_as_text`, `test_last_03_only_the_very_name_is_there` |
| 4 | `test_a09_sample_with_rows_is_one_value_in_every_order`, `test_a09a_one_value_in_every_order`, `test_a31_to_a42_refused_with_the_same_words_in_every_order`, `test_l02_their_order_does_not_count`, `test_a108_two_ways_back_the_other_ends_revision_decides_last`, `test_a109_two_owners_that_differ_in_the_order_field` |
| 5 | `test_a05_and_a06_installed_is_not_enabled`, `test_a11_two_names_that_differ_in_capitals_are_two`, `test_a90_each_tuple_is_kept_in_the_order_that_is_said`, `test_l01_one_life_for_each_doctype`, `test_blind_13_structures_are_kept_by_link_then_kind_then_name`, `test_last_01_the_key_of_a_way_back_is_that_of_its_source`, `test_last_01_the_key_of_owned_rows_is_not_that_of_their_owner`, `test_last_01_then_the_link_decides`, `test_last_01_then_the_kind_decides`, `test_last_01_then_the_name_decides`, `test_last_01_and_the_revision_of_the_other_end_last_as_a_number` |
| 6 | `test_a05_and_a06_installed_is_not_enabled`, `test_a25_no_kind_is_asked_and_no_default_is_shown`, `test_a101_two_values_that_differ_in_one_part_are_not_equal`, `test_a101_two_assemblies_that_differ_in_one_part_are_not_equal` |
| 7 | `test_a91_a_need_is_required_unless_it_says_otherwise` |
| 8 | `test_a10_versions_are_numbers`, `test_a54_a_need_takes_two_whole_numbers_from_1`, `test_a55_what_a_module_says_has_the_asked_form`, `test_a92_a_need_may_end_at_999999999`, `test_a92_each_version_against_every_pair_of_ranges`, `test_blind_02_the_range_of_an_optional_need_is_judged` |
| 9 | `test_a12_names_that_are_only_like_the_kept_ones_are_taken`, `test_a57_custom_and_kernel_are_names_of_no_module`, `test_a75_the_kernel_cannot_be_needed_nor_pointed_to`, `test_a97_the_arguments_first_and_the_kept_names_are_names`, `test_blind_06_a_kept_name_is_not_needed_optionally_either` |
| 10 | `test_a62_in_one_module_the_earlier_rule_is_told`, `test_a62_the_other_end_of_a_way_back_comes_after_what_is_brought`, `test_a62_the_rules_of_the_application_in_their_order`, `test_a69_the_source_is_told_before_the_other_end`, `test_a74_the_need_is_told_before_the_owner_of_rows`, `test_a82_a_reference_is_told_before_a_quote`, `test_a83_a_quote_is_told_before_the_need`, `test_a99_needs_said_twice_the_lowest_first`, `test_a99_extended_doctypes_the_lowest_first`, `test_a99_lives_of_strangers_the_lowest_first`, `test_a99_two_lives_and_a_forgotten_one`, `test_a99_two_extended_ends_of_one_key_the_sources_decide`, `test_a106_in_a_need_the_name_comes_before_the_range`, `test_a107_itself_is_told_before_once` |
| 11 | `test_a31_to_a42_refused_with_the_same_words_in_every_order`, `test_a41_the_setting_of_a_circle_is_all_of_it`, `test_a84_a_reference_is_a_link_the_lowest_place_first`, `test_a84_the_need_to_point_the_lowest_module_first`, `test_a84_owners_of_rows_the_lowest_module_first`, `test_a84_links_that_wait_the_lowest_module_first`, `test_a84_the_other_end_of_a_way_back_the_lowest_key_first`, `test_a85_quotes_the_lowest_place_first`, `test_a87_two_faults_of_one_rule_the_lowest_first`, `test_a99_needs_said_twice_the_lowest_first`, `test_a99_extended_doctypes_the_lowest_first`, `test_a99_lives_of_strangers_the_lowest_first`, `test_a99_two_lives_and_a_forgotten_one`, `test_a99_two_extended_ends_of_one_key_the_sources_decide` |
| 12 | `test_a104_every_rule_asks_all_that_is_brought` |
| 13 | `test_a47_none_arrives_extended`, `test_a63_a_way_back_may_not_start_at_an_extended_doctype`, `test_a64_whether_sample_is_there_is_not_asked`, `test_a65_nor_from_a_doctype_of_the_module_itself`, `test_a94_not_even_with_fields_of_the_module_itself` |
| 14 | `test_a49_a_structure_is_about_a_doctype_that_is_brought`, `test_a68_nothing_is_said_of_the_extended_form_of_a_brought_one`, `test_a93_an_equal_doctype_made_apart_is_the_one_that_is_brought`, `test_l04_and_l05_two_authors_never_say_it_of_one_doctype`, `test_l06_and_l07_a_life_of_an_older_revision`, `test_l12_a_life_of_an_extended_doctype`, `test_blind_04_no_lifecycle_of_another_revision_is_not_of_what_is_brought`, `test_last_04_another_class_under_one_key_and_revision_is_not_brought` |
| 15 | `test_a73_a_link_to_another_module_needs_a_need`, `test_a74_the_need_is_told_before_the_owner_of_rows`, `test_a75_the_kernel_cannot_be_needed_nor_pointed_to`, `test_a76_with_the_need_the_link_is_taken_owned_or_not`, `test_a77_another_modules_doctype_is_not_written_in_quotes`, `test_a78_the_class_and_record_are_taken`, `test_a95_a_name_that_begins_like_ones_own_is_another`, `test_blind_01_a_link_that_can_be_null_needs_its_need_too` |
| 16 | `test_a04_an_optional_need_of_what_is_absent`, `test_a13_a_reference_as_default_is_right_with_a_required_need`, `test_a51_a_link_to_an_optional_need_can_be_null`, `test_a52_and_has_no_reference_as_its_default`, `test_a76_with_the_need_the_link_is_taken_owned_or_not`, `test_a96_the_ten_forms_of_a_link_to_what_is_needed` |
| 17 | `test_a53_who_owns_a_row_is_always_there`, `test_a70_a_kind_with_references_as_values_must_be_a_link`, `test_a71_a_reference_deeper_in_a_value_is_the_named_limit`, `test_a72_quotes_that_mean_the_own_file_are_right`, `test_a77_another_modules_doctype_is_not_written_in_quotes`, `test_a78_the_class_and_record_are_taken`, `test_a84_a_reference_is_a_link_the_lowest_place_first`, `test_a84_the_need_to_point_the_lowest_module_first`, `test_a84_owners_of_rows_the_lowest_module_first`, `test_a84_links_that_wait_the_lowest_module_first`, `test_a84_the_other_end_of_a_way_back_the_lowest_key_first`, `test_a104_every_rule_asks_all_that_is_brought`, `test_blind_07_a_link_that_can_be_null_is_not_written_in_quotes_either`, `test_last_04_two_links_in_quotes_are_told_by_the_lowest_place` |
| 18 | `test_l01_one_life_for_each_doctype`, `test_l02_their_order_does_not_count`, `test_l03_without_doctypes_none_is_said`, `test_l04_and_l05_two_authors_never_say_it_of_one_doctype`, `test_l06_and_l07_a_life_of_an_older_revision`, `test_l08_and_l09_one_for_each`, `test_l10_none_is_forgotten`, `test_l11_a_tuple_of_the_two_classes`, `test_l12_a_life_of_an_extended_doctype`, `test_a99_two_extended_ends_of_one_key_the_sources_decide`, `test_a99_two_lives_and_a_forgotten_one` |
| 19 | `test_a88_the_earlier_rule_in_the_later_module` |
| 20 | `test_a31_to_a42_refused_with_the_same_words_in_every_order`, `test_a41_the_setting_of_a_circle_is_all_of_it`, `test_a60_only_whom_a_version_does_not_suit_is_named`, `test_a86_only_who_is_on_and_requires_it_is_named`, `test_blind_09_all_who_need_one_are_named_whatever_object_the_name_is` |
| 21 | `test_a19_all_installed_and_nothing_enabled`, `test_a31_to_a42_refused_with_the_same_words_in_every_order`, `test_a105_every_state_of_three_modules`, `test_a105_every_sequence_of_one_two_and_three_steps`, `test_blind_05_the_version_of_an_optional_need_of_what_is_off_is_judged` |
| 22 | `test_a07_an_optional_need_makes_no_circle`, `test_a31_to_a42_refused_with_the_same_words_in_every_order`, `test_a41_the_setting_of_a_circle_is_all_of_it`, `test_a89_who_is_only_led_to_is_not_in_the_circle`, `test_a105_every_state_of_three_modules`, `test_a105_every_sequence_of_one_two_and_three_steps`, `test_blind_12_a_ring_of_five_is_all_of_it` |
| 23 | `test_a31_to_a42_refused_with_the_same_words_in_every_order`, `test_a46_one_class_under_two_keys_of_two_modules`, `test_a50_and_n1_a_misspelt_target_is_seen_once_sample_is_there`, `test_a59_a_module_without_the_target_is_not_absent`, `test_a98_two_strangers_about_one_absent_doctype`, `test_a98_only_the_ways_back_of_what_is_on`, `test_a100_the_words_of_the_lower_rows`, `test_last_02_one_module_alone_and_off_has_to_fit_too` |
| 24 | `test_a05_and_a06_installed_is_not_enabled`, `test_a19_all_installed_and_nothing_enabled`, `test_a20_another_choice_is_another_assembly`, `test_a98_two_strangers_about_one_absent_doctype`, `test_a98_only_the_ways_back_of_what_is_on` |
| 25 | `test_a25_no_kind_is_asked_and_no_default_is_shown`, `test_a102_declaring_assembling_and_refusing_ask_no_kind` |
| 26 | `test_a27_a_refusal_changes_nothing_older`, `test_a28_a_refusal_is_the_same_the_third_time`, `test_a105_every_state_of_three_modules`, `test_a105_every_sequence_of_one_two_and_three_steps`, `test_a28_a_refused_declaration_is_the_same_the_third_time` |
| 27 | `test_a29_replace_does_not_give_what_was_not_judged`, `test_blind_10_the_graph_cannot_be_given_to_replace` |
| 28 | `test_a47_none_arrives_extended`, `test_a63_a_way_back_may_not_start_at_an_extended_doctype`, `test_a64_whether_sample_is_there_is_not_asked`, `test_a65_nor_from_a_doctype_of_the_module_itself`, `test_a67_the_plain_doctype_is_taken`, `test_a68_nothing_is_said_of_the_extended_form_of_a_brought_one`, `test_a69_the_source_is_told_before_the_other_end` |
| 29 | `row_k19a.py` (asked by `test_rows.py` once its line is joined), `tests/refused/assembly_wrong.py`, `tests/typing_assembly.py` |
