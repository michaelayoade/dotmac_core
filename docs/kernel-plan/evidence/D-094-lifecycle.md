# D-094, `lifecycle.py` (K15a): the small world against planted faults

The world is in the paper of K15a; the test is `tests/units/test_world_lifecycle.py`. It runs
in 0.1 to 0.6 seconds, by the load of the machine. Each fault was planted alone in a copy of `src/`, and only the
world was run. A fault counts as noticed when the test fails by an assertion in its
call. Without a fault it passes. Python 3.12.15 and 3.13.16 gave the same result.

The expected answer is never made with a class or function of the program: an answer is
taken apart into its class, each value with its type, and objects by `is`.

| Kind | Planted | Noticed |
|---|---:|---:|
| Named in the review of `193c1cf` | 2 | 2 |
| Named in the first review | 2 | 2 |
| Named in the review of `0c62230` | 4 | 4 |
| One item of several | 7 | 7 |
| Kept from a call before | 3 | 3 |
| Remembered (second round) | 4 | 4 |
| Handed to a constructor | 7 | 7 |
| Combined kinds | 8 | 8 |
| A single rule | 5 | 5 |

## Each planted fault

To repeat one: in `src/dotmac_core/lifecycle.py` as it stands, replace the first text by the
second at the line given (further changes of the same fault follow after `;`, and
"appended" goes to the end of the file). Line breaks are written as spaces; keep the
indentation of the file. All 42 were noticed. Those of the review of
`193c1cf` were planted on the world as it is now; the others before the assertions that
review asked for were added, none of which takes one away.

