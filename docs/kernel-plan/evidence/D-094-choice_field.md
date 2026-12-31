# D-094 · `choice_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_choice_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 3 | 3 |
| Second review; one part different, the same call again, names alike | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/choice_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `choice_field.py:60` | the last choice refused | `for choice in self._kept:` -> `for choice in self._kept[:-1]:` |
| `choice_field.py:45` | only the first choice checked | `if not all(map(holds_only_fixed, kept)):` -> `if not all(map(holds_only_fixed, kept[:1])):` |
| `choice_field.py:49` | choices of the first enumeration | `object.__setattr__(self, "_kept", kept)` -> `object.__setattr__(self, "_kept", _SEEN.setdefault("choices", kept))`; inserted `_SEEN: dict = {}` |
| `choice_field.py:33` | the list of a field not compared | `choices: type[E]` -> `choices: type[E] = dc_field(compare=False)`; inserted `from dataclasses import field as dc_field` |
| `choice_field.py:46` | a changeable choice refused only once | `raise DefinitionError( setting="choices", rule="must hold only what can't change" )` -> `if (1) not in _SEEN: _SEEN.add(1) raise DefinitionError( setting="choices", rule="must hold only what can't change" )`; inserted `_SEEN: set = set()` |

## Lines that compare or look up a text

None in this module compares or looks up a text.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 3 | 3 |
| A class or an object compared by its name | 2 | 2 |
| Only the first of a sequence looked at | 1 | 1 |

Outside the world: Flags, aliases, enumerations changed after the declaration (`test_choice_field.py`).
