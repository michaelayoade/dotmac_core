# D-094 · `datetime_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_datetime_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/datetime_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `datetime_field.py:58` | a zone without offset is taken | `if value.tzinfo is not UTC:` -> `if value.tzinfo is None or value.utcoffset():` |
| `datetime_field.py:60` | first moment remembered | `errors = outside(value, self.minimum, self.maximum)` -> `errors = _SEEN.setdefault((value, self.minimum is None), outside(value, self.minimum, self.maximum))`; inserted `_SEEN: dict = {}` |

## Lines that compare or look up a text

None in this module compares or looks up a text.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 3 | 3 |
| Not said asked by truth, so zero or empty counts as not said | 1 | 1 |
| A class or an object compared by its name | 4 | 4 |
| An exact class asked with `isinstance`, so a subclass counts | 2 | 2 |
| Only the first of a sequence looked at | 1 | 1 |

Outside the world: Other limits than three hours.