| At | Fault | Change |
|---|---|---|
| `lifecycle.py:150` | a code leaves twice only from the start | `if way in left:` -> `if way in left and move.before is start:` |
| `lifecycle.py:107` | the shown needs cut to the first | in `Move.__repr__`: `needs {self.needs}` -> `needs {self.needs[:1]}` |
| `lifecycle.py:213` | a move to itself needs nothing | `if missing:` -> `if missing and move.before is not move.after:` |
| `lifecycle.py:212` | only the first need is asked | `for need in move.needs if need not in said` -> `for need in move.needs[:1] if need not in said` |
| `lifecycle.py:212` | the middle need is not asked | `for need in move.needs if need not in said` -> `for need in move.needs[::2] if need not in said` |
| `lifecycle.py:214` | only the last missing is named | `Blocked(missing),` -> `Blocked(missing[-1:]),` |
| `lifecycle.py:141` | the first and last move only are judged | `for move in moves:` -> `for move in moves[::2]:` |
| `lifecycle.py:119` | the middle need of a move made is not judged | `for need in move.needs:` -> `for need in move.needs[::2]:` |
| `lifecycle.py:122` | a need twice only at the start | `if move.needs.count(need) > 1:` -> `if move.needs[:2].count(need) > 1:` |
| `lifecycle.py:188` | only the first move is asked for a Move | `not all(type(move) is Move for move in moves)` -> `not all(type(move) is Move for move in moves[:1])` |
| `lifecycle.py:209` | needs met once stay met | `said = {text for text in texts if type(text) is str}` -> `said = _SAID said.update(text for text in texts if type(text) is str)`; inserted `_SAID: set = set()` |
| `lifecycle.py:202` | the first answer for code and state is kept | inserted `key = (str(code), str(now)) if key not in _KEPT: _KEPT[key] = _ask(self, code, now, met) return _KEPT[key] def ask( self, code: object, now: object, met: frozenset[str] = frozenset() ) -> Accepted[E] \| Rejected[MoveFault]:`; inserted `_KEPT: dict = {} def _ask(life, code, now, met): return life.ask(code, now, met)` |
| `lifecycle.py:140` | the states left are kept between lifecycles | `left: list[tuple[str, int]] = []` -> `left = _LEFT`; inserted `_LEFT: list = []` |
| `lifecycle.py:150` | a code leaves once only for another end | `if way in left:` -> `if way in left and move.after is not move.before:` |
| `lifecycle.py:150` | a code leaves once only next to each other | `if way in left:` -> `if left[-1:] == [way]:` |
| `lifecycle.py:149` | a code leads once overall | `way = (move.code, id(move.before))` -> `way = (move.code, 0)` |
| `lifecycle.py:144` | only the end before is judged | `ends: tuple[object, ...] = (move.before, move.after)` -> `ends: tuple[object, ...] = (move.before,)` |
| `lifecycle.py:144` | only the end after is judged | `ends: tuple[object, ...] = (move.before, move.after)` -> `ends: tuple[object, ...] = (move.after,)` |
| `lifecycle.py:205` | not from here before unknown move | `if not named: return Rejected((UnknownMove(),))` -> `` |
| `lifecycle.py:211` | a move from the end is taken | `if move.before is now:` -> `if now in (move.before, move.after):` |
| `lifecycle.py:215` | a move to itself stays unmoved by name | `return Accepted(move.after)` -> `return Accepted(self.start if move.after is move.before else move.after)` |
| `lifecycle.py:182` | the start is any state | `if default is MISSING or default is not start:` -> `if default is MISSING:` |
| `lifecycle.py:131` | a nullable choice is a state | `if own and type(member.field) is ChoiceField:` -> `if own:` |
| `lifecycle.py:130` | the state is the first choice field | `own = not member.source and held.get(member.name) is state` -> `own = not member.source` |
| `lifecycle.py:93` | moves compare no needs | `(self.code, self.needs) == (other.code, other.needs)` -> `self.code == other.code` |
| `lifecycle.py:224` | lifecycles compare only the first move | `and self.moves == other.moves` -> `and self.moves[:1] == other.moves[:1]` |
| `lifecycle.py:214` | the missing needs sorted | `Blocked(missing),` -> `Blocked(tuple(sorted(missing))),` |
| `lifecycle.py:48` | Blocked sorts its needs | inserted `def __post_init__(self): object.__setattr__(self, "needs", tuple(sorted(self.needs)))` |
| `lifecycle.py:48` | Blocked keeps the first need only | inserted `def __post_init__(self): object.__setattr__(self, "needs", self.needs[:1])` |
| `lifecycle.py:205` | the middle of three moves of a code is skipped | inserted `if len(named) == 3: named = named[::2]` |
| `lifecycle.py:198` | met left out satisfies z | `met: frozenset[str] = frozenset()` -> `met: frozenset[str] = frozenset({"z"})` |
| `lifecycle.py:214` | Blocked gets a list | `Blocked(missing),` -> `Blocked(list(missing)),` |
| `lifecycle.py:214` | Blocked gets subclasses of str | `Blocked(missing),` -> `Blocked(tuple(type("K", (str,), {})(n) for n in missing)),` |
| `lifecycle.py:214` | Blocked gets all needs | `Blocked(missing),` -> `Blocked(move.needs),` |
| `lifecycle.py:206` | Rejected gets UnknownMove twice | `return Rejected((UnknownMove(),))` -> `return Rejected((UnknownMove(),) * 2)` |
| `lifecycle.py:215` | Accepted gets the name of the state | `return Accepted(move.after)` -> `return Accepted(move.after.value if move.after is State_C(move) else move.after)`; appended: def State_C(move): return list(type(move.after))[-1] |
| `lifecycle.py:82` | the move keeps a subclass of str as code | `object.__setattr__(self, "code", code)` -> `object.__setattr__(self, "code", type("K", (str,), {})(code) if type(code) is str else code)` |
| `lifecycle.py:195` | the lifecycle keeps the moves backwards | `object.__setattr__(self, "moves", moves)` -> `object.__setattr__(self, "moves", moves[::-1])` |
| `lifecycle.py:202` | met of the call before is used when left out | inserted `if not met: met = _M[-1] _M.append(met)`; appended: _M = [frozenset()] |
| `lifecycle.py:215` | the answer is kept by code and state, not by lifecycle | `return Accepted(move.after)` -> `return _Q.setdefault((code, now), Accepted(move.after))`; appended: _Q = {} |
| `lifecycle.py:193` | the state name is kept by DocType key | `object.__setattr__(self, "state", name)` -> `object.__setattr__(self, "state", _S.setdefault((doctype.key, start), name))`; appended: _S = {} |
| `lifecycle.py:205` | a code once used is looked for in the first lifecycle's moves | inserted `named = _C.setdefault((code, len(self.moves)), named)`; appended: _C = {} |

Outside the world: a class built on `Lifecycle`.

## Third round: repeated refusals, names alike, one part different

Planted against the tests as they are now, on Python 3.12.15 and 3.13.16, with the same
result. The tests named are those that failed by an assertion. All 29 were noticed.

