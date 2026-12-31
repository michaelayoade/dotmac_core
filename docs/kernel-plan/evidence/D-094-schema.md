# D-094 · `schema` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_schema.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 120
planted, 120 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 10 | 10 |
| Named by the review | 3 | 3 |
| New: remembered, handed to a constructor, two rules | 1 | 1 |
| Second review; one part different, the same call again, names alike | 10 | 10 |
| A line that compares or looks up a text, loosened | 18 | 18 |
| Closing check, as the review named it | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/schema.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `schema.py:296` | nullable tuple typing skipped | `return is_same_type(said, member.written_type)` -> `return (member.takes_null and before_brackets(said) is tuple) or is_same_type(said, member.written_type)` |
| `schema.py:257` | only the first unknown name told | `faults += [UnknownField(name) for name in given if name not in known]` -> `faults += [UnknownField(name) for name in given if name not in known][:1]` |
| `schema.py:258` | unknown names first | `return Rejected(tuple(faults)) if faults else` -> `faults.sort(key=lambda one: not isinstance(one, UnknownField)) return Rejected(tuple(faults)) if faults else` |
| `schema.py:248` | middle member not judged | `for member in self.members: value = given.get` -> `for member in self.members[:1] + self.members[2:]: value = given.get` |
| `schema.py:221` | only neighbours compared | `if member.key in seen:` -> `if member.key in seen and member.key == self.members[len(seen) - 1].key:` |
| `schema.py:189` | default judged once | `answer = self.field.validate(judged)` -> `answer = _SEEN.setdefault((id(self), id(judged)), self.field.validate(judged)) if value is MISSING else self.field.validate(judged)`; inserted `_SEEN: dict = {}` |
| `schema.py:228` | a second source takes a used name | `if self.part(source):` -> `if self.part(source) and source != "custom":` |
| `schema.py:238` | a source finds all that start alike | `replace(one, source="") for one in self.members if one.source == source` -> `replace(one, source="") for one in self.members if one.source.startswith(source)` |
| `schema.py:329` | last declaration not typed | `if not _is_written_as(written.get(name), member):` -> `if name != names[-1] and not _is_written_as(written.get(name), member):` |
| `schema.py:325` | second use not seen | `if any(one is other for other in used):` -> `if used and one is used[-1] and False:` |
| `schema.py:253` | given becomes an integer | `values.append(Value(member.key, answer.value, given=was_given))` -> `values.append(Value(member.key, answer.value, given=int(was_given)))` |
| `schema.py:248` | a middle refusal skipped | `for member in self.members: value = given.get(member.key, MISSING) answer = member.validate(value)` -> `for member in self.members: value = given.get(member.key, MISSING) answer = member.validate(value) if member is self.members[1] and not isinstance(answer, Accepted): continue` |
| `schema.py:255` | error limit of a schema fault lost | `faults.append(Refused(member.key, answer.errors))` -> `faults.append(Refused(member.key, tuple(type(e)(*(0 for _ in e.__dataclass_fields__)) for e in answer.errors)))` |
| `schema.py:232` | extended keeps the field of the first source | `added = tuple(replace(one, source=source) for one in more.members)` -> `added = tuple(replace(one, source=source, field=_SEEN.setdefault(one.name, one.field)) for one in more.members)`; inserted `_SEEN: dict = {}` |
| `schema.py:407` | added fields compared by name alone | `and _by_name(other) == _by_name(self)` -> `and {k: v for k, v in _by_name(other).items() if "." not in k} == {k: v for k, v in _by_name(self).items() if "." not in k} and set(_by_name(other)) == set(_by_name(self))` |
| `schema.py:407` | the first value left out of equality | `and _by_name(other) == _by_name(self)` -> `and list(_by_name(other).values())[1:] == list(_by_name(self).values())[1:]` |
| `schema.py:407` | the last value left out of equality | `and _by_name(other) == _by_name(self)` -> `and list(_by_name(other).values())[:-1] == list(_by_name(self).values())[:-1]` |
| `schema.py:139` | a member compares without its source | `source: str = "" def __post_init__` -> `source: str = dc_field(default="", compare=False) def __post_init__`; inserted `from dataclasses import field as dc_field` |
| `schema.py:86` | an unknown name compares without its name | `class UnknownField: """A name that the schema doesn't have.""" name: str` -> `class UnknownField: """A name that the schema doesn't have.""" name: str = dc_field(compare=False)`; inserted `from dataclasses import field as dc_field` |
| `schema.py:228` | a source refused only once | `if self.part(source): raise DefinitionError(source, "is already a source")` -> `if ((source, "used")) not in _SEEN: _SEEN.add((source, "used")) if self.part(source): raise DefinitionError(source, "is already a source")`; inserted `_SEEN: set = set()` |
| `schema.py:222` | a name twice refused only once | `raise DefinitionError(member.key, "must be there once")` -> `if (member.key) not in _SEEN: _SEEN.add(member.key) raise DefinitionError(member.key, "must be there once")`; inserted `_SEEN: set = set()` |
| `schema.py:238` | a source is found by its beginning | `replace(one, source="") for one in self.members if one.source == source` -> `replace(one, source="") for one in self.members if one.source == source or (source and one.source.startswith(source))` |
| `schema.py:228` | a source is refused if one begins like it | `if self.part(source):` -> `if self.part(source) or any(m.source.startswith(source) for m in self.members):` |
| `schema.py:257` | an unknown name that starts a known one passes | `faults += [UnknownField(name) for name in given if name not in known]` -> `faults += [UnknownField(name) for name in given if not any(k.startswith(name) for k in known)]` |
| `schema.py:144` | source judged only if it starts with nothing | `if type(self.source) is not str or self.source != "":` -> `if type(self.source) is not str or not self.source.startswith(""):` |
| `schema.py:221` | key twice if one begins with the other | `if member.key in seen:` -> `if any(member.key.startswith(k) for k in seen):` |
| `schema.py:221` | key twice if it begins another | `if member.key in seen:` -> `if any(k.startswith(member.key) for k in seen):` |
| `schema.py:238` | part finds sources that the asked one begins with | `for one in self.members if one.source == source` -> `for one in self.members if one.source == source or (one.source and source.startswith(one.source))` |
| `schema.py:249` | a value found under a longer key | `value = given.get(member.key, MISSING)` -> `value = next((v for k, v in given.items() if k.startswith(member.key)), MISSING)` |
| `schema.py:249` | a value found under a shorter key | `value = given.get(member.key, MISSING)` -> `value = next((v for k, v in given.items() if member.key.startswith(k)), MISSING)` |
| `schema.py:257` | a name that begins with a known key passes | `for name in given if name not in known]` -> `for name in given if not any(name.startswith(k) for k in known)]` |
| `schema.py:265` | a schema name that begins the right one passes | `return schema.name == own.name and` -> `return own.name.startswith(schema.name) and` |
| `schema.py:265` | a schema name that begins with the right one passes | `return schema.name == own.name and` -> `return schema.name.startswith(own.name) and` |
| `schema.py:282` | a text annotation only ends like Declared | `== "Declared" and after` -> `[-8:] == "Declared" and after` |
| `schema.py:282` | a text annotation only contains Declared | `before.rpartition(".")[2] == "Declared"` -> `"Declare" in before.rpartition(".")[2]` |
| `schema.py:282` | a text annotation has a bracket somewhere | `after.endswith("]")` -> `"]" in after` |
| `schema.py:316` | a name that begins like one of Python's is Python's | `if one not in _PYTHONS_OWN or one in written` -> `if not one.startswith(tuple(_PYTHONS_OWN)) or one in written` |
| `schema.py:316` | a written name that begins a Python one keeps it | `or one in written or is_declared` -> `or any(one.startswith(w) for w in written) or is_declared` |
| `schema.py:318` | an annotation without a field passes if a name begins with it | `[one for one in written if one not in body]` -> `[one for one in written if not any(b.startswith(one) for b in body)]` |
| `schema.py:329` | the annotation of a longer name is taken | `written.get(name), member` -> `next((v for k, v in written.items() if k.startswith(name)), None), member` |
| `schema.py:319` | the declaration of a longer name is taken | `one = body.get(name)` -> `one = body.get(name) or next((v for k, v in body.items() if k.startswith(name)), None)` |
| `schema.py:407` | records equal if names begin each other | `and _by_name(other) == _by_name(self)` -> `and len(_by_name(other)) == len(_by_name(self)) and all(any((a.startswith(b) or b.startswith(a)) and v == w for b, w in _by_name(other).items()) for a, v in _by_name(self).items())` |
| `schema.py:406` | record classes compared by their names | `and type(other) is type(self)` -> `and type(other).__name__ == type(self).__name__` |

