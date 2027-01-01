# D-127 and D-128: what must hold, written before the code

Evidence of [K05.1a](K05.1a.md). The independent table, kept as its author wrote it before
the code: "today" and the line of a test name are of that day. What was decided on its
questions is in [DEC-058](../../engineering/DECISIONS.md).
DEC-054 in this table is today's DEC-058.

Independent QA, 2027-01-01. Base: `a2a25de` (same source as `77c72ce`). Decision: DEC-054.
Papers: TRUST.md, K04, K05.1a, K05.1b, DEC-053.

How each statement is known:

- **run**: seen on 3.12.15 and 3.13.16, in a throw-away prototype with the claim, or in
  today's code where that is said. The prototype stopped before every instruction of
  `_write_on` (134 points on 3.12, 125 on 3.13, calls counted).
- **paper**: a sentence of a paper, quoted or named.
- **inferred**: reasoned only.

Short names: **U(x)** = `DefinitionError: x: must not be used a second time`.
**Claimed** = the mark is set. **Written** = `_of` and `name` are set.
"Body" = the same namespace object given to the metaclass again. Running the class
*statement* again gives a new body with new declarations and is never touched by any of this.

## 1. Events between two steps

In every row: no wait, never two classes from one declaration, and every class that was made
before keeps its schema, its records and its reading.

| # | Event | This class | The other | What stays on the declarations | Known |
|---|---|---|---|---|---|
| E1 | another thread declares another body | made | made | each its own | run |
| E2 | another thread declares the same body | one of the two is made | the other gets U(first claimed by the first) | claim and writing of the class that was made | run |
| E3 | another thread declares a body that shares only `b` | made, or U(b) | the reverse; both may be refused if they claim in opposite orders (DEC-054 accepts this) | nothing of a refused class: its fresh `a` is usable | run; that both are refused is inferred |
| E4 | a class of the same body is made while a kind is asked (before any claim) | U(a) | made | those of the class that was made | run, existing test |
| E5 | a finalizer or the garbage collector declares the same body, before the first claim | U(a) | made | the same | run with a call placed at each instruction, not with the collector itself |
| E6 | the same, after the first claim | made | U(a) | this class's | as E5 |
| E7 | E5/E6 at the drop of the first `name`, which a program made of its own text class | made | U(a): every claim stands before the first name is written | this class's | run, existing test |
| E8 | signal handler that returns | made | none | this class's | run |
| E9 | signal handler that raises (`KeyboardInterrupt`, or an `Exception`), before the first claim | what was raised comes out unchanged, no class | none | nothing: the same body is made afterwards | run |
| E10 | the same, after the first claim | the same | none | claims stay: the same body gets U(a) from then on, another body is made | run; **Q1** |
| E11 | trace, profile or monitoring function that raises, at any instruction | as E9 and E10 | none | the same | run with a monitoring function; the other two are inferred |
| E12 | the same function declares the same body | as E5 and E6 | | | run |
| E13 | fork by another thread; the child declares another body | parent: made | child: made | | run; today's code waits for good |
| E14 | fork by another thread; the child declares the same body | parent: made | child: made before the first claim, U(a) after it | the child has its own copy of the claims | run |
| E15 | fork by the declaring thread itself (handler, finalizer, trace); the child declares another or the same body inside it | made | made / as E5 and E6 | | run |
| E16 | after E15 the child simply goes on with the class it was making | made in both | | each its own copy | run |
| E17 | interpreter at exit: `atexit`, or a finalizer at the end; also while a daemon thread stands still in the middle of declaring | made | made | | run; the daemon thread is inferred from E13 |
| E18 | a class is refused halfway, at the claim | U(the first that somebody else claimed, in the order of the body) | | its own claims are gone, `_of` is empty; `name` may be filled | run |
| E19 | refused before the claim (type, default, kind, `__set_name__` or `__init_subclass__` of a stranger) | that refusal | | nothing but `name` | run for a wrong member; the strangers' hooks are inferred |
| E20 | an exception after the writing and before `__schema__` is set | it comes out, no class | | written: U(a) for the body | run |
| E21 | somebody catches the class object itself before it is finished (`__set_name__` of a stranger in the body) | | using it gives `H: must have a field` | | run |
| E22 | no memory (`MemoryError`) at a claim | as E10 | | | inferred |
| E23 | `copy`, `deepcopy` of a declaration | the same object, so the same claim | | | run |
| E24 | `dataclasses.replace(declaration)` | another declaration with its own empty claim | | | run; it must not share the dictionary |
| E25 | subinterpreter | made and read | | each loads its own module | run; **not promised** |
| E26 | build without the GIL | should hold: `dict.setdefault` locks its dictionary | | | inferred, not run; **not promised** |
| E27 | greenlets, async tasks | no switch is possible inside the writing | | | inferred |

