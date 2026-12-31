# D-094, `registry.py` (K08a): the small world against planted faults

The world is in the paper of K08a; the test is `tests/units/test_world_registry.py`. It runs
in 0.1 to 0.6 seconds, by the load of the machine. Each fault was planted alone in a copy of `src/`, and only the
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

## Third round: repeated refusals, names alike, one part different

Planted against the tests as they are now, on Python 3.12.15 and 3.13.16, with the same
result. The tests named are those that failed by an assertion. All 22 were noticed.

| Question | Fault | At | Test that fails |
|---|---|---|---|
| The same refused call twice running, and after a good one | a composition is refused once | `registry.py:103` | `test_the_world_of_registries` |
| The same refused call twice running, and after a good one | a wrong tuple of owners is refused once | `registry.py:101` | `test_the_world_of_registries` |
| The same refused call twice running, and after a good one | a wrong item among DocTypes is refused once | `registry.py:48` | `test_the_world_of_registries` |
| The same refused call twice running, and after a good one | a class that isn't there is refused once | `registry.py:114` | `test_the_world_of_registries` |
| The same refused call twice running, and after a good one | an unknown key is taken the second time | `registry.py:122` | `test_the_world_of_registries` |
| Names that begin alike | find takes a key that begins like the one asked | `registry.py:120` | `test_the_world_of_registries` |
| Names that begin alike | find takes a key that the one asked begins with | `registry.py:120` | `test_the_world_of_registries` |
| Names that begin alike | an owner is there once by the beginning of its name | `registry.py:67` | `test_the_world_of_registries` |
| Names that begin alike | an owner is there once by a name it begins with | `registry.py:67` | `test_the_world_of_registries` |
| Names that begin alike | an owner takes keys that begin with its name | `registry.py:71` | `test_the_world_of_registries` |
| Names that begin alike | an owner takes keys whose owner its name begins with | `registry.py:71` | `test_the_world_of_registries` |
| Names that begin alike | a key is there once by its beginning | `registry.py:73` | `test_the_world_of_registries` |
| Names that begin alike | a key is there once by one it begins with | `registry.py:73` | `test_the_world_of_registries` |
| Names that begin alike | the owners in order by the first letters | `registry.py:102` | `test_the_world_of_registries` |
| Names that begin alike | the DocTypes in order by the first letters | `registry.py:49` | `test_the_world_of_registries` |
| One part different | UnknownDocType: key left out | `registry.py:23` | `test_the_world_of_registries` |
| One part different | Owner: name left out | `registry.py:35` | `test_the_world_of_registries` |
| One part different | Owner: DocTypes left out | `registry.py:36` | `test_the_world_of_registries` |
| One part different | Registry: owners left out | `registry.py:92` | `test_the_world_of_registries` |
| One part different | Registry: empty owners not compared | `registry.py:92` | `test_the_world_of_registries` |
| Names that begin alike | owners equal by the beginning of the name | `registry.py:37` | `test_the_world_of_registries` |
| Names that begin alike | unknown keys equal by the beginning | `registry.py:25` | `test_the_world_of_registries` |

### Every line that compares or looks up a text

| Line | What is compared | Loosened by | Test that fails |
|---|---|---|---|
| `registry.py:49` | the order of the DocTypes of an owner, by key | the DocTypes in order by the first letters | `test_the_world_of_registries` |
| `registry.py:67` | an owner is there once | an owner is there once by the beginning of its name; an owner is there once by a name it begins with | `test_the_world_of_registries` |
| `registry.py:71` | a key stands with its owner | an owner takes keys that begin with its name; an owner takes keys whose owner its name begins with | `test_the_world_of_registries` |
| `registry.py:73` | a key is there once | a key is there once by its beginning; a key is there once by one it begins with | `test_the_world_of_registries` |
| `registry.py:102` | the order of the owners, by name | the owners in order by the first letters | `test_the_world_of_registries` |
| `registry.py:120` | a key in `find`; also owners and unknown keys compared | find takes a key that begins like the one asked; find takes a key that the one asked begins with; owners equal by the beginning of the name; unknown keys equal by the beginning | `test_the_world_of_registries` |

