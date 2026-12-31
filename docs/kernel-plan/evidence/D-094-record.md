# D-094 · `record` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_record.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 116
planted, 116 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 4 | 4 |
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 1 | 1 |
| Second review; one part different, the same call again, names alike | 2 | 2 |
| A line that compares or looks up a text, loosened | 1 | 1 |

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
| `record.py:28` | a wrong schema refused only once | `raise DefinitionError(judge.name, rule)` -> `if (judge.name) not in _SEEN: _SEEN.add(judge.name) raise DefinitionError(judge.name, rule)`; inserted `_SEEN: set = set()` |
| `record.py:45` | a wrong part refused only once | `raise DefinitionError(source, f"is not a part declared by {part.__name__}")` -> `if (source) not in _SEEN: _SEEN.add(source) raise DefinitionError(source, f"is not a part declared by {part.__name__}")`; inserted `_SEEN: set = set()` |
| `record.py:44` | a part name that begins the other is the same | `if not is_same(record.__described__.part(source), own.members):` -> `if not all(any(a.key.startswith(b.key) or b.key.startswith(a.key) for b in own.members) for a in record.__described__.part(source)):` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `record.py:46` | a part takes a source that starts alike | `test_a_refusal_is_the_same_each_time` (and 3 more) |
| `record.py:44` | a part name that begins the other is the same | `test_a_part_with_a_name_that_begins_alike_is_refused` (and 3 more) |

The names of a part are compared through `same.py`.

Outside the world: More than three sources; records made by code, which is `schema`.
