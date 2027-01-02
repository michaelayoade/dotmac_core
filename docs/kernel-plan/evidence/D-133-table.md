# D-133: expected answers, written before the repair

*Written before the repair of D-133 and D-134, by somebody independent of the builder, and kept here word for word. The
choices marked A to D were decided afterwards by [DEC-067](../../engineering/DECISIONS.md), each as recommended.*

Independent QA, 2 January 2027. Program: `233ab89`. Papers: `a958251` (K04, K05, K05.1a, 0.1.md, `release/README.md`, TRUST.md, DEC-053), equal to `233ab89` in every sentence used here.
"Expected" comes from the papers. Where they leave something open, it says **[A]**, **[B]**, **[C]** or **[D]**: a decision of the coordinator, with my recommendation filled in. "Today" is measured on 3.12.15 and 3.13.16; they differ in one row only (marked).
W = `Rejected((WrongType(),))`, and nothing else. Record of the examples: `name`, needed text; `note`, text or null, default null. Every row holds for `schema_of(Ex).validate(x)` and `record_from(Ex, x)` alike, with the same answer (K05: "by the same code, with the same faults").

## The sentences

- S1 TRUST.md 1: "always a typed answer, never an exception, and never a wrong value let through".
- S2 K04: "`given` is copied once into a dictionary of our own, and only that is judged; what a mapping of the host raises while it is copied stays the host's."
- S3 K04: "no mapping, or a key that is no text" gives "`WrongType()`, and nothing else".
- S4 K05: `record_from`: "no exception but what a mapping of yours raises".
- S5 start page: "A mapping is read by `[name]`, once; what it raises is its own."
- S6 K05: `Example(...)` raises "`RecordError`, with everything wrong in `.errors`".
- S7 start page: "`UnknownField` and `UnknownKind` repeat the given name".

## 1. Who raises: the line, step by step

**Reading:** the exception of S2, S4 and S5 is narrow. It covers only the mapping's own code, and only once it is known to be a mapping: its `__iter__`, its iterator's `__next__`, its `__getitem__`. All else is a step of ours, also where it runs code of the host (a class, a key). What a step of ours raises is never the mapping's.

| Step | Whose | Expected if it raises an `Exception` | Today |
|---|---|---|---|
| is it a mapping? `__class__` that raises (any `Exception`), gone, or is no class; a metaclass without a hash | ours: no mapping is established yet | W | the exception comes out |
| the same, raising `KeyboardInterrupt` or another that is no `Exception` | nobody's | goes through (as K05.1a says of kinds) | goes through |
| `iter(given)` | the mapping's | comes out, the very same object | same |
| each next key | the mapping's | comes out, the very same object, also after good keys | same |
| is the key a text? | ours, judged by its class, can't raise | W if not; its `__class__`, hash, `==` and text aren't asked | W, if it can be hashed |
| `given[name]` | the mapping's | comes out, the very same object | same |
| putting the name in our dictionary; looking a field up in it; looking for unknown names | ours | never raises | `TypeError`, or what the key's hash or `==` raises |
| building the message of `RecordError` from a name | ours | never raises | what the name's `__str__`/`__format__` raises |

## 2. Keys

