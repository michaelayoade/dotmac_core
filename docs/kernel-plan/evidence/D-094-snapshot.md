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
| `snapshot.py:32` | refuses the all-zero ID | `if isinstance(ID.validate(identity), Rejected):` -> `if isinstance(ID.validate(identity), Rejected) or not identity.int:` |
| `snapshot.py:40` | ignores the owner | `if self.target != doctype.key:` -> `if self.target.split('.')[1] != doctype.key.split('.')[1]:` |
| `snapshot.py:76` | advances the record advanced before | `return self.ref.at(self.doctype, self.version + 1, record)` -> `ref = _LAST.setdefault(self.ref.target, self.ref) return ref.at(self.doctype, self.version + 1, record)`; inserted `_LAST: dict = {}` |
| `snapshot.py:100` | leaves out the middle value | `return tuple(one.value for one in values_of(record).items)` -> `said = tuple(one.value for one in values_of(record).items) return said[:1] + said[2:]` |
| `snapshot.py:100` | compares only the first value | `values_of(record).items)` -> `values_of(record).items[:1])` |
| `snapshot.py:100` | compares only the outer values | `values_of(record).items)` -> `values_of(record).items[::2])` |
| `snapshot.py:40` | ignores the key if the ID is zero | `if self.target != doctype.key:` -> `if self.target != doctype.key and self.id.int:` |
| `snapshot.py:40` | a key that begins alike is the same | `if self.target != doctype.key:` -> `if not self.target.startswith(doctype.key):` |
| `snapshot.py:32` | highest ID refused | `if isinstance(ID.validate(identity), Rejected):` -> `if isinstance(ID.validate(identity), Rejected) or identity.int == 2**128 - 1:` |
| `snapshot.py:84` | values alone decide between versions of zero | `and self.version == other.version` -> `and (self.version == other.version or not self.ref.id.int)` |
| `snapshot.py:83` | another ID counts as equal at version 2 | `(self.doctype, self.ref) == (other.doctype, other.ref)` -> `(self.doctype, self.ref.target) == (other.doctype, other.ref.target) and (self.ref.id == other.ref.id or self.version == 2)` |
| `snapshot.py:83` | revision not compared | `(self.doctype, self.ref) == (other.doctype, other.ref)` -> `(self.ref,) == (other.ref,)` |
| `snapshot.py:83` | key not compared | `(self.doctype, self.ref) == (other.doctype, other.ref)` -> `(self.ref.id,) == (other.ref.id,)` |
| `snapshot.py:84` | version not compared | `and self.version == other.version` -> `` |
| `snapshot.py:55` | record not checked after version 1 | `object.__setattr__(made, "record", doctype.checked(record))` -> `object.__setattr__(made, "record", doctype.checked(record) if version == 1 else record)` |
| `snapshot.py:55` | record checked only for sample | `object.__setattr__(made, "record", doctype.checked(record))` -> `object.__setattr__(made, "record", doctype.checked(record) if doctype.key.startswith("sample") else record)` |
| `snapshot.py:54` | keeps the first version of a reference | `object.__setattr__(made, "version", version)` -> `object.__setattr__(made, "version", _SEEN.setdefault((self.target, self.id, version > 1), version))`; inserted `_SEEN: dict = {}` |
| `snapshot.py:55` | keeps the record first given at a version | `object.__setattr__(made, "record", doctype.checked(record))` -> `object.__setattr__(made, "record", _KEPT_R.setdefault((self.target, self.id, version), doctype.checked(record)))`; inserted `_KEPT_R: dict = {}` |
| `snapshot.py:76` | next counts from the highest version seen | `self.version + 1, record)` -> `_top(self.version) + 1, record)`; inserted `_TOP = [0] def _top(version): _TOP[0] = max(_TOP[0], version) if version < 100 else version return _TOP[0]` |
| `snapshot.py:40` | a reference keeps the DocType asked before | inserted `doctype = _FIRST.setdefault(self.target, doctype)`; inserted `_FIRST: dict = {}` |
| `snapshot.py:76` | next forgets the step | `self.version + 1, record)` -> `self.version, record)` |
| `snapshot.py:48` | a version of None passes | `if isinstance(_VERSION.validate(version), Rejected):` -> `if version is not None and isinstance(_VERSION.validate(version), Rejected):` |
| `snapshot.py:54` | version 1 is stored as True | `object.__setattr__(made, "version", version)` -> `object.__setattr__(made, "version", version == 1 or version)` |
| `snapshot.py:56` | at returns None for an extended DocType | `return made` -> `return None if any(m.source for m in doctype.schema.members) else made` |
| `snapshot.py:76` | next is kept by reference and version | `return self.ref.at(self.doctype, self.version + 1, record)` -> `key = (self.ref, self.version) if key not in _N: _N[key] = self.ref.at(self.doctype, self.version + 1, record) return _N[key]`; appended: _N = {} |
| `snapshot.py:35` | the ID is stored as a new equal UUID | `object.__setattr__(self, "id", identity)` -> `object.__setattr__(self, "id", UUID(int=identity.int))` |
| `snapshot.py:34` | target is a subclass of str | `object.__setattr__(self, "target", doctype.key)` -> `object.__setattr__(self, "target", type("K", (str,), {})(doctype.key))` |
| `snapshot.py:54` | version 2 is stored as 2.0 | `object.__setattr__(made, "version", version)` -> `object.__setattr__(made, "version", float(version) if version == 2 else version)` |
| `snapshot.py:53` | the snapshot holds an equal reference | `object.__setattr__(made, "ref", self)` -> `object.__setattr__(made, "ref", Ref(doctype, self.id))` |
| `snapshot.py:16` | the version member starts at 0 | `IntegerField(minimum=1))` -> `IntegerField(minimum=0))` |
| `snapshot.py:53` | the first equal reference is held | `object.__setattr__(made, "ref", self)` -> `object.__setattr__(made, "ref", _H.setdefault(self, self))`; appended: _H = {} |
| `snapshot.py:32` | an ID equal to one accepted is not judged | `if isinstance(ID.validate(identity), Rejected):` -> `known = type(identity) is UUID and identity in _I if not known and isinstance(ID.validate(identity), Rejected):`; inserted `_I.add(identity)`; appended: _I = set() |
| `snapshot.py:43` | the first equal DocType of a key is given back | `return doctype` -> `return _D.setdefault((doctype.key, doctype.revision), doctype)`; appended: _D = {} |
| `snapshot.py:52` | the first equal DocType is stored | `object.__setattr__(made, "doctype", doctype)` -> `object.__setattr__(made, "doctype", _D.setdefault((doctype.key, doctype.revision), doctype))`; appended: _D = {} |
| `snapshot.py:48` | a version equal to one accepted is not judged | `if isinstance(_VERSION.validate(version), Rejected):` -> `if version not in _V and isinstance(_VERSION.validate(version), Rejected):`; inserted `_V.append(version)`; appended: _V = [] |

Outside the world: values of other field kinds.
