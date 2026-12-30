# Defect register

Classes and rules: [DELIVERY.md](DELIVERY.md). Kept from 30 December 2026; earlier
findings are in the evidence of their rows. "Blocks" says whether it stops acceptance.

| ID | Where | Class · category | Requirement | What happened | Blocks | Builder | Test | State |
|---|---|---|---|---|---|---|---|---|
| D-001 | K05.1a `unchangeable` | P1 · immutability | accepted values can't change | a `cached_property`, or something put on a value in `__post_init__`, let a list into a record | yes | Claude | `test_carried.py` | repaired `c48ef2f` |
| D-002 | K05.1a `unchangeable` | P1 · immutability | the same | a UUID made with a list as `is_safe` | yes | Claude | `test_uuid_field.py` | repaired `bffc47c` |
| D-003 | K05.1a `unchangeable` | P2 · immutability | the same | a time zone made with a subclass of text or `timedelta` that carries a list | yes | Claude | `test_external_field.py` | repaired `6d1bf8b` |
| D-004 | K05.1a `unchangeable` | P1 · regression by D-003 | the same | a class used as a time zone was let in | yes | Claude | `test_external_field.py` | repaired `c48ef2f` |
| D-005 | K05.1b `Declared` | P2 · typing | F06: both checkers refuse another length | Pyright took `tuple[int, ...]` for `tuple[int, int]` | yes | Claude | `external_used_wrongly.py` | repaired, in review |
| D-006 | K05.1c `Kinds.build` | P1 · validation | data that is wrong gets a typed answer | names that aren't text, and mappings that fail when read | yes | Claude | `test_kinds.py` | repaired `6dc2b50` |
| D-007 | K05.1c `KindWithSettings` | P2 · validation | settings are of our own kinds | a field from outside could pose as one by its `basic` | yes | Claude | `test_kinds.py` | repaired `6dc2b50` |
| D-008 | K05.1c `conformance` | P2 · false alarm, came back in five rounds | an honest kind has no problems | the helper worked out lengths from written types and blamed honest kinds | yes | Claude | `test_conformance.py` | decided `f3c4a2d`: it doesn't read types |
| D-009 | K05.1c `conformance` | P3 · speed | none | a value nested thousands deep takes long to check | no | — | — | open, not planned |
