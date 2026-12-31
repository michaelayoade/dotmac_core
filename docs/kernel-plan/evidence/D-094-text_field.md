# D-094 · `text_field` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_text_field.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Named by the review | 1 | 1 |
| New: remembered, handed to a constructor, two rules | 2 | 2 |
| Second review; one part different, the same call again, names alike | 1 | 1 |
| A line that compares or looks up a text, loosened | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/text_field.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `text_field.py:95` | characters scanned only to the longest length | `for position, character in enumerate(text):` -> `for position, character in enumerate(text[: self.max_length]):` |
| `text_field.py:99` | too short and forbidden: only forbidden | `if len(text) < self.min_length:` -> `if not errors and len(text) < self.min_length:` |
| `text_field.py:102` | too long hands on the other limit | `errors.append(TooLong(maximum=self.max_length, actual=len(text)))` -> `errors.append(TooLong(maximum=self.max_length, actual=self.min_length if errors else len(text)))` |
| `text_field.py:46` | the actual length not compared | `class TooLong: """The text has more characters than allowed.""" maximum: int actual: int` -> `class TooLong: """The text has more characters than allowed.""" maximum: int actual: int = dc_field(compare=False)`; inserted `from dataclasses import field as dc_field` |
| `text_field.py:96` | every separator and other character is forbidden | `if category(character) in _FORBIDDEN:` -> `if category(character)[0] in {"C", "Z"}:` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `text_field.py:96` | every separator and other character is forbidden | `test_every_pair_of_limits_and_every_text` |

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 4 | 4 |
| A class or an object compared by its name | 1 | 1 |
| An equality or a lookup of values that ignores case | 1 | 0 |
| An exact class asked with `isinstance`, so a subclass counts | 1 | 1 |
| Only the first of a sequence looked at | 2 | 2 |

Not noticed:

| Line | Kind | Code | Why |
|---|---|---|---|
| `text_field.py:96` | An equality or a lookup of values that ignores case | `category(character) in _FORBIDDEN` | Folded, the categories of Unicode stay as distinct as before. |

Outside the world: Other characters than those listed; very long text.
