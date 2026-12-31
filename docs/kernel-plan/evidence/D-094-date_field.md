# D-094 · `date_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_date_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/date_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `date_field.py:50` | minimum alone ignored | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, self.minimum if self.maximum else None, self.maximum)` |
| `date_field.py:50` | both limits: maximum only | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, None if self.maximum else self.minimum, self.maximum)` |

Outside the world: Other limits than three days.
