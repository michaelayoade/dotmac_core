# D-094 · `date_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_date_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 1 | 1 |
| Second review; one part different, the same call again, names alike | 1 | 1 |
| Closing check, as the review named it | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/date_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `date_field.py:50` | minimum alone ignored | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, self.minimum if self.maximum else None, self.maximum)` |
| `date_field.py:50` | both limits: maximum only | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, None if self.maximum else self.minimum, self.maximum)` |
| `date_field.py:28` | the minimum of a field not compared | `minimum: date \| None = None` -> `minimum: date \| None = dc_field(default=None, compare=False)`; inserted `from dataclasses import field as dc_field` |
| `date_field.py:35` | a limit that is no date refused only once | `raise DefinitionError(setting, "must be a date")` -> `if (setting, limit) not in _SEEN: _SEEN.add((setting, limit)) raise DefinitionError(setting, "must be a date")`; inserted `_SEEN: set = set()` |

## Lines that compare or look up a text

None in this module compares or looks up a text.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 2 | 2 |
| Not said asked by truth, so zero or empty counts as not said | 1 | 1 |
| A class or an object compared by its name | 2 | 2 |
| An exact class asked with `isinstance`, so a subclass counts | 2 | 2 |
| Only the first of a sequence looked at | 1 | 1 |

Outside the world: Other limits than three days.
