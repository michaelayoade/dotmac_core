# D-094 · `choice_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_choice_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 3 | 3 |

## Each planted fault

To repeat one: in `src/dotmac_core/choice_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `choice_field.py:60` | the last choice refused | `for choice in self._kept:` -> `for choice in self._kept[:-1]:` |
| `choice_field.py:45` | only the first choice checked | `if not all(map(holds_only_fixed, kept)):` -> `if not all(map(holds_only_fixed, kept[:1])):` |
| `choice_field.py:49` | choices of the first enumeration | `object.__setattr__(self, "_kept", kept)` -> `object.__setattr__(self, "_kept", _SEEN.setdefault("choices", kept))`; inserted `_SEEN: dict = {}` |

Outside the world: Flags, aliases, enumerations changed after the declaration (`test_choice_field.py`).
