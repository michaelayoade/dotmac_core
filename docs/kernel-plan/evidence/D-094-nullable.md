# D-094 · `nullable` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_nullable.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 2 | 2 |
| Second review; one part different, the same call again, names alike | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/nullable.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `nullable.py:55` | the answer of the wrapped field remembered | `return Accepted(None) if value is None else self.field.validate(value)` -> `return Accepted(None) if value is None else _SEEN.setdefault((id(self), repr(value)), self.field.validate(value))`; inserted `_SEEN: dict = {}` |
| `nullable.py:50` | basic is the wrapper around text | `return self.field.basic` -> `return self.field.basic if self.field.value_type is int else self` |
| `nullable.py:55` | null answered with what was last accepted | `return Accepted(None) if value is None else self.field.validate(value)` -> `if value is None: return Accepted(_SEEN.get(id(self))) answer = self.field.validate(value) _SEEN[id(self)] = getattr(answer, "value", None) return answer`; inserted `_SEEN: dict = {}` |
| `nullable.py:18` | a wrapped field refused only once | `raise DefinitionError(setting="field", rule="already accepts null")` -> `if (1) not in _SEEN: _SEEN.add(1) raise DefinitionError(setting="field", rule="already accepts null")`; inserted `_SEEN: set = set()` |

## Lines that compare or look up a text

None in this module compares or looks up a text.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 2 | 2 |
| Not said asked by truth, so zero or empty counts as not said | 1 | 1 |

Outside the world: Other inner kinds than whole number and text.
