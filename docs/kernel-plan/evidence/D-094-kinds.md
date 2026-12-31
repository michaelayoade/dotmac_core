# D-094 · `kinds` (K05.1c)

World and size: the paper of the row. Test: `tests/units/test_world_kinds.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 57
planted, 57 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 14 | 14 |
| Named by the review | 3 | 3 |
| New: remembered, handed to a constructor, two rules | 6 | 6 |
| Second review; one part different, the same call again, names alike | 8 | 8 |
| A line that compares or looks up a text, loosened | 3 | 3 |
| Closing check, as the review named it | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/kinds.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `kinds.py:318` | middle kind skipped | `for one in self.kinds: if one.code in seen:` -> `for one in self.kinds[:1] + self.kinds[2:]: if one.code in seen:` |
| `kinds.py:318` | last kind not judged | `for one in self.kinds: if one.code in seen:` -> `for one in self.kinds[:max(1, len(self.kinds) - 1)]: if one.code in seen:` |
| `kinds.py:210` | first setting not checked | `for one in schema_of(self.record).members:` -> `for one in schema_of(self.record).members[1:]:` |
| `kinds.py:210` | last setting not checked | `for one in schema_of(self.record).members:` -> `for one in schema_of(self.record).members[:-1]:` |
| `kinds.py:190` | only the first unknown setting told | `return Rejected(tuple(UnknownField(name) for name in said))` -> `return Rejected((UnknownField(next(iter(said))),))` |
| `kinds.py:229` | made field reused | `built = _made_by(self.make, answer.value)` -> `built = _SEEN.setdefault((self.code, repr(dict(said))), _made_by(self.make, answer.value))`; inserted `_SEEN: dict = {}` |
| `kinds.py:233` | null judged once | `_check_made(self.code, made) return _wrapped(made, null=takes_null)` -> `if self.code not in _SEEN: _check_made(self.code, made) _SEEN[self.code] = 1 return _wrapped(made, null=takes_null)`; inserted `_SEEN: dict = {}` |
| `kinds.py:340` | codes compared by their end | `if one.code == code:` -> `if one.code.split(".")[-1] == code.split(".")[-1]:` |
| `kinds.py:317` | seen codes shared between sets | `seen: set[str] = set()` -> `seen: set[str] = _SEEN.setdefault("seen", set())`; inserted `_SEEN: dict = {}` |
| `kinds.py:321` | a source-less code with the name of ours | `if "." not in one.code and not any(one is ours for ours in BUILT_IN):` -> `if "." not in one.code and not any(one.code == ours.code for ours in BUILT_IN):` |
| `kinds.py:73` | only the last part of a code checked | `for part in parts: check_name(part)` -> `for part in parts[-1:]: check_name(part)` |
| `kinds.py:73` | only the first part of a code checked | `for part in parts: check_name(part)` -> `for part in parts[:1]: check_name(part)` |
| `kinds.py:104` | names that are no text dropped | `return said if len(said) == len(settings) else None` -> `return said if said or not settings else None` |
| `kinds.py:109` | null taken for no | `if type(null) is not bool:` -> `if type(null) is not bool and null is not None:` |
| `kinds.py:125` | rule of a wrong setting erased | `return Rejected((WrongSetting(wrong.setting, wrong.rule),))` -> `return Rejected((WrongSetting(wrong.setting, ""),))` |
| `kinds.py:228` | nested errors doubled | `return Rejected(answer.errors)` -> `return Rejected(answer.errors + answer.errors)` |
| `kinds.py:329` | five codes cut to three | `return tuple(one.code for one in self.kinds)` -> `return tuple(one.code for one in self.kinds[:3])` |
| `kinds.py:191` | null handed on as no for a ready kind | `return _wrapped(self.ready, null=takes_null)` -> `return _wrapped(self.ready, null=takes_null and self.code != "alt.a")` |
| `kinds.py:125` | wrong setting hands the rule as the setting | `return Rejected((WrongSetting(wrong.setting, wrong.rule),))` -> `return Rejected((WrongSetting(wrong.setting, wrong.setting),))` |
| `kinds.py:342` | unknown code remembers the last one | `return Rejected((UnknownKind(code),))` -> `return Rejected((UnknownKind(_SEEN.setdefault("code", code)),))`; inserted `_SEEN: dict = {}` |
| `kinds.py:227` | extra setting and wrong one: only the wrong one | `if isinstance(answer, Rejected): return Rejected(answer.errors)` -> `if isinstance(answer, Rejected): return Rejected(answer.errors[:1])` |
| `kinds.py:226` | settings judged once per code | `answer = record_from(self.record, said)` -> `answer = _SEEN.setdefault((self.code, len(said)), record_from(self.record, said))`; inserted `_SEEN: dict = {}` |
| `kinds.py:233` | null and no settings: null dropped | `_check_made(self.code, made) return _wrapped(made, null=takes_null)` -> `_check_made(self.code, made) return _wrapped(made, null=takes_null and len(said) > 0)` |
| `kinds.py:233` | a made field judged only without settings | `_check_made(self.code, made) return _wrapped` -> `if not given: _check_made(self.code, made) return _wrapped` |
| `kinds.py:170` | a ready field not compared | `code: str ready: FieldType[T, F]` -> `code: str ready: FieldType[T, F] = dc_field(compare=False)`; inserted `from dataclasses import field as dc_field` |
| `kinds.py:58` | the rule of a wrong setting not compared | `setting: str rule: str` -> `setting: str rule: str = dc_field(compare=False)`; inserted `from dataclasses import field as dc_field` |
| `kinds.py:201` | a maker not compared | `make: Callable[[R], FieldType[T, F]]` -> `make: Callable[[R], FieldType[T, F]] = dc_field(compare=False)`; inserted `from dataclasses import field as dc_field` |
| `kinds.py:320` | a code twice refused only once | `raise DefinitionError(one.code, "must be there once")` -> `if (one.code) not in _SEEN: _SEEN.add(one.code) raise DefinitionError(one.code, "must be there once")`; inserted `_SEEN: set = set()` |
| `kinds.py:213` | a setting of another kind refused only once | `raise DefinitionError(one.name, rule)` -> `if ((one.name, self.code)) not in _SEEN: _SEEN.add((one.name, self.code)) raise DefinitionError(one.name, rule)`; inserted `_SEEN: set = set()` |
| `kinds.py:340` | a code is found by its beginning | `if one.code == code:` -> `if one.code.startswith(code):` |
| `kinds.py:319` | codes are twice if one begins the other | `if one.code in seen:` -> `if any(one.code.startswith(other) for other in seen):` |
| `kinds.py:340` | a code is found if the asked one begins with it | `if one.code == code:` -> `if code.startswith(one.code):` |
| `kinds.py:319` | codes twice if one begins an earlier one | `if one.code in seen:` -> `if any(other.startswith(one.code) for other in seen):` |
| `kinds.py:321` | a code that starts like ours needs no source | `and not any(one is ours for ours in BUILT_IN):` -> `and not any(one.code.startswith(ours.code) for ours in BUILT_IN):` |
| `kinds.py:272` | a zero that is said counts as not said | `return IntegerField(minimum=said.minimum, maximum=said.maximum)` -> `return IntegerField(minimum=said.minimum or LOWEST, maximum=said.maximum)` |
| `kinds.py:208` | a maker that can't be called refused only once | `if not callable(self.make):` -> `if not callable(self.make) and self.make not in _SEEN: _SEEN.add(self.make)`; inserted `_SEEN: set = set()` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `kinds.py:340` | a code is found by its beginning | `test_codes_that_begin_alike_and_refusals_made_again` |
| `kinds.py:319` | codes are twice if one begins the other | `test_a_set_of_five_has_all_five_codes` (and 2 more) |
| `kinds.py:340` | a code is found if the asked one begins with it | `test_codes_that_begin_alike_and_refusals_made_again` |
| `kinds.py:319` | codes twice if one begins an earlier one | `test_codes_that_begin_alike_and_refusals_made_again` |
| `kinds.py:321` | a code that starts like ours needs no source | `test_a_code_without_a_source_from_outside_in_every_place` (and 3 more) |

A code is split at its points before each part is judged; that compares no two texts.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 15 | 15 |
| Not said asked by truth, so zero or empty counts as not said | 1 | 1 |
| A class or an object compared by its name | 9 | 9 |
| An equality or a lookup of values that ignores case | 4 | 2 |
| An exact class asked with `isinstance`, so a subclass counts | 7 | 6 |
| Only the first of a sequence looked at | 10 | 9 |

Not noticed:

| Line | Kind | Code | Why |
|---|---|---|---|
| `kinds.py:104` | An equality or a lookup of values that ignores case | `len(said) == len(settings)` | Both sides are lengths of dictionaries. |
| `kinds.py:321` | An equality or a lookup of values that ignores case | `"." not in one.code` | Folding neither adds nor removes the ASCII point of a code. |
| `kinds.py:109` | An exact class asked with `isinstance`, so a subclass counts | `type(null) is not bool` | Python refuses a subclass of `bool`. |
| `kinds.py:136` | Only the first of a sequence looked at | `_OURS` | The module fails while it is read, so no test is reached to fail by an assertion. |

Outside the world: The settings of each of our own kinds one at a time (`test_kinds.py`); sets larger than five.

## Against the shared list (DEC-026)

| Operation or rule | Lists and counts | Test, or why it cannot occur |
|---|---|---|
| `ReadyKind(code, ready)` and `build` | kinds, states, field names | `test_every_kind_ready_for_use`, `test_a_choice_is_offered_ready` |
| `KindWithSettings`, settings judged by its schema | every value | `test_every_value_wherever_data_says_something` |
| a setting of one of our own kinds only | kinds from outside: plain, default, null, built on another | `test_a_setting_of_a_kind_from_outside` |
| unknown code; no code that is a name | every value, keys alike | `test_every_value_wherever_data_says_something`, `test_no_value_of_these_is_a_code` |
| settings no plain dictionary; null not yes or no | every value | `test_every_value_wherever_data_says_something` |
| a code twice | keys, keys alike; first, apart, last | `test_a_code_twice_wherever_it_stands` |
| only our own codes without a source | field names, both ways to allow | `test_a_code_without_a_source_is_our_own` |
| a set of kinds | none, one, two, three; our own beside others | `test_none_one_two_and_three_kinds`, `test_our_own_beside_every_code_from_outside` |
| what is no kind | gone reference, another class of the name | `test_what_is_no_kind_in_a_set` |
| DocTypes, actors, contexts, tenants | - | cannot occur: `kinds` takes none of them |

## The shared check of calls (D-094)

The row's test files are in `test_calls_inside.py`; its tables of public calls are
`row_k05_kinds.py` and `row_k05_conformance.py`. Three faults, each noticed by an
assertion in every failing test: `Kinds.codes` raising (10 tests), an `__eq__` of
`UnknownKind` raising (9), `TypeError` instead of the refusal of settings that are no
record (6).

