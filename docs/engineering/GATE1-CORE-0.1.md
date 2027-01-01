# Gate 1 for Core 0.1: is a runtime dependency justified?

1 January 2027, for [DEC-054](DECISIONS.md), read beside DEC-055 and DEC-056. It selects no package and changes no rule. Corrected after an independent review, which asked for fairer configurations of the packages. They narrowed the comparison and didn't change the conclusion.

## Conclusion: keep the rule

**Core 0.1 stays without runtime dependencies. DEC-056 is right about that, and I found no need that it missed.**

1. **Nobody has named a need within 0.1 that takes a package.** The standard library and our own code cover the required capabilities, subject to [D-127, D-128](../kernel-plan/DEFECTS.md) and qualification.
2. **No candidate keeps all the hard promises without code of ours around it.** Well configured, each refuses a wrong type and carries strangers' fields. Still missing: refusals as typed values, a refusal of values that can change, and records that are equal whichever way they were extended.
3. **A package could take over mainly the easy part.** The eight built-in kinds and `Nullable` are 450 of our 2,443 non-blank lines (18%). That is size, not saved upkeep.

**The rule is our own choice, not an obligation.** It came with the first, empty package, without a written reason, and no user asked for it. If the need were only "typed, validated records", pydantic would meet it today. Only the stricter contract justifies building.

## Need, contract and options

Somebody describes a record; strangers add fields and kinds; wrong data gets a typed answer; an accepted record never changes ([0.1](../releases/0.1.md)). For engineering: a base that installs alone, without other projects' release dates and security notices.

- **Keep the rule, standard library and own code: recommended.** 0.1 does this.
- **Standard library alone:** too little. A frozen data class accepts a wrong type (T).
- **A narrow wrapper,** pydantic's `TypeAdapter` or pydantic-core under our own contract. It would take over the basic judging of text, numbers, dates, UUIDs and choices. Ours would stay: records and their written types, sources and equality, missing, null and default, the typed refusals, what can't change, the guard around foreign kinds, `Kinds` with its stored settings, `problems`, and our stricter rules. **Since the owner's DEC-055 it is no longer open for Core:** it would do Core's own judging, and a design that needs its package inside Core is refused. **Its benefit is unknown; nothing was built.** Two things count against it: reading pydantic's errors breaks our stricter mypy settings (T), and [version 3 is expected to end pydantic-core as a separate package](https://github.com/pydantic/pydantic/blob/v2.14.4/docs/version-policy.md) (D).
- **Adopt a package's own contract:** another product, without the promises of point 2.

## Evidence

