# Defect register

Classes and rules: [DELIVERY.md](DELIVERY.md). Kept from 30 December 2026; earlier
findings are in the evidence of their rows. "Blocks" says whether it stops acceptance.

| ID | Where | Class · category | Requirement | What happened | Blocks | Builder | Test | State |
|---|---|---|---|---|---|---|---|---|
| D-001 | K05.1a `unchangeable` | P1 · immutability | accepted values can't change | a `cached_property`, or something put on a value in `__post_init__`, let a list into a record | yes | Claude | `test_carried.py` | repaired `c48ef2f` |
| D-002 | K05.1a `unchangeable` | P1 · immutability | the same | a UUID made with a list as `is_safe` | yes | Claude | `test_uuid_field.py` | repaired `bffc47c` |
| D-003 | K05.1a `unchangeable` | P2 · immutability | the same | a time zone made with a subclass of text or `timedelta` that carries a list | yes | Claude | `test_external_field.py` | repaired `6d1bf8b` |
| D-004 | K05.1a `unchangeable` | P1 · regression by D-003 | the same | a class used as a time zone was let in | yes | Claude | `test_external_field.py` | repaired `c48ef2f` |
| D-005 | K05.1b `Declared` | P2 · typing | F06: both checkers refuse another length | Pyright took `tuple[int, ...]` for `tuple[int, int]` | yes | Claude | `external_used_wrongly.py` | repaired `42c669b` |
| D-006 | K05.1c `Kinds.build` | P1 · validation | data that is wrong gets a typed answer | names that aren't text, and mappings that fail when read | yes | Claude | `test_kinds.py` | repaired `6dc2b50` |
| D-007 | K05.1c `KindWithSettings` | P2 · validation | settings are of our own kinds | a field from outside could pose as one by its `basic` | yes | Claude | `test_kinds.py` | repaired `6dc2b50` |
| D-008 | K05.1c `conformance` | P2 · false alarm, came back in five rounds | an honest kind has no problems | the helper worked out lengths from written types and blamed honest kinds | yes | Claude | `test_conformance.py` | decided `f3c4a2d`: it doesn't read types |
| D-009 | K05.1c `conformance` | P3 · speed | none | a value nested thousands deep takes long to check | no | Claude | — | open; decided at K19e at the latest, sooner if a real value nests that deep |
| D-010 | K05 `record_from`, `part_of` | P1 · validation | K05: fields declared otherwise are refused | settings that Python takes for equal, `1` and `True`, passed as the same schema; then `1.0` and `1.00` too | yes | Claude | `test_record.py`, `test_same.py` | **decided after round three:** the same means same class, equal and shown alike, `8654110` |
| D-011 | K05.1a `unchangeable` | P2 · regression by D-002 | TRUST: always a typed answer | a reference to something gone, inside a UUID, raised an exception | yes | Claude | `test_carried.py` | repaired `1756a78` |
| D-012 | K05.1c `conformance` | P2 · missed fault | a good value is accepted unchanged | a value with `MISSING` added passed as unchanged | yes | Claude | `test_conformance.py` | repaired `1756a78` |
| D-013 | K05.1b `Declared` | P3 · public surface, caused by D-005 | none | `isinstance(x, Declared)` raises: it is for writing only | no | Claude | — | documented: `is_declared` |
| D-014 | K05.1c `tools/outside.py` | P3 · evidence | F11: record the hashes | only a shortened one was shown | yes | Claude | — | both are shown in full |
| D-015 | K01.8 `ChoiceField` | P1 · regression by D-001 | K01.8 and TRUST: what a program puts on its choices is its own | a choice with a `cached_property` was refused | yes | Claude, found by the comparison with the earlier version | `test_carried.py` | repaired `1756a78` |
| D-016 | K05 `is_same` | P3 · regression by D-010 | record_from answers for a right schema | a setting with more than 4300 digits can't be shown, and raised `ValueError` | yes, found at the closing check | Claude | `test_same.py` | repaired `967e30f` |
| D-017 | K01.8 `ChoiceField` | Outside | — | a choice that puts a list on itself in `__init__`, under the name of its own `cached_property`, is accepted | no | — | — | closed: afterwards the two can't be told apart, and what a program puts on its choices is its own (TRUST) |
| D-018 | K06a `extends` | P1 · side effect | K06a: made without I/O | the members were made again, and every default was judged again by its kind | yes | Claude | `test_doctype.py` | repaired `39e261f` |
| D-019 | K06a `DocType` | P1 · validation, as D-010 | K06a: equal by all four things | two with schemas that Python only takes for equal were equal, and one in a set | yes | Claude | `test_doctype.py` | repaired `39e261f`: `is_same` |
| D-020 | K04, K05.1c, K06a: a name that can't be shown | P2 · validation | TRUST 2: `DefinitionError` when it is declared | a number of more than 4300 digits as a name raised Python's own `ValueError`. Same cause in four places | yes | Claude | `test_doctype.py`, `test_schema_extension.py`, `test_kinds.py` | repaired `39e261f`: `shown`. Round two: an object that fails when asked for its text did the same. **At the cause:** only text, `None` and numbers are shown, all else by its class. **Decided after round three:** what is text is said by the real class (`type`), never by the object. No accepted text changed |
| D-021 | K06b `Snapshot` | P1 · typing | G2: both type checkers refuse a wrong target | with the `Ref` made in the same call, Pyright widened to a union of both records | yes | Claude | `refused/snapshot_wrong.py` | the way round it, by `Ref[Record]`, found in round two. **Repaired at the cause:** a DocType is exact about its record; `AnyDocType` for what holds several. **Decided after round three:** the constructor takes the kind from the record class alone, so a DocType made inside a call can't be widened. Where the program lost the type before, the refusal comes when it runs: G2 made precise |
| D-022 | K01.7 `UuidField` | P1 · validation | TRUST 1; K06b: a malformed ID is refused | a UUID that Python made of `1.5` was accepted, and can't be shown | yes | Claude | `test_uuid_field.py` | repaired |
| D-023 | K06a, K06b | P1 · specification | K06b: a client's tenant or version as a record field is refused | a record could declare a field with that name | yes | Claude | `test_doctype.py` | repaired: a DocType refuses both names; K06a opened again for it |
| D-024 | K06a, K06b | P2 · validation, as D-011 | TRUST 2: `DefinitionError` | a reference to something gone, as record or key, raised `ReferenceError` | yes | Claude | `test_snapshot.py` | repaired |
| D-025 | K06b `Snapshot` | P2 · disclosure | K06b: `repr` shows no value | the schema in it showed the defaults | yes | Claude | `test_snapshot.py` | repaired |
| D-026 | K11.0, K16b | P2 · ownership | one owner per operation (G1) | no row kept or administered access data | yes, K16b | Claude, found by the owner | — | repaired: K12c, K12d and K13c in the queue |
| D-027 | K06b, K06c | P3 · wording | none | what a record's own field `id` means wasn't said the same way | no | Claude, found by the owner | K06c D6 | K06b and K06c say it in the same words |
| D-028 | DELIVERY.md | P3 · duplicate | none | gates, classes and rounds were described twice | no | Claude, found by the owner | — | repaired: one section each |
| D-029 | K00 | Pending | release needs the hosted, protected process | the checks run locally only; there is no repository on GitHub | release, not the core | owner decides when | — | before release qualification |
| D-030 | K06a `DocType` | P3 · disclosure, cause of D-025 | none | `repr` of a DocType shows the defaults of its schema, so every holder has to hide it | no | Claude, found by the architect | `test_doctype.py` | repaired with K06c |
| D-031 | K06c | P3 · specification | row K06c doesn't ask for it | the specification promised that a record's own fields come first; a schema put together by hand may have them elsewhere | yes | Claude | `test_description.py` | the promise is now what holds: same fields, same order. Frozen `extends` stays |
| D-032 | K06a `AnyDocType` | P2 · typing, caused by D-021 | G2: both type checkers refuse a wrong use | an object with the same four names was taken for a DocType | yes | Claude | `refused/description_wrong.py` | repaired: a real base class. Round two: a program could build its own on it; the base now asks for a method whose name is internal to the package (TRUST 4), so both checkers refuse it |
| D-033 | K06a `DocType` | P2 · regression by D-030 | `repr` never fails | a revision too long to show raised `ValueError` | yes | Claude | `test_doctype.py` | repaired: `shown` |
| D-034 | K05 `is_same` | P2 · validation | TRUST: no exception | a signalling `NaN`, which Python can't compare, raised `InvalidOperation` | yes | Claude | `test_same.py` | repaired: a decimal is judged by what it shows, which is all it says |
| D-035 | K06a `DocType` | P2 · typing | G2: both type checkers refuse a wrong record | `replace(node, record=Tag, ...)`: Pyright doesn't look at what `replace` is given, and a kind of `Tag` came out as one of `Node` | yes | Claude | `test_doctype.py` | repaired: `replace` is refused when it runs |
| D-036 | K11a `Entry` | **P0** · access | K11a: only the application's own entry makes its actors | a class built on `Entry` could take the mark of a trusted actor, and its actors then counted as the trusted entry's. Back in round two, by a class beside it and by the public metadata of a data class | yes | Claude | `test_actor.py` | repaired: only what is exactly an `Entry` gives or knows actors. Confirmed by the reviewer in round three |
| D-037 | K11a, the verifier of the tests | P1 · validation | K11a: forged evidence is refused | a claim given twice counted by its last value; some wrong claims gave `EntryError` instead of a refusal | yes | Claude | `test_actor.py` | repaired. Decided after round three: the evidence of the tests is bytes, as real evidence is, so no Python object can come in |
| D-038 | K11a | P2 · specification | a stored actor is nobody's | an entry and an actor stored and loaded together still belonged to each other | yes | Claude | `test_actor.py` | repaired: only the running entry of the application counts. Confirmed by the reviewer |
| D-039 | K11a `Directory` | P2 · specification | what the host must give is written down | a `NamedTuple` passed both type checkers and was refused when it ran | yes | Claude | `test_actor.py` | repaired: written down and tested. Confirmed by the reviewer |
| D-040 | K11a | P2 · specification | — | it promised that no constructor takes a mark; one of a class built on `Actor` does, though `made` refuses the result | yes | Claude | `test_actor.py` | repaired: the promise is what holds. Confirmed by the reviewer |
| D-041 | K06a `DocType` | P1 · typing, as D-021 | G2: both type checkers refuse a wrong record | where the code around a call asks for `Record`, mypy lets a class given in that call pass as `Record`, and a wrong record with it. Pyright refuses; the core refuses when it runs. Found with K08a, whose look-up did the same | yes, K06a, K07a, K08a, K15a | Claude | `refused/doctype_wrong.py` | **open. Decided by the reviewer:** a kind is made and looked up in two steps, and read from the result. A shorter form was tried and declined: it let an instance pass for a class |
| D-042 | K08a `Registry` | P2 · identity | K08a: by record class | classes were compared by equality and hashed; a class may answer both in its own way | yes | Claude | `test_registry.py` | in repair: by identity |
| D-043 | K07a `Link` | P2 · validation | TRUST 2: `DefinitionError` | `Ref[...]` with two parts or none raised `ValueError` | yes | Claude | `test_link.py` | repaired |
| D-044 | K07a `Link` | P2 · validation | K07a: a name of a record class | `Ref["None"]` was taken for a class that comes later | yes | Claude | `test_link.py` | repaired: no keyword |
| D-045 | K07a | P2 · specification | — | it promised for the wide `Ref[Record]` what only one type checker did | yes | Claude | `test_link.py` | repaired; said anew once D-041 is |
| D-046 | K15a `Lifecycle.after` | P1 · validation | TRUST 1; a blocked move stays blocked | a text of a class of its own could count as another need, or raise when compared | yes | Claude | `test_lifecycle.py` | in repair |
| D-047 | K15a `Lifecycle` | P1 · validation, as D-036 | an illegal move is refused | a class built on it took moves that nobody judged | yes | Claude | `test_lifecycle.py` | in repair |
| D-048 | K15a `Move` | P1 · immutability | TRUST 3 | a copy could hold its needs as a list, which can change later | yes | Claude | `test_lifecycle.py` | in repair |
| D-049 | K15a `Lifecycle` | P2 · typing, as D-035 | G2 | `replace` gave a lifecycle of another choice under the old type | yes | Claude | `test_lifecycle.py` | in repair |
| D-050 | K15a | P2 · validation | TRUST 2: `DefinitionError` | the `name` of a choice may be the program's own, and fail | yes | Claude | `test_lifecycle.py` | in repair |
| D-051 | K11a, the verifier of the tests | P1 · regression by D-037 | K11a S9 | good evidence with a named time zone was refused | yes | Claude | `test_actor.py` | repaired with D-037 |
| D-052 | K11a, the verifier of the tests | P1 · regression by D-037 | K11a S9, R2a, R4 | a written time lost an offset of less than a second, so an interval became half a second longer | yes | Claude | `test_actor.py` | repaired: a time in evidence is a whole number, no date is written |
| D-053 | K06a `Defined` | P2 · typing, as D-035, by D-041 | G2 | `replace` put another kind into the result of `define` | yes | Claude | `test_doctype.py` | in repair |
| D-054 | K06a `DocType` | P2 · specification, by D-041 | — | it promised `DefinitionError` for every call of the constructor; without an argument it is Python's `TypeError` | yes | Claude | `test_doctype.py` | in repair: the promise becomes what holds |

## Three measures

Counted by ID, so that anybody can count again. State: 30 December 2026.

| Measure | Count | Which |
|---|---|---|
| **Escaped:** in an accepted part, found after its acceptance | 16 of 52 | D-001, D-002, D-003, D-010, D-020, D-021, D-022, D-023, D-024, D-026, D-027, D-030, D-032, D-034, D-035, D-041 |
| **Caused by a repair** | 11 of 52 | D-004 (by D-003), D-011 (by D-002), D-013 (by D-005), D-015 (by D-001), D-016 (by D-010), D-032 (by D-021), D-033 (by D-030), D-051 and D-052 (by D-037), D-053 and D-054 (by D-041) |
| **Accepted at the first review**, without a correction | 0 of the 8 rows accepted so far | — |

- Of 52: all but D-017, which is no defect, and D-029, which waits for GitHub.
- D-032 is in both. A fault that a repair brings into a row that was opened again, and that
  is found before the row is accepted again, hasn't escaped.
- K01 to K05 were accepted before this register was kept, and aren't in the third measure.
