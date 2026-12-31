# D-094 · `fields` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_fields.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 3 | 3 |
| Named by the review | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/fields.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `fields.py:181` | middle part not read through | `waiting += _between(one, "__args__") or ()` -> `parts = _between(one, "__args__") or () waiting += parts[:1] + parts[2:]` |
| `fields.py:356` | maximum told only without minimum | `if maximum is not None and maximum < value:` -> `if minimum is None and maximum is not None and maximum < value:` |
| `fields.py:198` | bare frozenset says enough | `empty = bare is frozenset and not in_brackets(kind)` -> `empty = False` |
| `fields.py:357` | stored maximum one too high | `return (TooLarge(maximum),)` -> `return (TooLarge(maximum + 1),)` |
| `fields.py:355` | stored minimum one too low | `return (TooSmall(minimum),)` -> `return (TooSmall(minimum - 1),)` |

Outside the world: Types nested deeper than two.