**T** tried, with an output saved outside this repository, **D** documented, **U** unknown. Tried on Python 3.12.15 and 3.13.16 with the same results, with mypy 2.5.0 `--strict` and Pyright 1.1.414 strict: [pydantic 2.14.4](https://pypi.org/project/pydantic/2.14.4/) (19 November 2026), [attrs 26.2.0](https://pypi.org/project/attrs/26.2.0/) (31 December) with [cattrs 26.2.1](https://pypi.org/project/cattrs/26.2.1/) (26 September), [msgspec 0.23.0](https://pypi.org/project/msgspec/0.23.0/) (28 November). "Ours" is the 0.1.0 wheel `6ae96092…`, which still has D-127 and D-128.

| Promise of 0.1 | Ours | pydantic | attrs, cattrs | msgspec |
|---|---|---|---|---|
| Strangers' fields read back with their type, no `Any` written | yes T | yes, nested parts and a short helper T | yes, the same way T | yes, the same way T |
| Two strangers in either order: equal records | yes T | values the same, records unequal: each assembly is a new class, in the same order too. Equal if our code keeps one class per set T | as pydantic T | as pydantic T |
| A foreign kind gives another type, or null | `WrongType` T | strict `BeforeValidator`: refused. `PlainValidator`, `AfterValidator`: in the record. The kind's author chooses T | a validator after the converter: refused; `instance_of(int)` lets `True` in, an exact check doesn't. Without one: in the record T | refused when converting T |
| A foreign kind raises `KeyError` | `WrongType` T | escapes from all three validators; refused with a guard of ours T | attrs: escapes. cattrs: gathered with the other faults T | escapes; refused with a guard of ours T |
| A kit that proves a foreign kind | `problems` T | none in the pages read, U | U | U |
| Refusals as typed values, all at once | yes, six in one answer T | all, in an exception; limits in a dictionary of `Any` that [may change in a minor version](https://github.com/pydantic/pydantic/blob/v2.14.4/docs/version-policy.md) T, D | attrs the first only; cattrs a group of exceptions T | the first only, as text T |
| Missing, null, and a default said or filled in, told apart | yes D | yes, by fault type and `model_fields_set` T | missing and null yes; the default no T | missing and null by text; the default no T |
| A list inside a frozen record | refused when declared T | taken, and changes T, [D](https://github.com/pydantic/pydantic/blob/v2.14.4/docs/concepts/models.md#faux-immutability) | taken, and changes T | taken, and changes T |
| No public way to an invalid record | promised D | `model_copy(update=…)`, `model_construct` T, D | only where a validator is written T | made in code, nothing is judged T |
| A wrong default | refused when declared T | when used, with `validate_default` T | when used T | accepted by direct construction and by conversion, in both probes T |
| Both checkers refuse wrong, missing and unknown values, and a change | yes T | yes, with `frozen=True` in the class line; the mypy plugin with `init_typed` and `init_forbid_extra` finds the same five faults T | yes T | yes T |
| Our own stricter mypy settings | yes T | no. Without the plugin `BaseModel` is refused for its `Any`; with it only `Field(max_length=3)` is, kept in a name T | yes T | yes T |

**45 values, pydantic's strict mode against our kinds.** Only acceptance was compared, not the results or the faults: 8 differed, and ours refused each. Six were blank text, control characters, and subclasses of text and number. Two were moments outside UTC, where the settings weren't equal: pydantic was asked for any time zone.

## The cost of changing and of waiting

- **Spent, and no argument:** 0.1 is built and nearly qualified.
- **Still to pay for a change,** by DP17: new proof of the affected guarantees, here and in later rows that stand on them, and the integrated qualification again. The stored codes and settings must stay. Pydantic brings five packages, one compiled, and its security notices: [four of October 2026](https://github.com/pydantic/pydantic/security/advisories) concern version 2, all repaired. attrs brings only itself, but does little here that the standard library doesn't.
- **Waiting costs little.** Nothing in 0.1 stops a package beside it later. Until then the upkeep is ours, and users miss what follows.

## What the libraries do better

- **JSON, conversion, JSON Schema:** [pydantic](https://github.com/pydantic/pydantic/blob/v2.14.4/docs/concepts/json_schema.md) and [msgspec](https://github.com/jcrist/msgspec/blob/0.23.0/docs/jsonschema.rst) have them (D); 0.1 has none.
- **Speed:** about 8 µs for a record of two fields, against 1 µs with pydantic (T, one machine, a rough measure).
- **Newer Pythons:** all three name 3.14 and 3.15 (D). Ours stops at 3.13, and [3.12 and 3.13 now get security repairs only](https://devguide.python.org/versions/). A package wouldn't lift our limit.

**Their tests worth adapting.** Expected answers come from our papers, and the licence notice goes along:

- [pydantic-core's validators](https://github.com/pydantic/pydantic/tree/v2.14.4/pydantic-core/tests/validators) (MIT): values for decimals, numbers, text, dates, enumerations and null.
- [The typing conformance suite](https://github.com/python/typing/tree/8e4590e7487134ef2bc017906eb4afee26ae3602/conformance/tests) (the Python licence), `dataclasses_transform_*` and `dataclasses_frozen`, and [attrs' `test_mypy.yml`](https://github.com/python-attrs/attrs/blob/26.2.0/tests/test_mypy.yml) (MIT): wrong uses for the checkers.
- [annotated-types' `test_cases`](https://github.com/annotated-types/annotated-types/blob/v0.9.0/annotated_types/test_cases.py) (MIT): good and bad values at each limit.

## Later releases: what deserves a gate 1, and when

Read from the [queue](../kernel-plan/WORK.md), not tried. For 0.2 and 0.3 I found nothing: `graphlib` does order and circles, and module versions are whole numbers by decision.

| Need | Gate 1? | Ask |
|---|---|---|
| 0.5, database and migrations (K09b) | **yes, the first** | before its design. SQLAlchemy and Alembic are named in the [architecture](../kernel-plan/ARCHITECTURE.md) but still need both gates, and so does a driver: [psycopg](https://pypi.org/project/psycopg/3.3.11/) is LGPL-3.0-only, which needs a judgement |
| 0.5, stored values to typed values and back (K09a) | **yes**, against `json` | with its design, before the first code; a package could only stand in a separate adapter |
| 0.4, real sign-in tokens | **yes**: we shouldn't write signature checks | before a host's first real adapter; K11a needs none |
| 0.6, events to a real broker (K18c) | yes, per broker | with the first real receiver |
| 0.6, one fixed form of a request (K16c) | only if other programs must compute it | with its design |
| 0.7, signed cursors (K14a) | no, `hmac` does it | |
| After 1.0, input from web and files | **yes**: conversion is pydantic's strength | when that adapter is opened |

## What would reopen this for 0.1

Only an explicit decision of the owner changes the rule (DEC-055). What would be a reason to ask for one:

Any one, shown and not supposed: a named user's need that a package meets and 0.1 can't; a required speed that ours misses; repeated faults in our built-in kinds that a package doesn't have; a candidate that keeps every promise of point 2 through its public interface.

**Unknown:** what users want, as there are none yet; our yearly upkeep against a package's, and so the wrapper's benefit; whether a wrapped package passes our whole test set, which wasn't run; what Python 3.14 costs us; every U above.
