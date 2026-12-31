# D-094 · `integer_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_integer_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/integer_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `integer_field.py:56` | zero minimum ignored | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, self.minimum or LOWEST, self.maximum)` |
| `integer_field.py:56` | limits of the first field kept | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, *_SEEN.setdefault("limits", (self.minimum, self.maximum)))`; inserted `_SEEN: dict = {}` |
| `integer_field.py:42` | minimum handed over is the maximum at zero | `check_order(self.minimum, self.maximum)` -> `check_order(self.minimum, self.maximum) if self.minimum == 0: object.__setattr__(self, "maximum", max(self.maximum, HIGHEST))` |

Outside the world: Other limits than the six.
