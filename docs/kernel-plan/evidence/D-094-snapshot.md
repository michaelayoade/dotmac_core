# D-094, `snapshot.py` (K06b): the small world against planted faults

The world is in the paper of K06b; the test is `tests/units/test_world_snapshot.py`. It runs
in under 0.05 seconds. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

The expected answer is never made with a class or function of the program: an answer is
taken apart into its class, each value with its type, and objects by `is`.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review of `193c1cf` | 2 | 2 |
| Named in the first review | 4 | 4 |
| Named in the review of `0c62230` | 3 | 3 |
| One item of several | 2 | 2 |
| Kept from a call before | 4 | 4 |
| Remembered (second round) | 5 | 5 |
| Handed to a constructor | 5 | 5 |
| Combined kinds | 10 | 10 |
| A single rule | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/snapshot.py` as it stands, replace the first text by the
second at the line given (further changes of the same fault follow after `;`, and
"appended" goes to the end of the file). Line breaks are written as spaces; keep the
indentation of the file. All 37 were noticed. Those of the review of
`193c1cf` were planted on the world as it is now; the others before the assertions that
review asked for were added, none of which takes one away.

| At | Fault | Change |
|---|---|---|
| `snapshot.py:42` | IDs zero and one exchanged for triples | `object.__setattr__(self, "id", identity)` -> the other of the two IDs if the key ends in `triple` |
| `snapshot.py:16` | the version member named by a subclass of `str` | after `_VERSION`: `object.__setattr__(_VERSION, "name", <subclass of str>("version"))` |
| `snapshot.py:39` | refuses the all-zero ID | `if isinstance(ID.validate(identity), Rejected):` -> `if isinstance(ID.validate(identity), Rejected) or not identity.int:` |
| `snapshot.py:47` | ignores the owner | `if self.target != doctype.key:` -> `if self.target.split('.')[1] != doctype.key.split('.')[1]:` |
| `snapshot.py:83` | advances the record advanced before | `return self.ref.at(self.doctype, self.version + 1, record)` -> `ref = _LAST.setdefault(self.ref.target, self.ref) return ref.at(self.doctype, self.version + 1, record)`; inserted `_LAST: dict = {}` |
| `snapshot.py:107` | leaves out the middle value | `return tuple(one.value for one in values_of(record).items)` -> `said = tuple(one.value for one in values_of(record).items) return said[:1] + said[2:]` |
| `snapshot.py:107` | compares only the first value | `values_of(record).items)` -> `values_of(record).items[:1])` |
| `snapshot.py:107` | compares only the outer values | `values_of(record).items)` -> `values_of(record).items[::2])` |
| `snapshot.py:47` | ignores the key if the ID is zero | `if self.target != doctype.key:` -> `if self.target != doctype.key and self.id.int:` |
| `snapshot.py:47` | a key that begins alike is the same | `if self.target != doctype.key:` -> `if not self.target.startswith(doctype.key):` |
| `snapshot.py:39` | highest ID refused | `if isinstance(ID.validate(identity), Rejected):` -> `if isinstance(ID.validate(identity), Rejected) or identity.int == 2**128 - 1:` |
| `snapshot.py:91` | values alone decide between versions of zero | `and self.version == other.version` -> `and (self.version == other.version or not self.ref.id.int)` |
| `snapshot.py:90` | another ID counts as equal at version 2 | `(self.doctype, self.ref) == (other.doctype, other.ref)` -> `(self.doctype, self.ref.target) == (other.doctype, other.ref.target) and (self.ref.id == other.ref.id or self.version == 2)` |
| `snapshot.py:90` | revision not compared | `(self.doctype, self.ref) == (other.doctype, other.ref)` -> `(self.ref,) == (other.ref,)` |
| `snapshot.py:90` | key not compared | `(self.doctype, self.ref) == (other.doctype, other.ref)` -> `(self.ref.id,) == (other.ref.id,)` |
| `snapshot.py:91` | version not compared | `and self.version == other.version` -> `` |
| `snapshot.py:62` | record not checked after version 1 | `object.__setattr__(made, "record", doctype.checked(record))` -> `object.__setattr__(made, "record", doctype.checked(record) if version == 1 else record)` |
| `snapshot.py:62` | record checked only for sample | `object.__setattr__(made, "record", doctype.checked(record))` -> `object.__setattr__(made, "record", doctype.checked(record) if doctype.key.startswith("sample") else record)` |
| `snapshot.py:61` | keeps the first version of a reference | `object.__setattr__(made, "version", version)` -> `object.__setattr__(made, "version", _SEEN.setdefault((self.target, self.id, version > 1), version))`; inserted `_SEEN: dict = {}` |
| `snapshot.py:62` | keeps the record first given at a version | `object.__setattr__(made, "record", doctype.checked(record))` -> `object.__setattr__(made, "record", _KEPT_R.setdefault((self.target, self.id, version), doctype.checked(record)))`; inserted `_KEPT_R: dict = {}` |
| `snapshot.py:83` | next counts from the highest version seen | `self.version + 1, record)` -> `_top(self.version) + 1, record)`; inserted `_TOP = [0] def _top(version): _TOP[0] = max(_TOP[0], version) if version < 100 else version return _TOP[0]` |
| `snapshot.py:47` | a reference keeps the DocType asked before | inserted `doctype = _FIRST.setdefault(self.target, doctype)`; inserted `_FIRST: dict = {}` |
| `snapshot.py:83` | next forgets the step | `self.version + 1, record)` -> `self.version, record)` |
| `snapshot.py:55` | a version of None passes | `if isinstance(_VERSION.validate(version), Rejected):` -> `if version is not None and isinstance(_VERSION.validate(version), Rejected):` |
| `snapshot.py:61` | version 1 is stored as True | `object.__setattr__(made, "version", version)` -> `object.__setattr__(made, "version", version == 1 or version)` |
| `snapshot.py:63` | at returns None for an extended DocType | `return made` -> `return None if any(m.source for m in doctype.schema.members) else made` |
| `snapshot.py:83` | next is kept by reference and version | `return self.ref.at(self.doctype, self.version + 1, record)` -> `key = (self.ref, self.version) if key not in _N: _N[key] = self.ref.at(self.doctype, self.version + 1, record) return _N[key]`; appended: _N = {} |
| `snapshot.py:42` | the ID is stored as a new equal UUID | `object.__setattr__(self, "id", identity)` -> `object.__setattr__(self, "id", UUID(int=identity.int))` |
| `snapshot.py:41` | target is a subclass of str | `object.__setattr__(self, "target", doctype.key)` -> `object.__setattr__(self, "target", type("K", (str,), {})(doctype.key))` |
| `snapshot.py:61` | version 2 is stored as 2.0 | `object.__setattr__(made, "version", version)` -> `object.__setattr__(made, "version", float(version) if version == 2 else version)` |
| `snapshot.py:60` | the snapshot holds an equal reference | `object.__setattr__(made, "ref", self)` -> `object.__setattr__(made, "ref", Ref(doctype, self.id))` |
| `snapshot.py:16` | the version member starts at 0 | `IntegerField(minimum=1))` -> `IntegerField(minimum=0))` |
| `snapshot.py:60` | the first equal reference is held | `object.__setattr__(made, "ref", self)` -> `object.__setattr__(made, "ref", _H.setdefault(self, self))`; appended: _H = {} |
| `snapshot.py:39` | an ID equal to one accepted is not judged | `if isinstance(ID.validate(identity), Rejected):` -> `known = type(identity) is UUID and identity in _I if not known and isinstance(ID.validate(identity), Rejected):`; inserted `_I.add(identity)`; appended: _I = set() |
| `snapshot.py:50` | the first equal DocType of a key is given back | `return doctype` -> `return _D.setdefault((doctype.key, doctype.revision), doctype)`; appended: _D = {} |
| `snapshot.py:59` | the first equal DocType is stored | `object.__setattr__(made, "doctype", doctype)` -> `object.__setattr__(made, "doctype", _D.setdefault((doctype.key, doctype.revision), doctype))`; appended: _D = {} |
| `snapshot.py:55` | a version equal to one accepted is not judged | `if isinstance(_VERSION.validate(version), Rejected):` -> `if version not in _V and isinstance(_VERSION.validate(version), Rejected):`; inserted `_V.append(version)`; appended: _V = [] |

Outside the world: values of other field kinds.

## Third round: repeated refusals, names alike, one part different

Planted against the tests as they are now, on Python 3.12.15 and 3.13.16, with the same
result. The tests named are those that failed by an assertion. All 16 were noticed.

| Question | Fault | At | Test that fails |
|---|---|---|---|
| The same refused call twice running, and after a good one | version verdict kept before it is judged | `snapshot.py:55` | `test_the_world_of_snapshots` |
| The same refused call twice running, and after a good one | a wrong ID is refused once | `snapshot.py:40` | `test_the_world_of_snapshots` |
| The same refused call twice running, and after a good one | a wrong reference is refused once | `snapshot.py:49` | `test_the_world_of_snapshots` |
| The same refused call twice running, and after a good one | a wrong record is refused once | `snapshot.py:62` | `test_the_world_of_snapshots` |
| The same refused call twice running, and after a good one | a snapshot made directly is refused once | `snapshot.py:79` | `test_the_world_of_snapshots` |
| The same refused call twice running, and after a good one | a subclass between brackets is refused once (D-095) | `snapshot.py:33` | `test_only_a_plain_text_is_kept_between_the_brackets[FirstPlain]`, `test_only_a_plain_text_is_kept_between_the_brackets[FirstSly]` |
| Names that begin alike | expect takes a key that begins like its own | `snapshot.py:47` | `test_the_world_of_snapshots` |
| Names that begin alike | expect takes a key that its own begins with | `snapshot.py:47` | `test_the_world_of_snapshots` |
| Names that begin alike | references equal by the beginning of the key | `snapshot.py:28` | `test_the_world_of_snapshots` |
| One part different | Ref: target left out | `snapshot.py:26` | `test_it_never_changes`, `test_the_same_id_under_two_doctypes_is_two_references`, `test_the_world_of_snapshots` |
| One part different | Ref: id left out | `snapshot.py:27` | `test_equal_records_with_other_ids_are_two_records`, `test_it_never_changes`, `test_the_world_of_snapshots` |
| One part different | Snapshot: DocType left out | `snapshot.py:90` | `test_it_is_equal_by_all_it_says`, `test_the_world_of_snapshots` |
| One part different | Snapshot: reference left out | `snapshot.py:90` | `test_equal_records_with_other_ids_are_two_records`, `test_the_world_of_snapshots` |
| One part different | Snapshot: version left out | `snapshot.py:91` | `test_it_is_equal_by_all_it_says`, `test_the_world_of_snapshots` |
| One part different | Snapshot: values left out | `snapshot.py:92` | `test_it_is_equal_by_all_it_says`, `test_the_world_of_snapshots`, `test_what_is_only_equal_is_not_the_same_snapshot` |
| Names that begin alike | values equal by the beginning of a text | `snapshot.py:92` | `test_the_world_of_snapshots`, `test_what_is_only_equal_is_not_the_same_snapshot` |

### Every line that compares or looks up a text

| Line | What is compared | Loosened by | Test that fails |
|---|---|---|---|
| `snapshot.py:47` | the key of the reference in `expect` | expect takes a key that begins like its own; expect takes a key that its own begins with | `test_the_world_of_snapshots` |
| `snapshot.py:90` | references of two snapshots (the target of a `Ref`) | references equal by the beginning of the key | `test_the_world_of_snapshots` |
| `snapshot.py:92` | the values of two records | values equal by the beginning of a text | `test_the_world_of_snapshots` |

## Closing check

Replayed after its cases were added, on both versions, each noticed by an assertion:
schemas kept by identity before they are checked; a target, and a kept `Ref[...]`, without
regard to case; versions modulo 2**32; only one step below `str` refused; an empty or a
dotted subclass text let through.

## Two parts wrong at once, and values that are only equal

Planted alone on both versions; each noticed by an assertion of the world.

| At | Fault |
|---|---|
| `snapshot.py:54` | the version judged before `expect` |
| `snapshot.py:54` | the record judged before `expect` |
| `snapshot.py:38` | the ID judged before the DocType |
| `snapshot.py:54` | `at` asks for the DocType only if the key differs |

## Second blind sample: the hash and the added values

Planted alone on both versions; each noticed by an assertion of the world: the
record or its values put into a snapshot's hash; added values, the first value,
the last value or all but the outer values left out of the comparison.

Observation: a record that holds a choice without a hash has no hash itself
(`TypeError`), while its snapshot has one. The world only compares such records.

## Classes compared by name, and comparisons the tool doesn't read

A namesake stands at each place in the world (`namesakes`); the tool's further
faults are all noticed. It makes no faults of the hand-written equality: `parts`,
`comparing`, `added_values`, `namesakes` and `empty_values` hold it, through the
one helper for equality and hash, `told_apart`.

## Crossing with the shared list (DEC-026)

Down: each public operation and rule. Across: the lists of `tests/units/lets_in.py`.
A cell names a function of `test_world_snapshot.py`, or says after "no:" why that type
can't come there.

| Operation or rule | values | states | DocTypes | names, keys | kinds | IDs | none to three |
|---|---|---|---|---|---|---|---|
| `Ref[...]` | `namesakes`; other items are K07a | no: names a record class | no: names a record class | `namesakes` | no: takes no field kind | no: takes no ID | no: takes no count |
| `Ref(doctype, id)` | `refusals`, `two_wrong` | no: takes no state | `crossed_forms`, `two_wrong` | `crossed_keys` | no: takes no field kind | `crossed_ids` | no: takes no count |
| `expect` | no: takes no value | no: takes no state | `crossed_forms` (both sides) | `crossed_keys` (both sides) | no: takes no field kind | no: the ID is not read | no: one DocType |
| `at` | `refusals` (version, record) | no: a state comes inside a record | `crossed_forms` (both sides) | `crossed_keys` | `crossed_kinds` | `crossed_ids` | `crossed_counts` |
| `next` | `refusals`, `two_wrong` | no: as `at` | `crossed_forms` | no: as `at` | no: as `at` | `crossed_ids` | `crossed_ids` |
| snapshot equality, hash | `crossed_values`, `empty_values` | `crossed_values`, `added_values` | `crossed_forms` (both sides) | `crossed_names`, `crossed_keys` | `crossed_kinds` | `crossed_ids` | `crossed_counts` |
| reference equality, hash | no: takes no value | no: takes no state | `crossed_forms`: the key alone counts | `crossed_keys` | no: takes no field kind | `crossed_ids` | no: one key and one ID |
| `repr` | `references` (no value shown) | no: takes no state | no: the paper says only what is left out | no: the same | no: takes no field kind | no: not promised | no: the same |
| `Snapshot()` refuses | no: takes no value | no: takes no state | no: takes no DocType | no: takes no name | no: takes no field kind | no: takes no ID | no: takes no count |

Asked beside the list: a `UUID` that says it was made safely (`crossed_ids`).
Versions have no list: 1, 2, the highest and refused ones.

Replayed on both versions: every entry of the review's `planted.json` for this row
and every blind miss so far. Noticed by an assertion, except the entries the review
marks as controls, which change nothing.

A class of the same name (`namesake` in `fixed.py`) stands at each place that asks
for the exact class (`other_classes`).

A comparison that sorts the values of a frozenset changes nothing for values that can
be shown; one that can't (a whole number of 5,001 digits) makes it raise, and equal
ones are no longer equal. `unshowable_values` holds it.

## The independent replay on 86e8c15

Three faults of `snapshot.py` weren't noticed by the row's own tests. Two now are: a class
between the brackets of `Ref[...]` becoming its name (`blind/links2.json#3`), and `__eq__`
answering `NotImplemented` (`blind/links3.json#15`). The third, the record checked before the
version (`blind/links3.json#9`), is left: K06b's paper says at line 37, "Where several of
these are broken at once, which is told first isn't promised."

