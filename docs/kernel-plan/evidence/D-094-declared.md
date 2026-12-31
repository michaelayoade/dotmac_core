# D-094 · `declared` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_declared.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 3 | 3 |
| Second review; one part different, the same call again, names alike | 2 | 2 |
| A line that compares or looks up a text, loosened | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/declared.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `declared.py:103` | refused only for a declared first | `if name in self and (is_declared(value) or is_declared(self[name])):` -> `if name in self and is_declared(self[name]):` |
| `declared.py:84` | non-ASCII taken | `or not name.isascii()` -> (removed) |
| `declared.py:39` | name learned anew | `if not self.name:` -> `if True:` |
| `declared.py:31` | the default of a declaration not compared | `default: object #: The one run` -> `default: object = dc_field(compare=False) #: The one run`; inserted `from dataclasses import field as dc_field` |
| `declared.py:89` | a name refused only once | `raise DefinitionError(shown(name), rule)` -> `if (shown(name)) not in _SEEN: _SEEN.add(shown(name)) raise DefinitionError(shown(name), rule)`; inserted `_SEEN: set = set()` |
| `declared.py:86` | a name with a point to spare begins with _ | `or name.startswith("_")` -> `or name.startswith("__")` |
| `declared.py:103` | declared twice if a name begins with it | `if name in self and (is_declared(value) or is_declared(self[name])):` -> `if any(k.startswith(name) and (is_declared(value) or is_declared(self[k])) for k in self):` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `declared.py:86` | a name with a point to spare begins with _ | `test_a_refused_name_stays_refused` (and 2 more) |
| `declared.py:103` | declared twice if a name begins with it | `test_names_of_a_class_body_that_begin_alike` |

The value on a record is looked up through `values.py`, and is listed there.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 4 | 4 |
| Not said asked by truth, so zero or empty counts as not said | 2 | 0 |
| A class or an object compared by its name | 3 | 2 |
| An equality or a lookup of values that ignores case | 1 | 1 |

Not noticed:

| Line | Kind | Code | Why |
|---|---|---|---|
| `declared.py:52` | Not said asked by truth, so zero or empty counts as not said | `record is None` | A value on a record was accepted before; no record holds another. |
| `declared.py:63` | Not said asked by truth, so zero or empty counts as not said | `value is None` | A value on a record was accepted before; no record holds another. |
| `declared.py:63` | A class or an object compared by its name | `type(value) is self.field.value_type` | A value on a record was accepted before; no record holds another. |

Outside the world: Frames of other Python implementations; a class statement run again (`test_first_use.py`).