| Question | Fault | At | Test that fails |
|---|---|---|---|
| The same refused call twice running, and after a good one | the start is kept before its default is checked | `lifecycle.py:182` | `test_the_world_of_lifecycles` |
| The same refused call twice running, and after a good one | the state is kept by hash before it is checked (E) | `lifecycle.py:182` | `test_the_world_of_lifecycles` |
| The same refused call twice running, and after a good one | a wrong state field is refused once | `lifecycle.py:134` | `test_the_world_of_lifecycles` |
| The same refused call twice running, and after a good one | wrong moves are taken the second time | `lifecycle.py:191` | `test_the_world_of_lifecycles` |
| The same refused call twice running, and after a good one | a wrong move by itself is refused once | `lifecycle.py:86` | `test_the_world_of_lifecycles` |
| The same refused call twice running, and after a good one | a blocked move is allowed the second time | `lifecycle.py:213` | `test_the_world_of_lifecycles` |
| The same refused call twice running, and after a good one | what is no lifecycle is refused once | `lifecycle.py:242` | `test_the_world_of_lifecycles` |
| Names that begin alike | a code that begins like the one asked | `lifecycle.py:204` | `test_the_world_of_lifecycles` |
| Names that begin alike | a code that the one asked begins with | `lifecycle.py:204` | `test_the_world_of_lifecycles` |
| Names that begin alike | a need met by a name that begins like it | `lifecycle.py:212` | `test_the_world_of_lifecycles` |
| Names that begin alike | a need met by a name it begins with | `lifecycle.py:212` | `test_the_world_of_lifecycles` |
| Names that begin alike | a need twice by its beginning | `lifecycle.py:122` | `test_the_world_of_lifecycles` |
| Names that begin alike | a need twice by one it begins with | `lifecycle.py:122` | `test_the_world_of_lifecycles` |
| Names that begin alike | a code leaves twice by its beginning | `lifecycle.py:150` | `test_the_world_of_lifecycles` |
| Names that begin alike | a code leaves twice by one it begins with | `lifecycle.py:150` | `test_the_world_of_lifecycles` |
| Names that begin alike | the state field found by a name that begins like it | `lifecycle.py:130` | `test_the_world_of_lifecycles` |
| Names that begin alike | the state field found by a name it begins with | `lifecycle.py:130` | `test_the_world_of_lifecycles` |
| Names that begin alike | moves equal by the beginning of the code | `lifecycle.py:93` | `test_the_world_of_lifecycles` |
| Names that begin alike | lifecycles equal by the beginning of the state's name | `lifecycle.py:223` | `test_the_world_of_lifecycles` |
| One part different | Blocked: needs left out | `lifecycle.py:46` | `test_the_world_of_lifecycles` |
| One part different | Move: code left out | `lifecycle.py:93` | `test_the_world_of_lifecycles` |
| One part different | Move: needs left out | `lifecycle.py:93` | `test_the_world_of_lifecycles` |
| One part different | Move: state before left out | `lifecycle.py:94` | `test_the_world_of_lifecycles` |
| One part different | Move: state after left out | `lifecycle.py:95` | `test_the_world_of_lifecycles` |
| One part different | Lifecycle: DocType left out | `lifecycle.py:223` | `test_the_world_of_lifecycles` |
| One part different | Lifecycle: state left out | `lifecycle.py:223` | `test_the_world_of_lifecycles` |
| One part different | Lifecycle: moves left out | `lifecycle.py:224` | `test_the_world_of_lifecycles` |
| One part different | NoLifecycle: DocType left out | `lifecycle.py:254` | `test_the_world_of_lifecycles` |
| Names that begin alike | moves equal by the beginning of a need | `lifecycle.py:93` | `test_the_world_of_lifecycles` |

### Every line that compares or looks up a text

| Line | What is compared | Loosened by | Test that fails |
|---|---|---|---|
| `lifecycle.py:93` | code and needs of two moves | moves equal by the beginning of the code; moves equal by the beginning of a need | `test_the_world_of_lifecycles` |
| `lifecycle.py:122` | a need is there once | a need twice by its beginning; a need twice by one it begins with | `test_the_world_of_lifecycles` |
| `lifecycle.py:130` | the state field, by its name | the state field found by a name that begins like it; the state field found by a name it begins with | `test_the_world_of_lifecycles` |
| `lifecycle.py:150` | a code leaves a state once | a code leaves twice by its beginning; a code leaves twice by one it begins with | `test_the_world_of_lifecycles` |
| `lifecycle.py:204` | the code of a move in `after` | a code that begins like the one asked; a code that the one asked begins with | `test_the_world_of_lifecycles` |
| `lifecycle.py:212` | a need among the names said to be met | a need met by a name that begins like it; a need met by a name it begins with | `test_the_world_of_lifecycles` |
| `lifecycle.py:223` | the state name of two lifecycles | lifecycles equal by the beginning of the state's name | `test_the_world_of_lifecycles` |

