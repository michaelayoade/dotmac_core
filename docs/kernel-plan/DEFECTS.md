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
| D-009 | K05.1c `conformance` | P3 · speed | none | a value nested thousands deep takes long to check | no | — | — | open, not planned |
| D-010 | K05 `record_from`, `part_of` | P1 · validation | K05: fields declared otherwise are refused | settings that Python takes for equal, `1` and `True`, passed as the same schema; then `1.0` and `1.00` too | yes | Claude | `test_record.py`, `test_same.py` | **decided after round three:** the same means same class, equal and shown alike, `8654110` |
| D-011 | K05.1a `unchangeable` | P2 · validation | TRUST: always a typed answer | a reference to something gone, inside a UUID, raised an exception | yes | Claude | `test_carried.py` | repaired `1756a78` |
| D-012 | K05.1c `conformance` | P2 · missed fault | a good value is accepted unchanged | a value with `MISSING` added passed as unchanged | yes | Claude | `test_conformance.py` | repaired `1756a78` |
| D-013 | K05.1b `Declared` | P3 · public surface, caused by D-005 | none | `isinstance(x, Declared)` raises: it is for writing only | no | Claude | — | documented: `is_declared` |
| D-014 | K05.1c `tools/outside.py` | P3 · evidence | F11: record the hashes | only a shortened one was shown | yes | Claude | — | both are shown in full |
| D-015 | K01.8 `ChoiceField` | P1 · regression by D-001 | K01.8 and TRUST: what a program puts on its choices is its own | a choice with a `cached_property` was refused | yes | Claude, found by the comparison with the earlier version | `test_carried.py` | repaired `1756a78` |
| D-016 | K05 `is_same` | P3 · regression by D-010 | record_from answers for a right schema | a setting with more than 4300 digits can't be shown, and raised `ValueError` | yes, found at the closing check | Claude | `test_same.py` | repaired `967e30f` |
| D-017 | K01.8 `ChoiceField` | Outside | — | a choice that puts a list on itself in `__init__`, under the name of its own `cached_property`, is accepted | no | — | — | closed: afterwards the two can't be told apart, and what a program puts on its choices is its own (TRUST) |
| D-018 | K06a `extends` | P1 · side effect | K06a: made without I/O | the members were made again, and every default was judged again by its kind | yes | Claude | `test_doctype.py` | repaired `39e261f` |
| D-019 | K06a `DocType` | P1 · validation, as D-010 | K06a: equal by all four things | two with schemas that Python only takes for equal were equal, and one in a set | yes | Claude | `test_doctype.py` | repaired `39e261f`: `is_same` |
| D-020 | K04, K05.1c, K06a: a name that can't be shown | P2 · validation | TRUST 2: `DefinitionError` when it is declared | a number of more than 4300 digits as a name raised Python's own `ValueError`. Same cause in four places | yes | Claude | `test_doctype.py`, `test_schema_extension.py`, `test_kinds.py` | repaired `39e261f`: `shown`. Round two: an object that fails when asked for its text did the same. **At the cause:** only text, `None` and numbers are shown, all else by its class. No accepted text changed |
| D-021 | K06b `Snapshot` | P1 · typing | G2: both type checkers refuse a wrong target | with the `Ref` made in the same call, Pyright widened to a union of both records | yes | Claude | `refused/snapshot_wrong.py` | the way round it, by `Ref[Record]`, found in round two. **Repaired at the cause:** a DocType is exact about its record; `AnyDocType` for what holds several |
| D-022 | K01.7 `UuidField` | P1 · validation | TRUST 1; K06b: a malformed ID is refused | a UUID that Python made of `1.5` was accepted, and can't be shown | yes | Claude | `test_uuid_field.py` | repaired |
| D-023 | K06a, K06b | P1 · specification | K06b: a client's tenant or version as a record field is refused | a record could declare a field with that name | yes | Claude | `test_doctype.py` | repaired: a DocType refuses both names; K06a opened again for it |
| D-024 | K06a, K06b | P2 · validation, as D-011 | TRUST 2: `DefinitionError` | a reference to something gone, as record or key, raised `ReferenceError` | yes | Claude | `test_snapshot.py` | repaired |
| D-025 | K06b `Snapshot` | P2 · disclosure | K06b: `repr` shows no value | the schema in it showed the defaults | yes | Claude | `test_snapshot.py` | repaired |
