# D-094 · `same` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_same.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 7 | 7 |
| A line that compares or looks up a text, loosened | 1 | 1 |
| Closing check, as the review named it | 2 | 2 |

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
| `same.py:50` | a part of a set is found by the longest name it begins | `inside = [(part, same.get(part, _NOTHING)) for part in one]` -> `inside = [(part, same.get(max((p for p in other if type(p) is str and p.startswith(part)), key=len, default=part) if type(part) is str else part, _NOTHING)) for part in one]` |
| `same.py:55` | a part of a data class is read under a longer name | `return [(part_of(one, name), part_of(other, name)) for name in names]` -> `return [(part_of(one, name), part_of(other, max((n for n in names if n.startswith(name)), key=len))) for name in names]` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `same.py:63` | a text is the same as one it begins | `test_a_part_with_a_name_that_begins_alike_is_refused` (and 1 more) |

Attribute names that are compared or looked up are Python's own.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| Not said asked by truth, so zero or empty counts as not said | 2 | 2 |
| A class or an object compared by its name | 12 | 12 |
| An equality or a lookup of values that ignores case | 6 | 2 |
| `==` where values must be the same | 2 | 2 |
| An exact class asked with `isinstance`, so a subclass counts | 7 | 7 |
| Only the first of a sequence looked at | 7 | 7 |

Not noticed:

| Line | Kind | Code | Why |
|---|---|---|---|
| `same.py:61` | An equality or a lookup of values that ignores case | `repr(one) != repr(other)` | A `Decimal` shows its exponent and special values in one case only. |
| `same.py:63` | An equality or a lookup of values that ignores case | `one != other` | For two texts that differ in case, what each shows is still compared, and differs. |
| `same.py:99` | An equality or a lookup of values that ignores case | `len(one) == len(other)` | Both counts are lengths of a tuple or a list. |
| `same.py:121` | An equality or a lookup of values that ignores case | `both in seen` | What was seen is a pair of `id` numbers. |

Outside the world: Cycles other than a data class holding itself; values deeper than three; other classes inside brackets; `Annotated`.

## Further faults that no test notices

Found by the renewed fault tool; to be judged by somebody else.

| Line | Fault | Why a user of public names can't see it |
|---|---|---|
| 46, 48, 98 | one of the two `is_tuple`, `is_set` or `_is_list` left out | `is_same` and `is_same_type` have already found both of one class, so the two questions always answer alike |
| 88 | one of the two `is_class` left out | a class and what is none never have one class, and no union or `Literal` is a class, so the next steps answer the same |
