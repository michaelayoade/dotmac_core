# D-094, `link.py` (K07a): the small world against planted faults

The world is in the paper of K07a; the test is `tests/units/test_world_link.py`. It runs
in under 0.05 seconds. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

The expected answer is never made with a class or function of the program: an answer is
taken apart into its class, each value with its type, and objects by `is`.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review of `193c1cf` | 2 | 2 |
| Named in the first review | 4 | 4 |
| Named in the review of `0c62230` | 1 | 1 |
| Kept from a call before | 6 | 6 |
| Remembered (second round) | 4 | 4 |
| Handed to a constructor | 6 | 6 |
| Combined kinds | 10 | 10 |
| A single rule | 4 | 4 |

## Each planted fault

To repeat one: in `src/dotmac_core/link.py` as it stands, replace the first text by the
second at the line given (further changes of the same fault follow after `;`, and
"appended" goes to the end of the file). Line breaks are written as spaces; keep the
indentation of the file. All 37 were noticed. Those of the review of
`193c1cf` were planted on the world as it is now; the others before the assertions that
review asked for were added, none of which takes one away.

| At | Fault | Change |
|---|---|---|
| `link.py:158` | the reference loses its ID before it is accepted | before `return Accepted(value)`: `object.__setattr__(value, "id", None)` |
| `link.py:157` | the reference loses its ID before it is refused | the same before `return Rejected((WrongTarget(self.target),))` |
| `link.py:130` | another rule for legacy.node | `if type(on_delete) is not OnDelete:` -> `if type(on_delete) is not OnDelete and target != 'legacy.node':` |
| `link.py:188` | hides an optional parent | `return inside if _is_link(inside) else None` -> `hidden = member.name == 'parent' and _is_nullable(kind) return inside if _is_link(inside) and not hidden else None` |
| `link.py:193` | marks an optional parent required | `return _is_nullable(_kind_of(member))` -> `return _is_nullable(_kind_of(member)) and member.name != 'parent'` |
| `link.py:158` | returns the reference before | `return Accepted(value)` -> `return Accepted(_LAST.setdefault(value.target, value))`; inserted `_LAST: dict = {}` |
| `link.py:156` | remembers the first target asked | `if value.target != self.target:` -> `if value.target != _FIRST.setdefault(id(Link), self.target):`; inserted `_FIRST: dict = {}` |
| `link.py:156` | a reference once taken is taken everywhere | `if value.target != self.target:` -> `if value.target != self.target and id(value) not in _TAKEN:`; inserted `_TAKEN.add(id(value))`; inserted `_TAKEN: set = set()` |
| `link.py:188` | link_of keeps the answer by name | `return inside if _is_link(inside) else None` -> `return _BY.setdefault(member.name, inside if _is_link(inside) else None)`; inserted `_BY: dict = {}` |
| `link.py:193` | may_be_null keeps the answer by name | `return _is_nullable(_kind_of(member))` -> `return _BY.setdefault(member.name, _is_nullable(_kind_of(member)))`; inserted `_BY: dict = {}` |
| `link.py:156` | same name of another owner accepted | `if value.target != self.target:` -> `if value.target.split('.')[1] != self.target.split('.')[1]:` |
| `link.py:156` | same owner accepted | `if value.target != self.target:` -> `if value.target.split('.')[0] != self.target.split('.')[0]:` |
| `link.py:156` | a named class takes any target | `if value.target != self.target:` -> `if value.target != self.target and type(self.to) is not str:` |
| `link.py:157` | wrong target names the value's | `WrongTarget(self.target),` -> `WrongTarget(value.target if self.to == 'Node' else self.target),` |
| `link.py:116` | equal whatever stands between the brackets | `_written: Spelling = field(repr=False)` -> `to: object = field(compare=False) _written: Spelling = field(repr=False, compare=False)` |
| `link.py:113` | equal whatever the target | `target: str` -> `target: str = field(compare=False)` |
| `link.py:130` | a rule of another enumeration for Record | `if type(on_delete) is not OnDelete:` -> `if type(on_delete) is not OnDelete and to is not Record:` |
| `link.py:130` | a rule as text for a named class | `if type(on_delete) is not OnDelete:` -> `if type(on_delete) is not OnDelete and type(to) is not str:` |
| `link.py:85` | what is written so with another generic class passes | `if not alias or before_brackets(written) is not Ref:` -> `if not alias:` |
| `link.py:100` | a dotted name is a class name | `plain and type(name) is str and name.isidentifier()` -> `plain and type(name) is str` |
| `link.py:155` | a UUID is missing | `return absence(value)` -> `return absence(None if type(value).__name__ == 'UUID' else value)` |
| `link.py:174` | link_of takes a field | `if not _is_member(member):` -> `if not _is_member(member) and not hasattr(member, 'field'):` |
| `link.py:130` | the first rule check is the only one | `if type(on_delete) is not OnDelete:` -> `if type(on_delete) is not OnDelete and target not in _OK:`; inserted `_OK.add(target)`; inserted `_OK: set = set()` |
| `link.py:136` | what stands between the brackets is kept by target | `object.__setattr__(self, "to", to)` -> `object.__setattr__(self, "to", _TO.setdefault(target, to))`; inserted `_TO: dict = {}` |
| `link.py:188` | a nullable link of sample.tag is no link | `return inside if _is_link(inside) else None` -> `tag = _is_nullable(kind) and _is_link(inside) and inside.target == 'sample.tag' return inside if _is_link(inside) and not tag else None` |
| `link.py:156` | a later class is refused no other target | `if value.target != self.target:` -> `if value.target != self.target and self.to is not Record:` |
| `link.py:54` | WrongTarget drops the owner | inserted `def __post_init__(self): object.__setattr__(self, "target", self.target.split(".")[-1])` |
| `link.py:157` | WrongTarget gets a subclass of str | `WrongTarget(self.target),` -> `WrongTarget(type("K", (str,), {})(self.target)),` |
| `link.py:157` | Rejected gets the fault twice | `return Rejected((WrongTarget(self.target),))` -> `return Rejected((WrongTarget(self.target),) * 2)` |
| `link.py:158` | Accepted gets an equal reference | `return Accepted(value)` -> `return Accepted(replace_ref(value))`; appended: def replace_ref(value): made = object.__new__(Ref) object.__setattr__(made, 'target', value.target) object.__setattr__(made, 'id', value.id) return made |
| `link.py:158` | Accepted gets a truth value for legacy | `return Accepted(value)` -> `return Accepted(value if value.target != 'legacy.node' else True)` |
| `link.py:135` | the link keeps a subclass of str as target | `object.__setattr__(self, "target", target)` -> `object.__setattr__(self, "target", type("K", (str,), {})(target))` |
| `link.py:136` | to is a subclass of str for a name | `object.__setattr__(self, "to", to)` -> `object.__setattr__(self, "to", type("K", (str,), {})(to) if type(to) is str else to)` |
| `link.py:158` | the first equal reference is accepted | `return Accepted(value)` -> `return Accepted(_E.setdefault(value, value))`; appended: _E = {} |
| `link.py:157` | a refusal is kept by the value's key | `return Rejected((WrongTarget(self.target),))` -> `return _W.setdefault(value.target, Rejected((WrongTarget(self.target),)))`; appended: _W = {} |
| `link.py:188` | link_of keeps the first equal link | `return inside if _is_link(inside) else None` -> `return _P.setdefault(inside, inside) if _is_link(inside) else None`; appended: _P = {} |
| `link.py:128` | a target once accepted takes any written form | `if to is None:` -> `if to is None and target not in _F:`; inserted `_F.add(target)`; appended: _F = set() |

