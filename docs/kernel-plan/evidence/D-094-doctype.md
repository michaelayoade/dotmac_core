# D-094 · `doctype` (K06a)

World and size: the paper of the row. Test: `tests/units/test_world_doctype.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 52
planted, 52 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 21 | 21 |
| Named by the review | 6 | 6 |
| New: remembered, handed to a constructor, two rules | 10 | 10 |
| Second review; one part different, the same call again, names alike | 9 | 9 |
| A line that compares or looks up a text, loosened | 4 | 4 |
| Closing check, as the review named it | 2 | 2 |

## Each planted fault

To repeat one: in `src/dotmac_core/doctype.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `doctype.py:94` | record left out of equality | `and self.record is other.record` -> (removed) |
| `doctype.py:82` | checked compares schemas by their length | `if type(record) is not self.record or not is_same( record.__described__, self.schema ):` -> `if type(record) is not self.record or len(record.__described__.members) != len(self.schema.members):` |
| `doctype.py:95` | the schema left out of equality | `and is_same(self.schema, other.schema)` -> (removed) |
| `doctype.py:95` | schemas compared by their names of fields | `and is_same(self.schema, other.schema)` -> `and [m.key for m in self.schema.members] == [m.key for m in other.schema.members]` |
| `doctype.py:26` | a malformed key refused only once | `raise DefinitionError(key, rule) from None` -> `if (key) not in _SEEN: _SEEN.add(key) raise DefinitionError(key, rule) from None`; inserted `_SEEN: set = set()` |
| `doctype.py:85` | a wrong record refused only once | `raise DefinitionError(self.key, "must have a record of this DocType")` -> `if (id(record)) not in _SEEN: _SEEN.add(id(record)) raise DefinitionError(self.key, "must have a record of this DocType")`; inserted `_SEEN: set = set()` |
| `doctype.py:151` | a kept name refused only once | `raise DefinitionError(name, "must not be a field of a record")` -> `if (name) not in _SEEN: _SEEN.add(name) raise DefinitionError(name, "must not be a field of a record")`; inserted `_SEEN: set = set()` |
| `doctype.py:93` | key is equal if it begins alike | `and (self.key, self.revision) == (other.key, other.revision)` -> `and self.key.startswith(other.key) and self.revision == other.revision` |
| `doctype.py:149` | a name that begins like tenant is kept | `if member.name in _KEPT:` -> `if member.name.startswith(tuple(_KEPT)):` |
| `doctype.py:93` | a key equal if the other begins with it | `and (self.key, self.revision) == (other.key, other.revision)` -> `and other.key.startswith(self.key) and self.revision == other.revision` |
| `doctype.py:149` | a field name that begins a kept one is kept | `if member.name in _KEPT:` -> `if any(kept.startswith(member.name) for kept in _KEPT):` |
| `doctype.py:95` | schemas equal if their field names begin each other | `and is_same(self.schema, other.schema)` -> `and len(self.schema.members) == len(other.schema.members) and all(a.key.startswith(b.key) or b.key.startswith(a.key) for a, b in zip(self.schema.members, other.schema.members))` |
| `doctype.py:82` | checked compares field names by their beginning | `if type(record) is not self.record or not is_same( record.__described__, self.schema ):` -> `if type(record) is not self.record or not all(a.key.startswith(b.key) or b.key.startswith(a.key) for a, b in zip(record.__described__.members, self.schema.members)):` |
| `doctype.py:82` | checked compares schemas by their keys | `if type(record) is not self.record or not is_same( record.__described__, self.schema ):` -> `if type(record) is not self.record or [m.key for m in record.__described__.members] != [m.key for m in self.schema.members]:` |
| `doctype.py:93` | keys compared without their case | `and (self.key, self.revision) == (other.key, other.revision)` -> `and (self.key.lower(), self.revision) == (other.key.lower(), other.revision)` |
| `doctype.py:148` | tenant between ordinary fields | `for member in own.members: if member.name in _KEPT:` -> `for member in own.members[:1] + own.members[-1:]: if member.name in _KEPT:` |
| `doctype.py:24` | malformed key a._bad | `check_name(name) # empty` -> `check_name(name.removeprefix("_")) # empty` |
| `doctype.py:143` | Boolean revision | `if type(revision) is not int or revision < 1:` -> `if not isinstance(revision, int) or revision < 1:` |
| `doctype.py:143` | revision zero with a schema | `if type(revision) is not int or revision < 1:` -> `if type(revision) is not int or revision < (1 if schema is None else 0):` |
| `doctype.py:148` | first field not looked at | `for member in own.members: if member.name in _KEPT:` -> `for member in own.members[1:]: if member.name in _KEPT:` |
| `doctype.py:148` | last field not looked at | `for member in own.members: if member.name in _KEPT:` -> `for member in own.members[:-1]: if member.name in _KEPT:` |
| `doctype.py:13` | only tenant kept | `_KEPT: Final = frozenset({"tenant", "version"})` -> `_KEPT: Final = frozenset({"tenant"})` |
| `doctype.py:147` | another source's tenant refused | `own = schema_of(record) for member in own.members:` -> `own = schema_of(record) for member in (schema or own).members:` |
| `doctype.py:23` | owner not checked | `check_name(owner)` -> (removed) |
| `doctype.py:24` | empty name taken | `check_name(name) # empty` -> `check_name(name or "x") # empty` |
| `doctype.py:35` | schema of another record | `return type(schema) is Schema and extends(schema, own)` -> `return type(schema) is Schema and len(schema.members) >= len(own.members)` |
| `doctype.py:153` | schema judged once per record | `if not _is_schema_of(given, own): rule = f"must have the schema of {record.__name__}, extended" raise DefinitionError(key, rule)` -> `if record not in _SEEN and not _is_schema_of(given, own): rule = f"must have the schema of {record.__name__}, extended" raise DefinitionError(key, rule) _SEEN[record] = 1`; inserted `_SEEN: dict = {}` |
| `doctype.py:162` | first DocType of a key kept | `return Defined(made)` -> `return _SEEN.setdefault((key, revision, record), Defined(made))`; inserted `_SEEN: dict = {}` |
| `doctype.py:94` | equal by the name of the class | `and self.record is other.record and is_same(self.schema, other.schema)` -> `and self.record.__name__ == other.record.__name__` |
| `doctype.py:93` | revision not compared | `and (self.key, self.revision) == (other.key, other.revision)` -> `and self.key == other.key` |
| `doctype.py:82` | checked remembers a record | `if type(record) is not self.record or not is_same( record.__described__, self.schema ): raise DefinitionError(self.key, "must have a record of this DocType") return record` -> `if id(record) not in _SEEN and (type(record) is not self.record or not is_same( record.__described__, self.schema )): raise DefinitionError(self.key, "must have a record of this DocType") _SEEN[id(record)] = record return record`; inserted `_SEEN: dict = {}` |
| `doctype.py:82` | checked ignores the schema | `if type(record) is not self.record or not is_same( record.__described__, self.schema ):` -> `if type(record) is not self.record:` |
| `doctype.py:82` | checked ignores the class | `if type(record) is not self.record or not is_same(` -> `if not is_same(` |
| `doctype.py:134` | Defined takes None | `check_doctype(doctype)` -> `_ = doctype is None or check_doctype(doctype)` |
| `doctype.py:74` | constructor refuses in other words | `raise DefinitionError(setting, "must be made by define")` -> `raise DefinitionError(setting, "must be a DocType")` |
| `doctype.py:31` | Record itself taken | `return is_class(record) and issubclass(record, Record) and record is not Record` -> `return is_class(record) and issubclass(record, Record)` |
| `doctype.py:158` | key lowercased | `object.__setattr__(made, "key", key)` -> `object.__setattr__(made, "key", key.lower())` |
| `doctype.py:159` | large revision rounded | `object.__setattr__(made, "revision", revision)` -> `object.__setattr__(made, "revision", int(float(revision)))` |
| `doctype.py:161` | second source lost | `object.__setattr__(made, "schema", given)` -> `object.__setattr__(made, "schema", given if len({m.source for m in given.members}) < 3 else own)` |
| `doctype.py:161` | hr.tenant dropped | `object.__setattr__(made, "schema", given)` -> `object.__setattr__(made, "schema", Schema(given.name, tuple(m for m in given.members if m.key != "hr.tenant")))` |
| `doctype.py:162` | None for a large revision with a schema | `return Defined(made)` -> `return None if schema is not None and revision > 2**62 else Defined(made)` |
| `doctype.py:82` | author classes compared by name | `if type(record) is not self.record or not is_same(` -> `if type(record).__name__ != self.record.__name__ or not is_same(` |
| `doctype.py:159` | revision handed to the constructor as True | `object.__setattr__(made, "revision", revision)` -> `object.__setattr__(made, "revision", revision == 1 or revision)` |
| `doctype.py:160` | record handed over as the first of its name | `object.__setattr__(made, "record", record)` -> `object.__setattr__(made, "record", _SEEN.setdefault(record.__name__, record))`; inserted `_SEEN: dict = {}` |
| `doctype.py:161` | schema of the first call of a key | `object.__setattr__(made, "schema", given)` -> `object.__setattr__(made, "schema", _SEEN.setdefault(key, given))`; inserted `_SEEN: dict = {}` |
| `doctype.py:158` | key handed over as the first of its name | `object.__setattr__(made, "key", key)` -> `object.__setattr__(made, "key", _SEEN.setdefault(key.split(".")[1], key))`; inserted `_SEEN: dict = {}` |
| `doctype.py:161` | own schema though one was given | `object.__setattr__(made, "schema", given)` -> `object.__setattr__(made, "schema", own if revision == 2 else given)` |
| `doctype.py:148` | another source and revision two: tenant refused | `for member in own.members: if member.name in _KEPT:` -> `for member in (schema if schema and revision > 1 else own).members: if member.name in _KEPT:` |
| `doctype.py:143` | large revision and Boolean | `if type(revision) is not int or revision < 1:` -> `if (type(revision) is not int and revision is not True) or revision < 1:` |
| `doctype.py:93` | equal if key or revision | `and (self.key, self.revision) == (other.key, other.revision)` -> `and (self.key == other.key or self.revision == other.revision)` |
| `doctype.py:110` | repr hides the revision of a schema with sources | `return f"DocType({self.key}, revision {shown(self.revision)})"` -> `return f"DocType({self.key}, revision {shown(1 if len(self.schema.members) > 3 else self.revision)})"` |
| `doctype.py:85` | checked gives an equal record | `raise DefinitionError(self.key, "must have a record of this DocType") return record` -> `raise DefinitionError(self.key, "must have a record of this DocType") return _SEEN.setdefault(record, record)`; inserted `_SEEN: dict = {}` |

