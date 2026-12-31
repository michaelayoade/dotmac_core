# D-094 · `decimal_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_decimal_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 2 | 2 |
| Second review; one part different, the same call again, names alike | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/decimal_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `decimal_field.py:88` | range fault of a negative number dropped | `if value.is_finite():` -> `if value.is_finite() and not (errors and value < 0):` |
| `decimal_field.py:115` | whole and places: only whole | `if places > self.decimal_places:` -> `if places > self.decimal_places and not errors:` |
| `decimal_field.py:116` | places handed to the constructor as maximum | `errors.append(TooManyPlaces(maximum=self.decimal_places, actual=places))` -> `errors.append(TooManyPlaces(maximum=self.decimal_places, actual=self.decimal_places + 1))` |
| `decimal_field.py:58` | decimal places not compared | `decimal_places: int minimum` -> `decimal_places: int = dc_field(compare=False) minimum`; inserted `from dataclasses import field as dc_field` |

## Lines that compare or look up a text

None in this module compares or looks up a text.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 5 | 5 |
| Not said asked by truth, so zero or empty counts as not said | 1 | 1 |
| A class or an object compared by its name | 2 | 2 |
| An exact class asked with `isinstance`, so a subclass counts | 2 | 2 |
| Only the first of a sequence looked at | 1 | 1 |

Outside the world: Other digit settings than 4 and 2 (`test_decimal_field.py`).