## Closing check

Replayed after its cases were added, on both versions, each noticed by an assertion:
needs and codes without regard to case; needs up to the underscore; needs compared as
sets.

## Two parts wrong at once, and values that are only equal

Planted alone on both versions; each noticed by an assertion of the world.

| At | Fault |
|---|---|
| `lifecycle.py:179` | the state looked up before the DocType |
| `lifecycle.py:180` | the moves judged before the start |
| `lifecycle.py:146` | states compared with `==` |
| `lifecycle.py:146` | only the end before compared with `==` |
| `lifecycle.py:146` | only the end after compared with `==` |
| `lifecycle.py:146` | the ends looked for with `in` |
| `lifecycle.py:182` | the start only equal to the default |
| `lifecycle.py:202` | `now` looked for with `in` |
| `lifecycle.py:211` | a move from a state that is only equal |

## Second blind sample: the hash, the order of judging, what is a state

Planted alone on both versions; each noticed by an assertion of the world: one or
both states put into a move's hash; a need's double judged with or before the
names; the states, or `now`, read by iteration instead of from `__members__`.

## Classes compared by name, and comparisons the tool doesn't read

A namesake stands at each place (`namesakes`). Each line below was changed by
hand, on both versions, and noticed by an assertion. The hand-written equality
of `Move` and `Lifecycle` is held by `parts`, `comparing`, `odd_states` and
`namesakes`.

| At | Held by |
|---|---|
| `lifecycle.py:62` the name of a state | equal choices shown apart (`only_equal`) |
| `lifecycle.py:94`, `95` states of a move | moves over equal choices (`only_equal`) |
| `lifecycle.py:130` the state field | a value equal to everything (`only_equal`) |
| `lifecycle.py:146`, `182`, `202` | `equal_values` |
| `lifecycle.py:204` the code | a code made anew (`only_equal`), codes alike (`alike`) |
| `lifecycle.py:211` the state a move leaves | `equal_members` |
| `lifecycle.py:212` a need that is said | a need made anew (`only_equal`), needs alike (`alike`) |

K15a now says that the order of the moves counts (`move_order`): the moves taken
as a set or a frozen set in the equality is noticed by an assertion.

## Crossing with the shared list (DEC-026)

Down: each public operation and rule. Across: the lists of `tests/units/lets_in.py`.
A cell names a function of `test_world_lifecycle.py`, or says after "no:" why that type
can't come there.

| Operation or rule | values | states | DocTypes | names, keys | kinds | IDs | none to three |
|---|---|---|---|---|---|---|---|
| `Lifecycle(doctype, ...)` | `crossed_values` | no: not a state | `crossed_forms` | `crossed_forms` | no: takes no field kind | no: takes no ID | no: one DocType |
| the state is a choice of the record's own | `crossed_values` | `crossed_states` | `crossed_forms` | `crossed_forms`, `own_and_added` | `crossed_kinds` | no: takes no ID | `own_and_added` |
| the start is the default | `crossed_wrong_states` | `crossed_wrong_states` | no: takes no DocType | no: takes no name | no: takes no field kind | no: takes no ID | no: takes no count |
| `Move(...)`, names and needs | `crossed_values` | `claiming`: judged later | no: takes no DocType | `crossed_names` | no: takes no field kind | no: takes no ID | `crossed_names` |
| both ends are states | `crossed_wrong_states` | `crossed_wrong_states` | no: takes no DocType | no: takes no name | no: takes no field kind | no: takes no ID | no: takes no count |
| a code leaves a state once | no: takes no value | `crossed_wrong_states` | no: takes no DocType | `alike` | no: takes no field kind | no: takes no ID | `crossed_wrong_states` |
| `after` | `crossed_states`, `crossed_values` | `crossed_states` | `made_apart` | `crossed_names` | no: takes no field kind | no: takes no ID | `crossed_names` |
| equality, hash | no: holds no value | `crossed_states`, `equal_values` | `crossed_forms` | `crossed_forms` | no: takes no field kind | no: takes no ID | `move_order`, `parts` |
| `repr` | `claiming` | `crossed_states` | no: shows the key | `crossed_forms` | no: takes no field kind | no: takes no ID | `crossed_states`, `showing` |
| `NoLifecycle` | `crossed_values` | no: takes no state | `crossed_forms` | `parts` | no: takes no field kind | no: takes no ID | no: takes no count |

