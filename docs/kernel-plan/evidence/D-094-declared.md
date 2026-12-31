# D-094 · `declared` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_declared.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 3 | 3 |

## Each planted fault

To repeat one: in `src/dotmac_core/declared.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `declared.py:103` | refused only for a declared first | `if name in self and (is_declared(value) or is_declared(self[name])):` -> `if name in self and is_declared(self[name]):` |
| `declared.py:84` | non-ASCII taken | `or not name.isascii()` -> (removed) |
| `declared.py:39` | name learned anew | `if not self.name:` -> `if True:` |

Outside the world: Frames of other Python implementations; a class statement run again (`test_first_use.py`).