## Closing check

Replayed after its cases were added, on both versions, each noticed by an assertion:
ownership, doubled keys, doubled owners and both orders without regard to case; owner
names compared by identity.

## Two parts wrong at once, and values that are only equal

Planted alone on both versions; each noticed by an assertion of the world.

| At | Fault |
|---|---|
| `registry.py:40` | the DocTypes read before the owner's name is judged |

## `doctypes` in the equality: left in, `src/` unchanged

- Observation: in the equality `doctypes` can't tell anything. It is made in
  `__post_init__` from `owners` alone, an owner's equality holds its DocTypes,
  and no public call can set it apart from them. The further fault "equality
  leaves out doctypes", written as `__eq__` and `__hash__`, is therefore without
  effect.
- `field(compare=False)` was tried and withdrawn. It isn't without effect:
  `cannot_change` then says `False` for every registry, because a public field
  that isn't compared makes a data class count as changeable. The world now
  requires `True`, and notices that change.

## `doctypes` is read from the owners, not stored

It replaces the choice above to leave a stored field in the equality: `doctypes`
is now a read-only property, and `owners` is the only part of a `Registry`.

- Test impact: `test_first_use.py` expected the hash to be that of owners and
  DocTypes; it now requires only that equal registries have equal hashes, since no
  value of a hash is promised. The world requires one field, the same DocTypes in
  every case, a registry that still counts as unchangeable and a `doctypes` that
  can't be set or deleted. `repr` of a registry no longer names `doctypes`; its
  owners still show theirs.
- No reader needs it stored: `__getitem__` and `find` read the property, and
  `description` doesn't read a registry. `graph.py` (K08b, on its own branch) only
  reads `registry.doctypes`.
- Python 3.12 refuses `registry.doctypes = ()` with a `TypeError`, not a
  `FrozenInstanceError` (a fault of Python with slots and frozen data classes).
- Classes that only share a name (`tuple`, `Owner`, `str`) are refused in the
  world, so no check can compare classes by name. The tool doesn't read
  `one.key == text` and says so; keys alike each way are in the world.
- `registry.py:122` `one.key == text` was changed by hand (`is`, either beginning,
  any case): noticed on both versions by the keys alike and made anew.

## Which class it is, not its hash

A record class without a hash, and two different classes that call themselves
equal and have one hash, stand in one registry (`by_which_class`). `id` taken as
`hash`, or `is` as `==`, is noticed by an assertion on both versions.

## Crossing with the shared list (DEC-026)

Down: each public operation and rule. Across: the lists of `tests/units/lets_in.py`.
A cell names a function of `test_world_registry.py`, or says after "no:" why that type
can't come there.

| Operation or rule | values | states | DocTypes | names, keys | kinds | IDs | none to three |
|---|---|---|---|---|---|---|---|
| `Owner(name, doctypes)` | `crossed_values` | `crossed_values` | `crossed_forms` | `names_and_counts` | no: takes no field kind | no: takes no ID | `crossed_counts` |
| `Registry(owners)` | `crossed_values` | `crossed_values` | `crossed_forms` | `crossed_keys` | no: takes no field kind | no: takes no ID | `crossed_counts`, `names_and_counts` |
| a key once, a class one key | no: takes no value | no: takes no state | `crossed_forms` (both sides) | `crossed_keys` | no: takes no field kind | no: takes no ID | `whatever_revision_or_extension` |
| a DocType stands with its owner | no: takes no value | no: takes no state | `crossed_forms` | `crossed_keys`, `names_and_counts` | no: takes no field kind | no: takes no ID | no: takes no count |
| `HERE[...]` | `crossed_values` | `crossed_values` | `crossed_forms` | `by_which_class` | no: takes no field kind | no: takes no ID | `crossed_counts` |
| `find` | `crossed_values` | `crossed_values` | `crossed_forms` | `crossed_keys` (both sides) | no: takes no field kind | no: takes no ID | `crossed_counts` |
| equality, hash, `doctypes` | no: takes no value | no: takes no state | `crossed_forms` | `parts` | no: takes no field kind | no: takes no ID | `crossed_counts` |

