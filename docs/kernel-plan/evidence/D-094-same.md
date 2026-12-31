# D-094 · `same` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_same.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 116
planted, 116 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 7 | 7 |
| A line that compares or looks up a text, loosened | 1 | 1 |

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
| `same.py:63` | a text is the same as one it begins | `return one != other or (type(one) is not int and repr(one) != repr(other))` -> `if type(one) is str and type(other) is str: return not (one.startswith(other) or other.startswith(one)) return one != other or (type(one) is not int and repr(one) != repr(other))` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `same.py:63` | a text is the same as one it begins | `test_a_part_with_a_name_that_begins_alike_is_refused` (and 1 more) |

Not planted: the look up of a part of a set (`same.get`). What it finds is compared
afterwards, so a looser look up gives the same answer. Attribute names that are compared or
looked up are Python's own.

Outside the world: Cycles other than a data class holding itself; values deeper than three; other classes inside brackets; `Annotated`.