E25 and E26: no paper promises or excludes either. `requires-python` says only
`>=3.12,<3.14`. **Q5.**

`name`: Python's own `__set_name__` fills an empty name before anything is judged, so a
refused class may leave its name. That does no harm: the class that is made writes its own
name last (existing test `takes_the_name_of_the_class_that_was_made`). It must not become a
sign of "used".

## 2. What holds after every instruction

| # | Invariant | Source |
|---|---|---|
| I1 | no declaration stands in two classes that were made | K04: "`field(...)` is called in the class itself, and used once" |
| I2 | declaring never waits for another thread, process or frame | DEC-054 |
| I3 | every class that was made gives and reads its records, in the same process and in a child | K04: "A finished definition stays as it is" |
| I4 | a mark is set once and removed only by the class that set it, and only while that class is being refused | follows from I1 |
| I5 | nothing is written (`_of`, `name`) before every declaration of the class is claimed | follows from I3 and E18 |
| I6 | the claim of a class that was made is never removed | I1 |
| I7 | `schema.py` keeps no module-wide state about declaring | DEC-054: lock and list go |

**Is the body of a refused class usable?** K04 doesn't say. The accepted tests do:
`test_a_body_whose_class_was_refused_has_used_nothing` and
`test_a_class_that_is_refused_writes_on_none_of_its_declarations`. So: **refused with a
`DefinitionError` = has used nothing.** An *interrupted* class isn't covered by either: Q1.

## 3. The half-claimed body

Possible: `a` claimed, then `b` turns out to be used.

- Right: take back exactly the marks this class set (`a`), leave `b`, write nothing,
  refuse with U(b). Afterwards a body with `a` alone is made (run).
- In the moment between, a third class that wants `a` gets U(a) although the first class is
  refused itself. DEC-054 accepts this.
- **Can a proper use be refused by it? No.** A proper use is one class statement with
  declarations made in its own body. Nobody else can hold one of them without using it a
  second time, which K04 refuses already. So each class refused this way shared a
  declaration. (inferred from K04; no counterexample in any run)
- A retry doesn't help in one case only: an interrupted body given to the metaclass again (Q1).

## 4. Every place that asks a kind

"Judged" = goes through `check_kind`. Columns: a kind that **contradicts** itself
(`value_type` int, written `str`); **raises** an `Exception`; **changes** its answer
between two questions; has **brackets**.

| Place | Judged | Contradicts | Raises | Changes | Brackets |
|---|---|---|---|---|---|
| `Member`, a declaration, `extends` | yes | `a: must be written as its own type` | `a: must say what it is without raising` | first answer kept | taken when written whole; bare `tuple` refused as its own type |
| `ReadyKind(...)`, `KindWithSettings.build`, hence `Kinds` | yes | the same, with the code `x.y` | the same | the first answer; the later `Member` asks anew | the same |
| `conformance.problems` | yes | the same sentence, as an answer, for `value` | the same | first answer | the same |
| `Nullable(kind)` alone | **no** | made; judged where it is used | made | passes each question on | passed on |
| **`Values.read_by`, today** | **no** | **gives `5`** | `value_type`: `TypeError`; **`written_type`: gives `5`** | first `value_type` | **bare `tuple` and `frozenset[int]` for a tuple are taken** |
| **`Values.read_by`, right** | its types | `TypeError: a is refused by K` | the same, for both | see below | whole: value; bare or other: `TypeError` |
| `read_by` with `Nullable(kind)` | as above | `TypeError: a is refused by Nullable` | the same | | the same |
| `read_by`, value is null | no | `None`, kind not asked | `None` | `None` | `None` (**Q3**) |
| `Values.read(name, type)` | takes no kind | | | | `TypeError`, "use read_by" |
| `record_from`, `part_of`, `is_same` of schemas | use what a member kept | can't occur | can't occur | no effect (DEC-053) | kept |
| `FieldType.accepts`, `validate` called directly | no | yes/no only, no typed value | `judge` turns it into no | | |
| `actor`, `context`, `snapshot`, `description` | only our own kinds, or kept answers | can't occur | | | |