**Declined:** the reviewer's cache of the written type by equality (`Ref[...]` kept in a
dictionary and the earlier object given back for an equal one). Two equal ways of writing
are the same type (K05.1b), so no rule of K07a tells the objects apart.

Outside the world: declarations on a class, values through a record, kinds from outside.

## Third round: repeated refusals, names alike, one part different

Planted against the tests as they are now, on Python 3.12.15 and 3.13.16, with the same
result. The tests named are those that failed by an assertion. All 15 were noticed.

| Question | Fault | At | Test that fails |
|---|---|---|---|
| The same refused call twice running, and after a good one | the deletion rule is kept before it is checked | `link.py:130` | `test_the_world_of_links` |
| The same refused call twice running, and after a good one | the rule is kept by hash before it is checked (E) | `link.py:130` | `test_the_world_of_links` |
| The same refused call twice running, and after a good one | a wrong written form is refused once | `link.py:129` | `test_the_world_of_links` |
| The same refused call twice running, and after a good one | a wrong target of validate is refused once | `link.py:156` | `test_the_world_of_links` |
| The same refused call twice running, and after a good one | what is no member is refused once | `link.py:176` | `test_the_world_of_links` |
| Names that begin alike | validate takes a target that begins like its own | `link.py:156` | `test_the_world_of_links` |
| Names that begin alike | validate takes a target that its own begins with | `link.py:156` | `test_the_world_of_links` |
| Names that begin alike | links equal by the beginning of the target | `link.py:117` | `test_the_world_of_links` |
| Names that begin alike | refusals equal by the beginning of the target | `link.py:54` | `test_the_world_of_links` |
| One part different | WrongTarget: target left out | `link.py:52` | `test_the_world_of_links` |
| One part different | Link: target left out | `link.py:113` | `test_the_world_of_links` |
| One part different | Link: class or name left out | `link.py:114` | `test_the_world_of_links` |
| The very object handed in | an equal ID is put in place of the one handed in | `link.py:158` | `test_the_world_of_links` |
| Names that begin alike | a name is refused that begins like a keyword | `link.py:100` | `test_the_world_of_links` |
| Names that begin alike | a name is refused that is the beginning of a keyword | `link.py:100` | `test_the_world_of_links` |

