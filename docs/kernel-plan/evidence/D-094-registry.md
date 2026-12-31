# D-094, `registry.py` (K08a): the small world against planted faults

The world is in the paper of K08a; the test is `tests/units/test_world_registry.py`. It runs
in under 0.05 seconds. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

The expected answer is never made with a class or function of the program: an answer is
taken apart into its class, each value with its type, and objects by `is`.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review of `193c1cf` | 2 | 2 |
| Named in the first review | 2 | 2 |
| Named in the review of `0c62230` | 3 | 3 |
| One item of several | 7 | 7 |
| Kept from a call before | 4 | 4 |
| Remembered (second round) | 3 | 3 |
| Handed to a constructor | 7 | 7 |
| Combined kinds | 6 | 6 |
| A single rule | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/registry.py` as it stands, replace the first text by the
second at the line given (further changes of the same fault follow after `;`, and
"appended" goes to the end of the file). Line breaks are written as spaces; keep the
indentation of the file. All 36 were noticed. Those of the review of
`193c1cf` were planted on the world as it is now; the others before the assertions that
review asked for were added, none of which takes one away.

| At | Fault | Change |
|---|---|---|
| `registry.py:73` | doubled keys counted by revision | `keys.count(one.key) > 1` -> count of `(one.key, one.revision)` among the DocTypes > 1 |
| `registry.py:73` | doubled keys counted by object | `keys.count(one.key) > 1` -> `sum(d is one for d in owner.doctypes) > 1` |
| `registry.py:71` | the middle owner's keys are not checked | `if not one.key.startswith(f"{owner.name}."):` -> `if not one.key.startswith(f"{owner.name}.") and owner is not owners[len(owners) // 2]:` |
| `registry.py:70` | an empty owner forgets the classes | inserted `if not owner.doctypes: keyed.clear()` |
| `registry.py:70` | only the first DocType of an owner is judged | `for one in owner.doctypes:` -> `for one in owner.doctypes[:1]:` |
| `registry.py:70` | the middle DocType is skipped | `for one in owner.doctypes:` -> `for one in owner.doctypes[::2]:` |
| `registry.py:70` | the last DocType is skipped | `for one in owner.doctypes:` -> `for one in owner.doctypes[:2]:` |
| `registry.py:66` | the last owner is not judged | `for owner in owners:` -> `for owner in owners[:-1]:` |
| `registry.py:73` | a doubled key only next to each other | `if keys.count(one.key) > 1:` -> `if one.key in keys[1:2] and keys.count(one.key) > 1:` |
| `registry.py:45` | only the first bad item of an owner | `for one in self.doctypes:` -> `for one in self.doctypes[:1]:` |
| `registry.py:98` | owners judged by the ends only | `type(owner) is Owner for owner in self.owners` -> `type(owner) is Owner for owner in self.owners[::max(1, len(self.owners) - 1)]` |
| `registry.py:70` | classes forgotten at each owner | inserted `keyed.clear()` |
| `registry.py:65` | classes remembered between registries | `keyed: dict[int, str] = {}` -> `keyed = _ALL`; inserted `_ALL: dict = {}` |
| `registry.py:110` | the class looked up first is kept | `for one in self.doctypes: if _is_of(one, record):` -> `if record in _HELD: return Defined(_HELD[record]) for one in self.doctypes: if _is_of(one, record): _HELD[record] = one`; inserted `_HELD: dict = {}` |
| `registry.py:119` | a key found is kept | `for one in self.doctypes: if one.key == text:` -> `if text in _FOUND: return Accepted(_FOUND[text]) for one in self.doctypes: if one.key == text: _FOUND[text] = one`; inserted `_FOUND: dict = {}` |
| `registry.py:73` | a doubled key is fine if it is the same DocType | `if keys.count(one.key) > 1:` -> `if keys.count(one.key) > len([two for two in owner.doctypes if two is one]):` |
| `registry.py:73` | a doubled key is fine for one record | `if keys.count(one.key) > 1:` -> `if len({id(two.record) for two in owner.doctypes if two.key == one.key}) > 1:` |
| `registry.py:76` | a doubled class within one owner passes | `if id(one.record) in keyed:` -> `if id(one.record) in keyed and not keyed[id(one.record)].startswith(f'{owner.name}.'):` |
| `registry.py:76` | a doubled class across owners passes | `if id(one.record) in keyed:` -> `if id(one.record) in keyed and keyed[id(one.record)].startswith(f'{owner.name}.'):` |
| `registry.py:67` | owner twice allowed if one is empty | `if names.count(owner.name) > 1:` -> `if len([two for two in owners if two.name == owner.name and two.doctypes]) > 1:` |
| `registry.py:71` | a prefix of the key is the owner | `if not one.key.startswith(f"{owner.name}."):` -> `if not one.key.startswith(owner.name):` |
| `registry.py:102` | the owners keep the order given | `owners = tuple(sorted(self.owners, key=_name_of))` -> `owners = self.owners` |
| `registry.py:49` | DocTypes keep the order given | `ordered = tuple(sorted(self.doctypes, key=_key_of))` -> `ordered = self.doctypes` |
| `registry.py:25` | UnknownDocType lowercases the key | inserted `def __post_init__(self): object.__setattr__(self, "key", self.key.lower())` |
| `registry.py:122` | failed look-ups are kept for every registry | inserted `_X.add(text)`; inserted `if text in _X: return Rejected((UnknownDocType(text),))`; appended: _X = set() |
| `registry.py:70` | a doubled key is found before an earlier class clash | inserted `for key in keys: if keys.count(key) > 1 and key.startswith(owner.name + '.'): raise DefinitionError(key, 'must be there once')` |
| `registry.py:122` | UnknownDocType strips the key | `return Rejected((UnknownDocType(text),))` -> `return Rejected((UnknownDocType(text.strip()),))` |
| `registry.py:118` | UnknownDocType gets None for no text | `text = key if type(key) is str else ""` -> `text = key if type(key) is str else None` |
| `registry.py:122` | Rejected gets the fault twice | `return Rejected((UnknownDocType(text),))` -> `return Rejected((UnknownDocType(text),) * 2)` |
| `registry.py:121` | Accepted gets the key's text | `return Accepted(one)` -> `return Accepted(one if one.key != 'mm.b' else one.key)` |
| `registry.py:112` | Defined gets the first DocType of that owner | `return Defined(one)` -> `return Defined([d for d in self.doctypes if d.key.split('.')[0] == one.key.split('.')[0]][0])` |
| `registry.py:50` | the owner keeps a list of kinds | `object.__setattr__(self, "doctypes", ordered)` -> `object.__setattr__(self, "doctypes", list(ordered))` |
| `registry.py:105` | the registry keeps equal owners anew | `object.__setattr__(self, "owners", owners)` -> `object.__setattr__(self, "owners", tuple(Owner(o.name, o.doctypes) for o in owners))` |
| `registry.py:121` | an equal DocType of an earlier registry is found | `return Accepted(one)` -> `return Accepted(_K.setdefault((one.key, one.revision, one.record), one))`; appended: _K = {} |
| `registry.py:112` | the answer for a class is kept across equal registries | `return Defined(one)` -> `return Defined(_A.setdefault((record, one.revision), one))`; appended: _A = {} |
| `registry.py:50` | an owner's DocTypes are kept by its name and keys | `object.__setattr__(self, "doctypes", ordered)` -> `object.__setattr__(self, "doctypes", _O.setdefault((self.name, tuple(one.key for one in ordered)), ordered))`; appended: _O = {} |

Outside the world: two faults of one owner at one key, whose order the paper doesn't name.