Which of two broken rules of one definition is told first isn't promised (CP07). So the
review's change at `doctype.py:149`, which only swaps that order, is no fault.

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `doctype.py:93` | key is equal if it begins alike | `test_doctypes_that_differ_in_one_part_only` |
| `doctype.py:149` | a name that begins like tenant is kept | `test_every_kept_name_in_every_place` (and 1 more) |
| `doctype.py:93` | a key equal if the other begins with it | `test_doctypes_that_differ_in_one_part_only` |
| `doctype.py:149` | a field name that begins a kept one is kept | `test_names_of_added_fields_and_of_the_record_that_begin_alike` |
| `doctype.py:95` | schemas equal if their field names begin each other | `test_case_and_what_python_calls_equal_tell_doctypes_apart` (and 2 more) |
| `doctype.py:82` | checked compares field names by their beginning | `test_case_and_what_python_calls_equal_tell_doctypes_apart` (and 2 more) |

A key is split at its first point and each part judged; splitting at the last point gives
the same answer. Field names of two schemas are compared in `same.py`.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 9 | 9 |
| Not said asked by truth, so zero or empty counts as not said | 1 | 1 |
| A class or an object compared by its name | 7 | 7 |
| An equality or a lookup of values that ignores case | 2 | 2 |
| `==` where values must be the same | 2 | 2 |
| An exact class asked with `isinstance`, so a subclass counts | 5 | 4 |
| Only the first of a sequence looked at | 1 | 1 |

Not noticed:

| Line | Kind | Code | Why |
|---|---|---|---|
| `doctype.py:82` | An exact class asked with `isinstance`, so a subclass counts | `type(record) is not self.record` | No record class has a subclass: its own class refuses one. |

Noticed now: `test_what_only_says_that_it_is_of_the_records_class_is_refused` fails with `isinstance` there, since a
value that lies about its class passes it. `copy.replace` is asked in `test_doctype.py`.

Outside the world: Forged classes and `copy.replace`.
