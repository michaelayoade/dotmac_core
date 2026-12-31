# D-094 · `values` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_values.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 5 | 5 |
| Named by the review | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/values.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `values.py:94` | approval reused | `answer = kind.validate(value)` -> `answer = _SEEN.setdefault((id(kind), name, id(value)), kind.validate(value))`; inserted `_SEEN: dict = {}` |
| `values.py:84` | subclass read as its base | `if value is None or type(value) is kind:` -> `if value is None or isinstance(value, kind):` |
| `values.py:37` | only the first names found | `for item in self.items: if item.name == name:` -> `for item in self.items[:2]: if item.name == name:` |
| `values.py:80` | frozenset read as a class | `if needs_brackets(kind):` -> `if needs_brackets(kind) and kind is not frozenset:` |
| `values.py:95` | another class from a kind accepted | `if isinstance(answer, Accepted) and type(answer.value) is kind.value_type:` -> `if isinstance(answer, Accepted):` |
| `values.py:95` | an integer comes back as a float | `if isinstance(answer, Accepted) and type(answer.value) is kind.value_type: return answer.value` -> `if isinstance(answer, Accepted) and type(answer.value) is kind.value_type: return float(answer.value) if type(answer.value) is int else answer.value` |

Outside the world: Classes outside the ten values; kinds that raise.
