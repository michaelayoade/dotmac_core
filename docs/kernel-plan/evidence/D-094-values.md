# D-094 · `values` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_values.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 5 | 5 |
| Named by the review | 1 | 1 |
| Second review; one part different, the same call again, names alike | 3 | 3 |
| A line that compares or looks up a text, loosened | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/values.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `values.py:94` | approval reused | `answer = kind.validate(value)` -> `answer = _SEEN.setdefault((id(kind), name, id(value)), kind.validate(value))`; inserted `_SEEN: dict = {}` |
| `values.py:84` | subclass read as its base | `if value is None or type(value) is kind:` -> `if value is None or isinstance(value, kind):` |
| `values.py:37` | only the first names found | `for item in self.items: if item.name == name:` -> `for item in self.items[:2]: if item.name == name:` |
| `values.py:80` | frozenset read as a class | `if needs_brackets(kind):` -> `if needs_brackets(kind) and kind is not frozenset:` |
| `values.py:95` | another class from a kind accepted | `if isinstance(answer, Accepted) and type(answer.value) is kind.value_type:` -> `if isinstance(answer, Accepted):` |
| `values.py:95` | an integer comes back as a float | `if isinstance(answer, Accepted) and type(answer.value) is kind.value_type: return answer.value` -> `if isinstance(answer, Accepted) and type(answer.value) is kind.value_type: return float(answer.value) if type(answer.value) is int else answer.value` |
| `values.py:24` | whether it was given not compared | `value: object given: bool` -> `value: object given: bool = dc_field(compare=False)`; inserted `from dataclasses import field as dc_field` |
| `values.py:86` | a wrong class refused only once | `msg = f"{name} is not of type {named(kind)}" raise TypeError(msg)` -> `if (name) not in _SEEN: _SEEN.add(name) msg = f"{name} is not of type {named(kind)}" raise TypeError(msg)`; inserted `_SEEN: set = set()` |
| `values.py:38` | a value is found by the beginning of its name | `if item.name == name:` -> `if item.name.startswith(name) and name:` |
| `values.py:38` | a value found by the start of the asked name | `if item.name == name:` -> `if name.startswith(item.name):` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `values.py:38` | a value is found by the beginning of its name | `test_names_that_begin_alike_and_refusals_made_again` |
| `values.py:38` | a value found by the start of the asked name | `test_names_that_begin_alike_and_refusals_made_again` |

`read` and `read_by` look a name up through `of`.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 4 | 4 |
| Not said asked by truth, so zero or empty counts as not said | 2 | 2 |
| A class or an object compared by its name | 2 | 2 |
| An equality or a lookup of values that ignores case | 1 | 1 |
| An exact class asked with `isinstance`, so a subclass counts | 2 | 2 |
| Only the first of a sequence looked at | 1 | 1 |

Outside the world: Classes outside the ten values; kinds that raise.
