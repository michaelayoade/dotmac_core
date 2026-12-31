# D-094 · `same` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_same.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 7 | 7 |

## Each planted fault

To repeat one: in `src/dotmac_core/same.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `same.py:99` | middle written part ignored | `return len(one) == len(other) and all(map(is_same_type, one, other))` -> `return len(one) == len(other) and all(map(is_same_type, one[::2], other[::2]))` |
| `same.py:47` | first tuple part not compared | `return list(zip_longest(one, other, fillvalue=_NOTHING))` -> `return list(zip_longest(one, other, fillvalue=_NOTHING))[1:]` |
| `same.py:47` | last tuple part not compared | `return list(zip_longest(one, other, fillvalue=_NOTHING))` -> `return list(zip_longest(one, other, fillvalue=_NOTHING))[:max(len(one), len(other)) - 1]` |
| `same.py:54` | middle data part not compared | `names = [part.name for part in parts if part.compare]` -> `names = [part.name for part in parts if part.compare] names = names[:1] + names[2:]` |
| `same.py:94` | union compared one way | `return _all_among(first, second) and _all_among(second, first)` -> `return _all_among(first, second)` |
| `same.py:125` | class compared by equality | `if type(first) is not type(second) or is_class(first):` -> `if type(first) is not type(second) or (is_class(first) and first != second):` |
| `same.py:119` | pairs remembered by first value | `both = id(first), id(second)` -> `both = id(first), 0` |

Outside the world: Cycles other than a data class holding itself; values deeper than three; other classes inside brackets; `Annotated`.
