# D-094 · `record` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_record.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 4 | 4 |
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/record.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `record.py:50` | a part keeps two values | `if one.name.startswith(before) )` -> `if one.name.startswith(before) )[:2]` |
| `record.py:46` | a part takes a source that starts alike | `before = f"{source}."` -> `before = source` |
| `record.py:16` | first record of a schema kept | `one.__values__ = values return one` -> `one.__values__ = _SEEN.setdefault((id(record), id(schema)), values) return one`; inserted `_SEEN: dict = {}` |
| `record.py:26` | a schema of another name accepted | `if not extends(judge, own):` -> `if not extends(judge, own) and judge.name == own.name:` |
| `record.py:37` | a value stands twice | `return record.__values__` -> `held = record.__values__ return Values(held.items + held.items[:1])` |
| `record.py:48` | part keeps given only if first | `replace(one, name=one.name.removeprefix(before))` -> `replace(one, name=one.name.removeprefix(before), given=one.given or one.name.endswith(".one"))` |

Outside the world: More than three sources; records made by code, which is `schema`.