| # | Given (a mapping that is no dictionary, unless said) | Expected | Today |
|---|---|---|---|
| K1 | only `["a"]`; also a set, a dictionary, a `bytearray` | W | `TypeError` |
| K2 | `"name"` then `["a"]`; and the other order | W, both | `TypeError`, both |
| K3 | an unknown text beside `["a"]` or `1`, both orders | W, no `UnknownField` beside it | `TypeError`; W for `1` |
| K4 | `1` and `True` (equal, no text) | W | W |
| K5 | a key that is a dead proxy; a living proxy of a text of the host | W: neither is a text by its class | `TypeError` |
| K6 | a key whose `__class__` raises; one that says it is `str` | W | W |
| K7 | `["a"]` or `1`, and `[name]` raises for it | **[B]** W: nobody needs its value | the mapping's exception |
| K8 | text of a class of the host, its hash and `==` those of `str`: `Name("name")` | accepted as `name` | same |
| K9 | text without a hash (`__hash__ = None`), `"name"` | **[A]** accepted as `name` | `TypeError` |
| K10 | the same, `"zz"` beside a good `name` | **[A]** `UnknownField("zz")` | `TypeError` |
| K11 | text whose `__hash__` raises, `"name"` / `"zz"` | **[A]** as K9 / K10 | the key's exception |
| K12 | text whose `==` raises, hash of `str`, `"name"`, **also in a plain dictionary** | **[A]** accepted as `name` | the key's exception, later: at the lookup |
| K13 | the same, `"zz"` | `UnknownField("zz")` | same |
| K14 | text that says it equals nothing, or has another hash, `"name"` | **[A]** accepted as `name` | `name` is missing and `UnknownField("name")`: one answer contradicts the other |
| K15 | text that equals in any case, `"NAME"` | **[A]** `name` is missing, and `UnknownField("NAME")` | accepted as `name` |
| K16 | the mapping gives `"name"` twice, `a` then `b` | the last, `b`, as in any dictionary | `b` |
| K17 | a text without a hash and a plain one with the same letters | **[A]** as K16: the last | `TypeError` |
| K18 | `Example(**{name: 1})`, name unknown, of a class whose `__str__`/`__format__` raises | S6: `RecordError` "Ex: ... zz UnknownField" | the name's exception |

**How often (S2, S5):** the mapping is walked once. `[name]` is asked at most once for each key it gives, in its order, with the key as given (not our copy of it). Where any key is no text **[B]** `[name]` is asked for none. Its `len`, `keys`, `items`, `get`, `in` and `bool` are never asked: a mapping whose `len` raises is accepted today and has to stay so. (`list(given)`, `tuple(given)` and `sorted(given)` ask `len`.)

## 3. What is given

| # | Given | Expected | Today |
|---|---|---|---|
| G1 | dead proxy, of a dictionary or of anything else | W | `ReferenceError` |
| G2 | living proxy of a dictionary, or of a mapping of the host | judged as that mapping | same |
| G3 | living proxy of something else; a `weakref.ref` | W | W |
| G4 | object whose `__class__` raises `RuntimeError` | W | `RuntimeError` |
| G5 | the same with `AttributeError` | W | **3.12: `AttributeError`; 3.13: W** |
| G6 | `__class__` gives `5` | W | `TypeError` |
| G7 | an honest object whose class has a metaclass with `==` and so no hash, or whose hash raises | W | `TypeError`, or the metaclass's exception |
| G8 | a `dict` subclass of such a metaclass, or whose `__class__` raises | W: Python can't say that it is a mapping. A refusal too many, typed, no wrong value in (or decide otherwise) | the exception |
| G9 | a `dict` whose `__class__` says `int` | judged as a dictionary | same |
| G10 | object whose `__class__` says `dict`; one whose class says it equals `dict`, with its hash; a class registered with `Mapping` that can't be walked | none promised: "a class that lies about itself" (TRUST.md 4) | `TypeError` "not iterable" |
| G11 | a `dict` subclass with `__iter__ = None`, or an `__iter__` that gives `5` | comes out: the mapping's own | `TypeError` |
| G12 | None, list, pairs, text, number, set, a class | W | W |

### The mapping's own errors pass (S2): same object, no cause or context added

| # | Case | Expected, today the same |
|---|---|---|
| E1 | `[name]` raises `KeyError`, `TypeError`, `ReferenceError`, `RecursionError`, `StopIteration`, `DefinitionError`, `KeyboardInterrupt` | that one (not W; and `StopIteration` not turned into `RuntimeError`) |
| E2 | `__iter__` raises each of these | that one (today tried with `RuntimeError` and `KeyError`; the rest follows from the code) |
| E3 | the iterator raises after a good key | that one |
| E4 | the iterator raises after a key that is no text | **[B]** that one: the walk ends first, then the keys are judged |
| E5 | a dictionary that grows while `[name]` is asked | open and unimportant: today `RuntimeError` of the dictionary; accepted is as good |

