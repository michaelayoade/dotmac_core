# D-094 · `unchangeable` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_unchangeable.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 4 | 4 |

## Each planted fault

To repeat one: in `src/dotmac_core/unchangeable.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `unchangeable.py:203` | middle part not looked at | `waiting += inside return True def makes` -> `waiting += inside[:1] + inside[2:] return True def makes` |
| `unchangeable.py:203` | last part not looked at | `waiting += inside return True def makes` -> `waiting += inside[:max(1, len(inside) - 1)] return True def makes` |
| `unchangeable.py:194` | answer remembered by the value | `waiting = [value] # Kept with` -> `if id(value) in _SEEN: return _SEEN[id(value)] _SEEN[id(value)] = True waiting = [value] # Kept with`; inserted `_SEEN: dict = {}` |
| `unchangeable.py:212` | only the first choice of a type | `return all(map(cannot_change, kind.__members__.values()))` -> `return all(map(cannot_change, list(kind.__members__.values())[:1]))` |

Outside the world: Slots, `__post_init__` extras, deeper nests, `Spelling`.
