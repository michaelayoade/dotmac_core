# D-094 · `kinds` (K05.1c)

World and size: the paper of the row. Test: `tests/units/test_world_kinds.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 42
planted, 42 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 14 | 14 |
| Named by the review | 3 | 3 |
| New: remembered, handed to a constructor, two rules | 6 | 6 |

## Each planted fault

To repeat one: in `src/dotmac_core/kinds.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `kinds.py:285` | middle kind skipped | `for one in self.kinds: if one.code in seen:` -> `for one in self.kinds[:1] + self.kinds[2:]: if one.code in seen:` |
| `kinds.py:285` | last kind not judged | `for one in self.kinds: if one.code in seen:` -> `for one in self.kinds[:max(1, len(self.kinds) - 1)]: if one.code in seen:` |
| `kinds.py:181` | first setting not checked | `for one in schema_of(self.record).members:` -> `for one in schema_of(self.record).members[1:]:` |
| `kinds.py:181` | last setting not checked | `for one in schema_of(self.record).members:` -> `for one in schema_of(self.record).members[:-1]:` |
| `kinds.py:161` | only the first unknown setting told | `return Rejected(tuple(UnknownField(name) for name in given))` -> `return Rejected((UnknownField(next(iter(given))),))` |
| `kinds.py:197` | made field reused | `made = self.make(answer.value)` -> `made = _SEEN.setdefault((self.code, repr(dict(given))), self.make(answer.value))`; inserted `_SEEN: dict = {}` |
| `kinds.py:200` | null judged once | `_check_made(self.code, made) return _wrapped(made, null=null)` -> `if self.code not in _SEEN: _check_made(self.code, made) _SEEN[self.code] = 1 return _wrapped(made, null=null)`; inserted `_SEEN: dict = {}` |
| `kinds.py:310` | codes compared by their end | `if one.code == code:` -> `if one.code.split(".")[-1] == code.split(".")[-1]:` |
| `kinds.py:284` | seen codes shared between sets | `seen: set[str] = set()` -> `seen: set[str] = _SEEN.setdefault("seen", set())`; inserted `_SEEN: dict = {}` |
| `kinds.py:288` | a source-less code with the name of ours | `if "." not in one.code and not any(one is ours for ours in BUILT_IN):` -> `if "." not in one.code and not any(one.code == ours.code for ours in BUILT_IN):` |
| `kinds.py:71` | only the last part of a code checked | `for part in parts: check_name(part)` -> `for part in parts[-1:]: check_name(part)` |
| `kinds.py:71` | only the first part of a code checked | `for part in parts: check_name(part)` -> `for part in parts[:1]: check_name(part)` |
| `kinds.py:102` | names that are no text dropped | `return said if len(said) == len(settings) else None` -> `return said if said or not settings else None` |
| `kinds.py:300` | null taken for no | `if type(null) is not bool:` -> `if type(null) is not bool and null is not None:` |
| `kinds.py:199` | rule of a wrong setting erased | `return Rejected((WrongSetting(wrong.setting, wrong.rule),))` -> `return Rejected((WrongSetting(wrong.setting, ""),))` |
| `kinds.py:195` | nested errors doubled | `return Rejected(answer.errors)` -> `return Rejected(answer.errors + answer.errors)` |
| `kinds.py:296` | five codes cut to three | `return tuple(one.code for one in self.kinds)` -> `return tuple(one.code for one in self.kinds[:3])` |
| `kinds.py:162` | null handed on as no for a ready kind | `return _wrapped(self.ready, null=null)` -> `return _wrapped(self.ready, null=null and self.code != "alt.a")` |
| `kinds.py:199` | wrong setting hands the rule as the setting | `return Rejected((WrongSetting(wrong.setting, wrong.rule),))` -> `return Rejected((WrongSetting(wrong.setting, wrong.setting),))` |
| `kinds.py:312` | unknown code remembers the last one | `return Rejected((UnknownKind(code),))` -> `return Rejected((UnknownKind(_SEEN.setdefault("code", code)),))`; inserted `_SEEN: dict = {}` |
| `kinds.py:194` | extra setting and wrong one: only the wrong one | `if isinstance(answer, Rejected): return Rejected(answer.errors)` -> `if isinstance(answer, Rejected): return Rejected(answer.errors[:1])` |
| `kinds.py:193` | settings judged once per code | `answer = record_from(self.record, given)` -> `answer = _SEEN.setdefault((self.code, len(given)), record_from(self.record, given))`; inserted `_SEEN: dict = {}` |
| `kinds.py:200` | null and no settings: null dropped | `_check_made(self.code, made) return _wrapped(made, null=null)` -> `_check_made(self.code, made) return _wrapped(made, null=null and len(given) > 0)` |

Outside the world: The settings of each of our own kinds one at a time (`test_kinds.py`); sets larger than five.