Sentences for `read_by`: DEC-053 "What doesn't agree, or raises, is `TypeError`"; DEC-054
"`read_by` refuses a reader's kind that contradicts itself, as a declaration does, with
`TypeError`"; K05.1b "a type that needs brackets has them".

Further, for `read_by`:

- What is no `Exception` (`KeyboardInterrupt`) goes through, from `written_type` too.
- A kind without `written_type` of its own: `value_type` is asked twice, the second time by
  the inherited property. Two different answers = contradicts itself = `TypeError`.
- A kind with both properties that changes only after they were asked can't be found out.
- **A kind that says `int` twice while its class is `FieldType[str, ...]`** overrides
  `written_type` with an untruth. `read_by` gives `5`, and so does a declaration. That is
  lying about what it is: TRUST.md, "a program that uses only public names, and doesn't lie
  about what it is, belongs to 1 to 3. Everything else is 4."
- `basic` isn't needed to read and isn't asked. Right to leave.
- **Not covered by DEC-054:** a kind that can change, or whose values can change
  (`value_type` list, answers `[1]` for `5`), is taken by `read_by` and refused by a
  declaration. **Q4.**

## 5. Likely mistakes, and the test that notices each

Three helpers are enough. All three use `sys.monitoring` on `_write_on` and the code inside
it, so nothing depends on luck. All seven checks together took 0.4 s per version on right code; on code that
waits, the limit that the test sets (run).

- **Stand still (S).** A daemon thread stops before instruction k, for every k. Another
  thread then declares (i) another body, (ii) the same, (iii) only `a`, (iv) only `b`,
  (v) the same with `a` and `b` in the other order. Each runs in a daemon thread with
  `join(limit)`; no answer becomes the text `WAITS`, which the test asserts against.
  To a declaring child, a thread that stands still looks just like one that a fork didn't
  copy, so this covers D-127 without a fork.
- **Inside (N).** At instruction k the same thread declares, or raises.
- **Third one (T).** S with `b` alone in the thread that stands still; then a class with
  `a` and `b` (must be refused); then `b` alone again (must be refused too); then `a` alone.

After each: no shared declaration in two made classes; every made class gives and reads a
record; where one was refused, its fresh declaration is usable.

| # | Mistake | Seen by | Claim that fails |
|---|---|---|---|
| M1 | a mark without an owner (`setdefault("by", True)`) | S, N, T | two classes |
| M2 | `get`, then set | S and N with `a` alone | two classes |
| M3 | a refused class removes every mark, also another's | **T only** | two classes |
| M3b | removes `declared[:at + 1]`, one too many | **T only** | two classes |
| M4 | a refused class keeps its marks | S (other order), T | fresh `a` refused |
| M5 | claims and writes one by one | S (other order), T | fresh `a` refused |
| M6 | asks `_of` only | S, N, T | two classes |
| M7 | a module-wide table by `id(...)` | module-wide containers don't grow | size before = after |
| M8 | a table by equality | two alike fields in one body are both made | refused (the package itself no longer loads) |
| M9 | waits until the mark is free | S | `WAITS` |
| M10 | names the last or the wrong one | existing `the_first_of_two_used_meanwhile_is_named` | text |
| M11 | `name` not written | existing `takes_the_name_of_the_class_that_was_made` | reading |
| M12 | keeps any lock | S with another body | `WAITS` |
| M13 | removes the marks after success, or writes `_of` after that | S, N, T | two classes |
| M14 | claims only the first, or only the last | S and N with `b` alone / `a` alone | two classes |
| M15 | the mark holds the tuple of declarations: a ring that only the collector frees | `object()` as the mark; inferred, a wish, no test needed | |
| M16 | one dictionary shared by all (a class attribute, or kept by `replace`) | the second of two different bodies is made | refused |
| M17 | `read_by` compares `written_type` alone with the value | brackets: `PairField` still gives its tuple | `TypeError` |
| M18 | `read_by` asks `written_type` outside `Caught()` | `written_type` raises | other exception |
| M19 | `read_by` catches `BaseException` | `written_type` raises `KeyboardInterrupt` | must come out |
| M20 | `read_by` gives `DefinitionError` from a shared function | contradicting kind | text and class |
| M21 | `read_by` asks the kind for a null value | null with a raising kind | `None` (if Q3 = as today) |
| M22 | only the inherited `written_type` is compared, not one of its own | both kinds: inherited and own | `TypeError` |

