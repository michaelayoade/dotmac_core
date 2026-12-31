# D-094 · `schema` (K05.1b)

World and size: the paper of the row. Test: `tests/units/test_world_schema.py`.

Each fault was planted alone in a copy of `src/`, and only the worlds of the row were run. It
counts as noticed when a test fails by an assertion in its call. Without a fault every test
passes. Python 3.12.15 and 3.13.16 gave the same result. The row in all: 64
planted, 64 noticed.

| Faults | Planted | Noticed |
|---|---:|---:|
| Planted before the review, again | 10 | 10 |
| Named by the review | 3 | 3 |
| New: remembered, handed to a constructor, two rules | 1 | 1 |

## Each planted fault

To repeat one: in `src/dotmac_core/schema.py`, replace the first text by the second at the line
given. Line breaks and indentation are written as single spaces; keep those of the file.

| At | Fault | Change |
|---|---|---|
| `schema.py:275` | nullable tuple typing skipped | `return is_same_type(said, member.written_type)` -> `return (member.takes_null and before_brackets(said) is tuple) or is_same_type(said, member.written_type)` |
| `schema.py:236` | only the first unknown name told | `faults += [UnknownField(name) for name in given if name not in known]` -> `faults += [UnknownField(name) for name in given if name not in known][:1]` |
| `schema.py:237` | unknown names first | `return Rejected(tuple(faults)) if faults else` -> `faults.sort(key=lambda one: not isinstance(one, UnknownField)) return Rejected(tuple(faults)) if faults else` |
| `schema.py:227` | middle member not judged | `for member in self.members: value = given.get` -> `for member in self.members[:1] + self.members[2:]: value = given.get` |
| `schema.py:201` | only neighbours compared | `if member.key in seen:` -> `if member.key in seen and member.key == self.members[len(seen) - 1].key:` |
| `schema.py:169` | default judged once | `answer = self.field.validate(judged)` -> `answer = _SEEN.setdefault((id(self), id(judged)), self.field.validate(judged)) if value is MISSING else self.field.validate(judged)`; inserted `_SEEN: dict = {}` |
| `schema.py:208` | a second source takes a used name | `if self.part(source):` -> `if self.part(source) and source != "custom":` |
| `schema.py:218` | a source finds all that start alike | `replace(one, source="") for one in self.members if one.source == source` -> `replace(one, source="") for one in self.members if one.source.startswith(source)` |
| `schema.py:308` | last declaration not typed | `if not _is_written_as(written.get(name), member):` -> `if name != names[-1] and not _is_written_as(written.get(name), member):` |
| `schema.py:304` | second use not seen | `if any(one is other for other in used):` -> `if used and one is used[-1] and False:` |
| `schema.py:232` | given becomes an integer | `values.append(Value(member.key, answer.value, given=was_given))` -> `values.append(Value(member.key, answer.value, given=int(was_given)))` |
| `schema.py:227` | a middle refusal skipped | `for member in self.members: value = given.get(member.key, MISSING) answer = member.validate(value)` -> `for member in self.members: value = given.get(member.key, MISSING) answer = member.validate(value) if member is self.members[1] and not isinstance(answer, Accepted): continue` |
| `schema.py:234` | error limit of a schema fault lost | `faults.append(Refused(member.key, answer.errors))` -> `faults.append(Refused(member.key, tuple(type(e)(*(0 for _ in e.__dataclass_fields__)) for e in answer.errors)))` |
| `schema.py:212` | extended keeps the field of the first source | `added = tuple(replace(one, source=source) for one in more.members)` -> `added = tuple(replace(one, source=source, field=_SEEN.setdefault(one.name, one.field)) for one in more.members)`; inserted `_SEEN: dict = {}` |

Outside the world: More than three fields or two sources; text annotations; hostile classes.