Asked beside the list: an enumeration of four states, for one code from four of
them (`crossed_names`).

Replayed on both versions: every entry of the review's `planted.json` for this row
and every blind miss so far. Noticed by an assertion, except the entries the review
marks as controls, which change nothing.

A class of the same name (`namesake` in `fixed.py`) stands at each place that asks
for the exact class (`other_classes`).

Of the entries that no test noticed, one breaks the paper (a state known by which it
is) and is now held by `own_names`. Two are left out, as the coordinator judged them:
the needs that are answered may be the move's own tuple or an equal one, and no paper
promises which; a move equal to itself without comparing its parts shows only after the
module is reloaded or in a subclass of a final class, and no paper promises that either.
In `planted.json` the two are L6 (the needs) and L12 (the move equal to itself).

## The builders' own faults planted again

The tests had been rewritten since the faults above were planted. All 42 of the first table and all 29 of the third
round, written again against the source as it stands, and two on the order in which a move's code is judged (after the
needs' names; after the needs are counted), were planted on `20bed8c`, on Python 3.12.15 and 3.13.16. All 73 were
noticed by an assertion of the row's own tests, on both. All still fit the source. The 29 had been written down as
descriptions only, so their exact text is new.

## D-130: a kind that fails was not asked about

`test_nothing_is_asked_of_a_kind_to_find_the_state` relied on a kind that raises, and `judge` takes that as an answer
since the repair of D-104. The kind now notes what it is asked. The first repair covered only finding the state, and
only `validate`: an independent reviewer planted 18 more questions, and 12 were not noticed.
`test_no_kind_is_asked_anything` now notes `validate`, `value_type`, `written_type` and `basic`, and goes through a
lifecycle that is made, the refusals of state, start and moves, the five answers of `after`, `==`, `hash`, `repr` and
`NoLifecycle`. Each fault below is noticed by `Counting.asked == []`, on Python 3.12.15 and 3.13.16.

| At | Fault | Inserted | Noticed at `7285104` |
|---|---|---|---|
| `_field_of`, before `own = ...` | every field's default is judged | `member.validate(member.default)` | yes |
| `_field_of`, before `own = ...` | every kind is asked about null | `judge(member.field, None)`, with `judge` imported | yes |
| `_field_of`, before `own = ...` | every kind is asked to accept null | `member.field.accepts(None)` | yes |
| `_field_of`, after `own = ...` | only a field that is not the state is asked | `if not own: member.field.accepts(None)` | yes |
| `_field_of`, before `own = ...` | a property is read while the state is looked for (three faults) | `member.field.value_type`, `.written_type`, `.basic` | no |
| the constructor, after `check_doctype` | each field's type is read | `value_type` of each field | no |
| `after`, after `_check_life` | each field's type is read | `value_type` of each field | no |
| the start is refused | the kinds are asked | `validate(None)` of each field | no |
| the moves are no tuple | the kinds are asked | `validate(None)` of each field | no |
| `after`, at each refusal (four faults) | the kinds are asked | `validate(None)` of each field | no |
| `NoLifecycle` | the kinds are asked | `validate(None)` of each field | no |
| the constructor, after `moves` is set | every default is judged once the lifecycle is made | `validate(one.default)` of each field of `doctype` | yes |
| `_field_of`, when no state is found | every default is judged | `validate(one.default)` of each field of `doctype` | yes |
| `after`, after `_check_life` | every default is judged at each question | `validate(one.default)` of each field of `self.doctype` | yes |
| `Lifecycle.__eq__` | every default is judged when two are compared | `validate(one.default)` of each field of `self.doctype` | yes |
| `Lifecycle.__hash__` | every default is judged for the hash | `validate(one.default)` of each field of `self.doctype` | yes |
| `Lifecycle.__repr__` | every default is judged for the text | `validate(one.default)` of each field of `self.doctype` | yes |

The last six are the reviewer's. At `7285104` the one at "no state is found" was noticed by `Unasked.noted == []`, the
other five by `Counting.asked == []`.

## The text of a code that leaves twice

The reviewer's two faults from the outside test of the repair of D-124, both noticed by the row's own tests:
`_named(start)` for `_named(move.before)` in the message, and "both to" naming the first two different targets of all
such moves instead of the targets of the first two moves.
