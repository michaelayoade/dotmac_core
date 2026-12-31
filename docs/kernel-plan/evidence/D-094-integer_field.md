# D-094 · `integer_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_integer_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 2 | 2 |
| Second review; one part different, the same call again, names alike | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/integer_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `integer_field.py:56` | zero minimum ignored | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, self.minimum or LOWEST, self.maximum)` |
| `integer_field.py:56` | limits of the first field kept | `errors = outside(value, self.minimum, self.maximum)` -> `errors = outside(value, *_SEEN.setdefault("limits", (self.minimum, self.maximum)))`; inserted `_SEEN: dict = {}` |
| `integer_field.py:42` | minimum handed over is the maximum at zero | `check_order(self.minimum, self.maximum)` -> `check_order(self.minimum, self.maximum) if self.minimum == 0: object.__setattr__(self, "maximum", max(self.maximum, HIGHEST))` |
| `integer_field.py:44` | the maximum of a field not compared | `@property @override def value_type(self) -> type[int]:` -> `def __eq__(self, other: object) -> bool: return type(other) is IntegerField and other.minimum == self.minimum def __hash__(self) -> int: return hash(self.minimum) @property @override def value_type(self) -> type[int]:` |
| `integer_field.py:42` | an order of limits refused only once | `check_order(self.minimum, self.maximum)` -> `if ((self.minimum, self.maximum)) not in _SEEN: _SEEN.add((self.minimum, self.maximum)) check_order(self.minimum, self.maximum)`; inserted `_SEEN: set = set()` |

## Lines that compare or look up a text

None in this module compares or looks up a text.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 2 | 2 |
| A class or an object compared by its name | 1 | 1 |
| An exact class asked with `isinstance`, so a subclass counts | 1 | 1 |
| Only the first of a sequence looked at | 1 | 1 |

Outside the world: Other limits than the six.
