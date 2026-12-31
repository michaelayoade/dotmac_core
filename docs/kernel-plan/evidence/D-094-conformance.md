# D-094 · `conformance` (K05.1c)

World and size: the paper of the row. Test: `tests/units/test_world_conformance.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 57
planted, 57 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 10 | 10 |
| Named by the review | 5 | 5 |
| New: remembered, handed to a constructor, two rules | 4 | 4 |
| Second review; one part different, the same call again, names alike | 1 | 1 |
| A line that compares or looks up a text, loosened | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/conformance.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `conformance.py:233` | rejected good example hidden | `found += [f"good value {number}: {said}" for said in said_of]` -> `found += [f"good value {number}: {said}" for said in said_of if number != 2]` |
| `conformance.py:235` | accepted bad example hidden | `said = _wrong_problem(kind, bad)` -> `said = _wrong_problem(kind, bad) if number != 2 else ""` |
| `conformance.py:233` | first good example hidden | `found += [f"good value {number}: {said}" for said in said_of]` -> `found += [f"good value {number}: {said}" for said in said_of if number != 1]` |
| `conformance.py:235` | last wrong example hidden | `said = _wrong_problem(kind, bad)` -> `said = _wrong_problem(kind, bad) if number < len(wrong) or number == 1 else ""` |
| `conformance.py:233` | only the first fault of a good value | `found += [f"good value {number}: {said}" for said in said_of]` -> `found += [f"good value {number}: {said}" for said in list(said_of)[:1]]` |
| `conformance.py:227` | one foreign value not tried | `for value in _FOREIGN` -> `for value in _FOREIGN[:-1]` |
| `conformance.py:222` | nothing given not asked | `for name, value, fault in _NOT_THERE` -> `for name, value, fault in _NOT_THERE[1:]` |
| `conformance.py:157` | answers kept between kinds | `answer = kind.validate(value) if isinstance(answer, Rejected): yield "refused"` -> `answer = _SEEN.setdefault(repr(value), kind.validate(value)) if isinstance(answer, Rejected): yield "refused"`; inserted `_SEEN: dict = {}` |
| `conformance.py:162` | cannot-change not told | `elif not cannot_change(answer.value):` -> `elif not cannot_change(answer.value) and False:` |
| `conformance.py:196` | a fault that can change not told | `return "" if cannot_change(answer.errors) else "a fault that can change"` -> `return ""` |
| `conformance.py:238` | a line stands twice | `return tuple(one for at, one in enumerate(found) if one not in found[:at])` -> `return tuple(found)` |
| `conformance.py:235` | a repeated wrong value told once | `said = _wrong_problem(kind, bad)` -> `said = _wrong_problem(kind, bad) if bad not in wrong[: number - 1] else ""` |
| `conformance.py:235` | a reversed pair judged by the first | `said = _wrong_problem(kind, bad)` -> `said = _wrong_problem(kind, sorted(wrong, key=repr)[number - 1])` |
| `conformance.py:74` | middle part of a tuple not tried | `found = enumerate((*value, None)) return [(part, partial(_in_tuple, value, at)) for at, part in found]` -> `found = enumerate((*value, None)) return [(part, partial(_in_tuple, value, at)) for at, part in found if at != 1]` |
| `conformance.py:83` | middle part of a data class not tried | `for one in parts ] return []` -> `for one in parts[:1] + parts[2:] ] return []` |
| `conformance.py:171` | refused and lenient: only refused | `yield "accepted with something else inside"` -> `if not isinstance(kind.validate(value), Rejected): yield "accepted with something else inside" elif False: pass` |
| `conformance.py:220` | nothing shown and a wrong foreign: only the first | `found += [ f"{name}: {type(fault).__name__} is expected"` -> `found = found or [ f"{name}: {type(fault).__name__} is expected"` |
| `conformance.py:67` | places of the first value of a class kept | `def _places(value: object) -> list[_Place]: """Give every place in a value, and how to make it with something else there. Where something is added there is no part yet; ``None`` is given for it, and putting that back adds ``None``. """` -> `def _places(value: object) -> list[_Place]: """Give every place in a value, and how to make it with something else there. Where something is added there is no part yet; ``None`` is given for it, and putting that back adds ``None``. """ if is_data(value) and type(value) in _SEEN: return _SEEN[type(value)] if is_data(value): _SEEN[type(value)] = [(part_of(value, one.name), partial(_in_data, value, one.name)) for one in fields(value)]`; inserted `_SEEN: dict = {}` |
| `conformance.py:234` | wrong values numbered after the good ones | `for number, bad in enumerate(wrong, 1):` -> `for number, bad in enumerate(wrong, max(1, len(good))):` |
| `conformance.py:231` | examples not judged after a broken rule | `for number, one in enumerate(good, 1):` -> `if found: return tuple(found) for number, one in enumerate(good, 1):` |
| `conformance.py:238` | lines with the same head told once | `return tuple(one for at, one in enumerate(found) if one not in found[:at])` -> `heads = [one.split(":")[0] for one in found] return tuple(one for at, one in enumerate(found) if heads[at] not in heads[:at])` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `conformance.py:238` | lines with the same head told once | `test_every_three_good_values` (and 1 more) |

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A class or an object compared by its name | 2 | 2 |
| An equality or a lookup of values that ignores case | 3 | 0 |
| `==` where values must be the same | 1 | 1 |
| An exact class asked with `isinstance`, so a subclass counts | 1 | 1 |
| Only the first of a sequence looked at | 17 | 17 |

Not noticed:

| Line | Kind | Code | Why |
|---|---|---|---|
| `conformance.py:223` | An equality or a lookup of values that ignores case | `kind.validate(value) != Rejected((fault,))` | Both sides are a `Rejected` of fault objects that hold no text. |
| `conformance.py:229` | An equality or a lookup of values that ignores case | `kind.validate(value) != Rejected((WrongType(),))` | Both sides are a `Rejected` of `WrongType`, which holds no text. |
| `conformance.py:238` | An equality or a lookup of values that ignores case | `one not in found[:at]` | Each line is made here; no two of them differ in case alone. |

Outside the world: Values nested deeper than one part; sets as value types (`test_conformance.py`).

## Against the shared list (DEC-026)

| Operation or rule | Lists and counts | Test, or why it cannot occur |
|---|---|---|
| a good value is accepted unchanged, an unknown object inside refused | every value but null | `test_every_value_as_a_good_one` |
| null as a good value | null | cannot occur: a kind that takes null breaks the rule for null |
| every wrong value refused | every value, every kind of the list | `test_every_value_as_a_wrong_one` |
| a good value that holds itself | one and two steps, tuple, two parts | `test_a_good_value_that_holds_itself_is_answered` |
| a part at two places | shared and equal parts | `test_a_part_that_stands_at_two_places_is_broken_at_each` |
| exactly one fault for nothing, null and other classes | two faults in both orders | `test_exactly_that_one_fault` |
| honest kinds give nothing | every group of choices, every ID, the kinds | `test_every_group_of_choices_is_honest`, `test_every_id_is_a_good_one` |
| how many examples | none, one, two, three good and wrong | `test_world_conformance.py`, every small set |
| DocTypes, actors, contexts, tenants | - | cannot occur: no value of a kind is one of them (K05.1a) |

## A further fault that no test notices (D-099)

`openfaults`: 19 of 20 noticed. Survives, for somebody else to judge:

| At | Change | Why it is taken to be equivalent |
|---|---|---|
| `conformance.py:169` | `for one in others if not isinstance(one, _Untried)` -> `for one in others` | the markers then reach `validate` as broken values. `_Untried` is a private class, so only a kind that accepts a value of another class than its own would accept one; a marker stands only beside the line that already says a place wasn't tried |