### The other ways in

26 odd values, such as dead and living proxies, objects that raise whatever is asked, classes with odd metaclasses, texts without a hash, surrogates, `Decimal("sNaN")`, a zone that raises, a number of 5001 digits, were given to each.

| Way | Expected | Today |
|---|---|---|
| each field's `validate` and `accepts`, all eight kinds, bare and in `Nullable` | a typed answer | as expected, but for U1 |
| `Member.validate`, `Schema.validate` with the value under a right name | a typed answer | as expected |
| `Member(default=...)` | `DefinitionError` | as expected |
| `Kinds.build`, `ReadyKind.build`, `KindWithSettings.build`: code, settings, `null`, each setting, a `make` that gives it | a `KindFault`, or `DefinitionError` where `make` gives no field | as expected: exact classes are asked first |
| `read_by(name, kind)` with each as kind | `TypeError`; null gives `None` | as expected |
| `read(name, kind)` with each as kind | `TypeError` | as expected, but an object that raises on `__args__` lets that out: a program's argument, not data |
| `part_of(record, source, ...)` with each as source | `DefinitionError` | as expected |
| a data class as value (kind from outside) with each inside, also deeper | W for its field, or accepted | as expected, but for U1 |
| a fault that is each of them, from a kind | a typed answer | as expected |

U1: `UUID.__new__(UUID)`, a UUID that never got its number: `AttributeError` from `UuidField().validate`, and from `record_from` where it stands inside a data class. Category 4, "names with underscores of Python". No repair.

The name given to `values.of`, `read`, `Schema.part`, and the record, class or schema given to `values_of`, `record_from`, `part_of`, are the program's own arguments: no paper promises a typed answer. (That both type checkers refuse them is inferred, not run.)

### Our own steps on something from outside, in the 19 modules

| Step | Where | Can it raise today? |
|---|---|---|
| `isinstance(x, Mapping)` | `schema._is_mapping` | **yes**, G1, G4 to G8. The only question to an abstract class in 0.1 |
| hash | `schema._copied`, twice | **yes**, K1 to K5, K9 to K11 |
| `==` of a key | `said.get(...)`, `name not in known` | **yes**, K12 |
| text of a name | `schema._told`, for `RecordError` | **yes**, K18 |
| `isinstance(other, Record)` | `Record.__eq__` | with a dead proxy, as every data class of Python does. No finding |
| `isinstance(value, type)` in `is_dataclass` | `same.is_data`, for `conformance` | **yes**, P1 |
| `==` of an author's fault | `conformance.problems` | **yes**, P2 |
| `len` and walking | only on exact tuples, texts, numbers, and our own copy | no |
| sorting | nowhere | – |
| `in` | on our own sets with our own names, but for `name not in known` | see `==` |
| `type(x) is`, `issubclass(type(x), ...)`, `derives` | everywhere else | no |

**[D]** P1: `problems(kind, good=(Box(dead proxy),), ...)` gives `ReferenceError`; with an object whose `__class__` raises, that one. With a list inside it says "good value 1: can change". Expected by K05.1c ("gives every rule that a kind breaks"): a line, no exception.
P2: a kind whose fault raises on `==`: `problems` lets it out. Expected: a line.
Both are an author's test tool, not outside data. P3; no wrong value, loud.

## 4. The three tests in doubt: all three doubts are right

Tried by planting the mistake in a copy; the whole of `tests/units` (4934) passes each time.