## Lines that compare or look up a text

Each was loosened so that names or keys that begin alike count as one.

| Line | Loosened | A test that fails |
|---|---|---|
| `schema.py:238` | a source finds all that start alike | `test_a_refusal_is_the_same_each_time` (and 3 more) |
| `schema.py:238` | a source is found by its beginning | `test_a_refusal_is_the_same_each_time` (and 2 more) |
| `schema.py:228` | a source is refused if one begins like it | `test_names_that_begin_alike_and_refusals_made_again` |
| `schema.py:257` | an unknown name that starts a known one passes | `test_keys_that_begin_alike_are_two_keys` (and 1 more) |
| `schema.py:144` | source judged only if it starts with nothing | `test_a_source_that_is_no_name_is_refused` |
| `schema.py:221` | key twice if one begins with the other | `test_keys_that_begin_alike_are_two_keys` (and 1 more) |
| `schema.py:221` | key twice if it begins another | `test_keys_that_begin_alike_are_two_keys` (and 1 more) |
| `schema.py:238` | part finds sources that the asked one begins with | `test_names_that_begin_alike_and_refusals_made_again` |
| `schema.py:249` | a value found under a longer key | `test_keys_that_begin_alike_are_two_keys` |
| `schema.py:249` | a value found under a shorter key | `test_keys_that_begin_alike_are_two_keys` |
| `schema.py:257` | a name that begins with a known key passes | `test_keys_that_begin_alike_are_two_keys` (and 1 more) |
| `schema.py:265` | a schema name that begins the right one passes | `test_the_name_of_a_schema_that_begins_alike` |
| `schema.py:265` | a schema name that begins with the right one passes | `test_every_schema_that_is_not_that_of_the_record` (and 1 more) |
| `schema.py:282` | a text annotation only ends like Declared | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:282` | a text annotation only contains Declared | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:282` | a text annotation has a bracket somewhere | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:316` | a name that begins like one of Python's is Python's | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:316` | a written name that begins a Python one keeps it | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:318` | an annotation without a field passes if a name begins with it | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:329` | the annotation of a longer name is taken | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:319` | the declaration of a longer name is taken | `test_names_of_a_class_body_that_begin_alike` |
| `schema.py:407` | records equal if names begin each other | `test_added_names_that_begin_alike` |

Not planted: `_TOLD_TO_CHECKERS` in `__setattr__`, since a finished record refuses before that
name is looked at.

## Closing check: each kind of fault at every place

Each was planted by a script that reads the module's syntax tree, one place at a time.

| Kind | Places | Noticed |
|---|---:|---:|
| A refusal that is made only the first time | 22 | 22 |
| Not said asked by truth, so zero or empty counts as not said | 8 | 7 |
| A class or an object compared by its name | 17 | 15 |
| An equality or a lookup of values that ignores case | 14 | 10 |
| `==` where values must be the same | 2 | 2 |
| An exact class asked with `isinstance`, so a subclass counts | 7 | 6 |
| Only the first of a sequence looked at | 17 | 17 |

Not noticed:

| Line | Kind | Code | Why |
|---|---|---|---|
| `schema.py:286` | An equality or a lookup of values that ignores case | `len(parts) != 1` | A count of arguments is compared with the number one. |
| `schema.py:429` | Not said asked by truth, so zero or empty counts as not said | `schema is None` | A record class holds a `Schema`, which counts as true; `Record` itself holds `None`. |
| `schema.py:322` | A class or an object compared by its name | `one.place is not place` | A place is a bare `object()`, whose equality is identity. |
| `schema.py:365` | A class or an object compared by its name | `base is not Holder` | The one base is `Holder` or `Record` there, and their names differ. |
| `schema.py:144` | An equality or a lookup of values that ignores case | `self.source != ""` | No text but the empty one folds to the empty one. |
| `schema.py:293` | An equality or a lookup of values that ignores case | `len(rest) != 1` | A count of arguments is compared with the number one. |
| `schema.py:353` | An equality or a lookup of values that ignores case | `len(bases) == 1` | A count of bases is compared with the number one. |
| `schema.py:406` | An exact class asked with `isinstance`, so a subclass counts | `type(other) is type(self)` | No record class has a subclass: its own class refuses one. |

Outside the world: More than three fields or two sources; text annotations; hostile classes.

## Further faults that no test notices

Found by the renewed fault tool; to be judged by somebody else.

| Line | Fault | Why a user of public names can't see it |
|---|---|---|
| 344 | the name asked instead of the class | `__new__` lets only `Record` and its private base through, so no other class reaches this line |
| 384 | `isinstance` left out | an object of the very class of a record is a record; only an object that lies about its class differs |
| 385 | `isinstance` for the class | a record class is never built on, so only an object that lies about its class differs |
