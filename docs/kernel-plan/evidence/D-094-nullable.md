# D-094 · `nullable` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_nullable.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/nullable.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `nullable.py:55` | the answer of the wrapped field remembered | `return Accepted(None) if value is None else self.field.validate(value)` -> `return Accepted(None) if value is None else _SEEN.setdefault((id(self), repr(value)), self.field.validate(value))`; inserted `_SEEN: dict = {}` |
| `nullable.py:50` | basic is the wrapper around text | `return self.field.basic` -> `return self.field.basic if self.field.value_type is int else self` |
| `nullable.py:55` | null answered with what was last accepted | `return Accepted(None) if value is None else self.field.validate(value)` -> `if value is None: return Accepted(_SEEN.get(id(self))) answer = self.field.validate(value) _SEEN[id(self)] = getattr(answer, "value", None) return answer`; inserted `_SEEN: dict = {}` |

Outside the world: Other inner kinds than whole number and text.