M1 to M9 and M12 to M14, M3b too, were planted and each was noticed, on both versions; M8 already
while the package loaded. M10 and
M11 pass S, N and T and are seen by the existing tests. **No existing test sees M3 or M3b
by design; T is needed.** M15 to M22 weren't planted.

**One real fork stays worth having**, because D-127 was a fork: a thread stands still between
two claims, the main thread forks once, the child declares another body and ends with
`os._exit(0 or 1)`. The parent asks `waitpid(pid, WNOHANG)` until a limit, then kills that
pid and asserts "made". On today's code one fork was enough to wait, on both versions; with the claim the
child answers "made" (run).
Needed: skip where `os.fork` is missing; catch Python's `DeprecationWarning` about fork with
threads; no assertion inside the child, since the fault run counts only those of the test.

## 6. What falls with the lock

| Falls or changes | What it guarded | Guarded by |
|---|---|---|
| `test_an_exception_at_any_point_of_the_writing_holds_nothing` | no lock and no entry left behind | raised at **every** instruction, no exceptions: another body is made; no wait; the same body is either made and read, or refused with U |
| `NO_HANDLER_HERE` | the points where the old claim was *not* made | goes without a substitute: the new claim holds at every point, which is stronger |
| `is_free`, `_WRITING`, `_BEING_WRITTEN` | | M12's check |
| `writing_codes()` names `_used` | that the walk sees all code of the writing | names `_write_on`, and any new helper: **assert that the walk saw the claim itself** (`setdefault`), or a moved claim makes it empty |
| `step > 40` | the walk isn't empty | keep; the new code has over 100 points |
| `read_by_asks_the_readers_kind_once`: `["of"]` | nothing is asked needlessly | **`["of", "of"]`: yes, right.** The kind has no `written_type` of its own, so the inherited one asks again, and that second answer is the thing to compare |
| `threading` in `UNITS` for `schema` | | gone from `tools/architecture.py`; putting it back must fail |
| K05.1b "its `value_type` once" and DEC-053 "once in each call" | | the sentence changes with the test |

With the prototype only the first row failed in the whole unit suite, on 3.12.15 alone (two
more failed for want of the papers in the copy, and passed with them). With the repaired `read_by` the `["of"]` row failed too.
**Stay as they are:** the walk with its three cases, the first of two, the drop of the first
name, the tests of F1 to F5.

## 7. Unclear in the papers, to be decided

| # | Question | Proposal |
|---|---|---|
| Q1 | Is the body of an *interrupted* class usable? No paper says | no: "may be used up". It is so today once `_of` is written. Undoing it in an `except` can itself be interrupted, so it could never be promised. One sentence in K04 |
| Q2 | K04 doesn't say that a *refused* class has used nothing; only the evidence and two tests do | add the sentence to K04 |
| Q3 | `read_by` for a null value gives `None` without asking a contradicting kind | leave: null has no type to prove. Say so in K05.1b |
| Q4 | Is `read_by` also to refuse a kind that can change, or whose values can? | see below |
| Q5 | Subinterpreters and the build without the GIL | say in K04 that neither is promised; the tests cover the ordinary builds of 3.12 and 3.13 |
| Q6 | Where does the comparison live? `values` may import only `fields` | move "written as its own type" to `fields.py` for both, so that there is one rule. No architecture line widens |
| Q7 | Does `read_by` refuse a bare `tuple` too? | yes: the table of K05.1b has one rule |

**Q4.** K05.1a says "An accepted value must be exactly of the `value_type` … and unable to
change" and "`fields.judge` judges every answer, for a value given, a default, a setting and
`read_by` alike". Its table of what a kind must be speaks of declarations only. The record
itself isn't harmed: its value stays. What comes back is an object that the kind made, which
can change. DEC-054 opens the row "for these two alone", so this is **no part of D-128**.
Proposal: one sentence in K05.1b that `read_by` proves the type and not that it can't change.
Refusing it instead would need `values` to import `unchangeable`, a wider architecture line.