What `HERE[...]` calls something that is no class is now in the paper and asked
word for word (`named_in_the_message`). `doctypes` kept by `functools.cache` doesn't load on
Python 3.13, so there only the import test of `test_package.py` notices it.

Replayed on both versions: every entry of the review's `planted.json` for this row
and every blind miss so far. Noticed by an assertion, except the entries the review
marks as controls, which change nothing.

A class of the same name (`namesake` in `fixed.py`) stands at each place that asks
for the exact class (`other_classes`).

## What it must never do (DEC-034)

The table of the paper, line by line. One fault per line was planted in `registry.py`, in a
copy of the tree; all 21 were noticed by an assertion of the row's own tests on Python 3.12.15
and 3.13.16. "Before" says whether the same fault was already noticed by the tests as they
stood before this table: two weren't. The test named is one that holds the line.

On hash: K06a's paper says nothing. The code hashes a DocType by key, revision and the identity
of its class, so a registry has a hash also where a class or a setting in it has none; a test
holds that (`test_a_registry_has_a_hash_also_where_a_class_or_a_setting_has_none`).

| Line | Test in `test_registry.py` | Planted | Before |
|---:|---|---|---|
| 1 | `test_an_unknown_key_is_an_answer` | strips the text | yes |
| 2 | `test_find_asks_nothing_of_what_is_no_text` | takes the text of what was asked | yes |
| 3 | `test_every_order_gives_the_same_registry` | keeps the order given | yes |
| 4 | `test_no_kind_is_asked_anything` | judges every default again | yes |
| 5 | `test_a_registry_knows_only_what_it_was_given` | remembers every DocType an owner was given | yes |
| 6 | `test_an_empty_one_and_an_owner_without_doctypes` | drops empty owners | yes |
| 7 | `test_a_class_that_is_not_there` | also finds a class by its name | yes |
| 8 | `test_an_empty_one_and_an_owner_without_doctypes` | equality and hash of the DocTypes only | yes |
| 9 | `test_repr_shows_names_and_keys_and_no_default` | shows the schemas | yes |
| 10 | `test_no_name_of_an_owner_is_reserved` | reserves `tenant` and `version` | no |
| 11 | `test_two_classes_alike_in_name_and_fields_are_two` | one class per class name | yes |
| 12 | `test_one_class_under_two_keys_whatever_the_revision` | one key per class and revision | yes |
| 13 | `test_a_key_is_there_once` | merges doubled keys | yes |
| 14 | `test_what_a_registry_gives_is_no_doctype_to_own` | unwraps a `Defined` | yes |
| 15 | `test_the_owner_in_a_key_is_in_the_same_case` | compares owner and key without case | yes |
| 16 | `test_an_unknown_key_is_an_answer` | `find` takes a class for its name | no |
| 17 | `test_the_lowest_name_comes_first_whatever_the_fault` | tells a doubled key before the owner | yes |
| 18 | `test_by_class_and_by_key` | `find` gives a copy | yes |
| 19 | `test_whether_a_link_finds_its_target_is_not_asked_here` | refuses a link to an absent key | yes |
| 20 | `test_an_added_field_may_have_the_name_of_one_of_the_record` | refuses a source that is no owner | yes |
| 21 | `test_an_unknown_key_is_an_answer` | `find` answers only where an owner `tenant` is | yes |

## The builders' own faults planted again

The tests had been rewritten since the faults above were planted. All 36 of the first table, all 22 of the third round
and the 21 of "What it must never do" ([K08a](K08a.md)), written again against the source as it stands, were planted on
`ce8f695`, on Python 3.12.15 and 3.13.16. All 79 were noticed by an assertion of the row's own tests, on both. All
still fit the source. The 22 and the 21 had been written down as descriptions only, so their exact text is new.