| Doubt | Passes unnoticed today | Case that holds it |
|---|---|---|
| read once | walking again, or asking `[name]` again, where a key is no text; `len` asked. `a_mapping_is_looked_at_once` and `what_is_given_is_looked_at_once` only use `record_from` and texts | R1: a mapping that notes `iter`, `len` and each `[name]`. For `Schema.validate` and `record_from` apart: `{"name","note","extra"}` notes `[iter, name, note, extra]`; `{"name", 1, "extra"}` and the other orders note `[iter]` only **[B]**; with `["a"]` the same |
| errors pass | `KeyError`, `TypeError` or `ReferenceError` of the mapping turned into W: only `RuntimeError` is tested. The repair of D-133 will be near exactly these | R2: E1 and E2, both ways in, `got is raised`, `__context__` and `__cause__` are `None` |
| `from __future__ import annotations` | no test has a **wrong** type written as text, nor the real import | R3: a source with the import, compiled and run. `a: Declared[int] = field(TextField(max_length=3))`: the class is made, `"x"` accepted, `1` is `Refused("a", (WrongType(),))`, `value_type` is `str`. The same source without the import: `DefinitionError` "a: must have its type written as Declared[str]". With the import and `a: int`, `a: Declared`, `a: Undeclared[int]`: that same error |
| beside them | a living proxy no longer taken for a mapping | R4: G2 |

## 5. What must not change

- `WrongType` stands alone. No new fault type, no new public name (0.1.md: "no promised fault type ... gets anything new").
- Order: fields in the order of the schema, then unknown names in the order of the mapping. The missing, null, default and `given` table of K04.
- `UnknownField.name` equals the given name (S7). Under [A] it is a plain `str`, as its type says; today it is the host's object.
- Words: "Ex: WrongType", "Ex: name IsMissing, zz UnknownField", and every `DefinitionError`.
- K04's `dict`, `OrderedDict`, `UserDict`, `MappingProxyType`, `ConfigParser`, an empty `WeakKeyDictionary`, a dictionary with its own `[name]` (`LastOfEach`), `NotAsked`.
- `Kinds.build` takes only an exact dictionary with exact texts. `Name("max_length")` there stays `WrongSetting("settings", ...)`.
- `KeyboardInterrupt`, `SystemExit` and `GeneratorExit` go through at every step.
- The schema of another record is a `DefinitionError` before `given` is looked at.

## The decisions

**[A] A text of the host's own class is judged by its letters alone; its hash, `==` and text are never asked.** From the papers: it is a text (by its class, as everywhere), so W for it would contradict S3; and S2 says "a dictionary of our own, and only that is judged". It takes K9 to K12, K14, K17 and K18 away by construction. (CP02, CP05, DP13, DP03)
  *Price:* K15 turns from accepted to refused. No page promises it.
  *Other reading:* W wherever its own hash or `==` fails (K9 to K12, K17), all else as today. Then the lookups have to be guarded too, K14 stays contradictory, and K18 needs a repair of its own.
**[B] First all keys, then the values.** The answer then doesn't depend on the order of the keys, and S1 wins wherever a key is no text. (DP13, CP05) *Other reading:* as today, each value with its key; then K7 and a raising `[name]` before a wrong key give the mapping's exception.
**[C] G8:** W, not a second way to ask. (DP03, DP19)
**[D] P1 and P2:** a defect of their own in K05.1c, P3, outside A2, unless the new wheel should bring it. (DP18)

*Can they be met together?* Tried in a copy with [A], [B], [C]: the rows of 2 and 3 as expected on both versions (K18 on 3.12 only), P1 and P2 left alone, and `tests/units` stays green, 4934 on 3.12 and 4940 on 3.13. The copy is gone; how it was written isn't said here, so that the builder isn't led.

*Mistakes a repair could make, each with the row that notices it:* catching around the walk or `[name]` (E1, E2); catching only `TypeError` and `ReferenceError` (G4, K11, K12); asking `type(given)` instead (G2); catching more than `Exception` (1, second row); hashing before judging (K1); guarding the copy and not the lookup (K12); a generator around `[name]` (E1, `StopIteration`); `list(given)` (R1, `len`).