### Every line that compares or looks up a text

| Line | What is compared | Loosened by | Test that fails |
|---|---|---|---|
| `link.py:100` | a name among the words of Python | a name is refused that begins like a keyword; a name is refused that is the beginning of a keyword | `test_the_world_of_links` |
| `link.py:113-117` | the quoted name of two links compared | quoted names by the beginning (closing check) | `test_the_world_of_links` |
| `link.py:156` | the target of a reference in `validate`; also the targets of links and refusals | validate takes a target that begins like its own; validate takes a target that its own begins with; links equal by the beginning of the target; refusals equal by the beginning of the target | `test_the_world_of_links` |

## Closing check

Replayed after its cases were added, on both versions, each noticed by an assertion:
a target without regard to case; quoted names by the beginning; an equal target put into
the reference handed in.

## Two parts wrong at once, and values that are only equal

Planted alone on both versions; each noticed by an assertion of the world.

| At | Fault |
|---|---|
| `link.py:126` | the rule named before the target is judged |

## Each part of a link in the equality

Links that differ by `to` alone, and by what was written alone, are now in the
world. `on_delete` has one member, so no two links can differ by it.
`field(compare=False)` on it is still noticed: a link then counts as changeable.

## Classes compared by name, and comparisons the tool doesn't read

A namesake stands at each place (`namesakes`, `namesake_members`). Each line
below was changed by hand, on both versions, and noticed by an assertion.

| At | Held by |
|---|---|
| `link.py:99` no module of its own | the written forms of the world |
| `link.py:128` `to is None` | a record class that counts as false (`namesakes`) |
| `link.py:156` the target of a reference | `validating`: equal texts apart, keys alike |

Observation: a link to a record class without a hash has no hash (`TypeError`),
though the class may stand in a registry. K07a and K05 now say it as a known limit.
`never_hashed` takes such a link and such a record through `define`, `Registry`,
`Snapshot` and `Lifecycle`; no call hashes either. `src/` hashes parts only of sets
that were already made of them. `Graph` (K08b, on its own branch, read only) was
probed by hand with such a link: its `links`, `pointing_to`, `inactive` and `==`
don't hash it.

## Crossing with the shared list (DEC-026)

Down: each public operation and rule. Across: the lists of `tests/units/lets_in.py`.
A cell names a function of `test_world_link.py`, or says after "no:" why that type
can't come there.

| Operation or rule | values | states | DocTypes | names, keys | kinds | IDs | none to three |
|---|---|---|---|---|---|---|---|
| `Link(target, written, rule)` | `two_wrong` (wrong second or third) | no: not a state | no: named by key | `crossed_targets`, `target_names` | no: it is a kind | no: takes no ID | no: takes no count |
| `validate`, also in `Nullable` | `crossed_values`, `claimed_ref` | `crossed_values` | `crossed_refs` | `crossed_refs` (both sides) | no: it is a kind | `crossed_refs` | no: one value |
| equality, hash | no: holds no value | no: takes no state | no: takes no DocType | `crossed_targets` (both sides) | `parts` | no: holds no ID | `parts` |
| `value_type`, `written_type`, `to`, `on_delete` | no: takes no value | no: takes no state | no: takes no DocType | `crossed_targets` | no: takes no field kind | no: takes no ID | no: takes no count |
| `link_of`, `may_be_null` | no: takes no value | `crossed_members` | no: takes no DocType | `crossed_members` | `crossed_members` | no: takes no ID | `crossed_counts` |
| declaration says the same `Ref[...]` | no: takes no value | no: takes no state | no: takes no DocType | `declaring` (every written form against every link) | no: takes no field kind | no: takes no ID | no: takes no count |

Asked beside the list: an object whose class claims to be `Ref` (`claimed_ref`).

Replayed on both versions: every entry of the review's `planted.json` for this row
and every blind miss so far. Noticed by an assertion, except the entries the review
marks as controls, which change nothing.

A class of the same name (`namesake` in `fixed.py`) stands at each place that asks
for the exact class (`other_classes`).
