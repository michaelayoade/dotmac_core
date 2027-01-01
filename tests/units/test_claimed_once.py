"""D-127, D-128, DEC-058: a declaration is claimed once; ``read_by`` refuses a lie.

No test here waits on luck: a thread is stopped before each instruction of the
writing in turn, and what should answer at once gets a deadline.
"""

import copy
import os
import signal
import warnings
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from threading import Event, Thread
from time import monotonic, sleep
from typing import Final, cast, override

import pytest
from fixed import gives, read, said
from kind_table import (
    ASKED,
    GONE,
    MEANWHILE,
    STOP,
    Told,
    Writes,
    change,
    declared,
    reset,
)
from test_kind_asked_once import USED, kept_body, make, pair_body, watched

from dotmac_core import declared as declared_module
from dotmac_core import schema as schema_module
from dotmac_core.declared import Declaration, Declared, field
from dotmac_core.fields import MISSING, Accepted, FieldType, Rejected
from dotmac_core.nullable import Nullable
from dotmac_core.record import values_of
from dotmac_core.schema import Record, schema_of
from dotmac_core.text_field import TextField

#: What should answer at once has this long, and is then said to wait.
LIMIT: Final = 10.0

WAITS: Final = "WAITS"

USED_B: Final = "DefinitionError: b: must not be used a second time"

ALLOWED: Final = ("made", USED, USED_B)

VALUES: Final[dict[str, object]] = {"a": 1, "b": "x"}

Made = list[tuple[dict[str, object], type[Record]]]


@pytest.fixture(autouse=True)
def table() -> Iterator[None]:
    reset()
    yield
    reset()


def only(body: dict[str, object], *names: str) -> dict[str, object]:
    """Give a body with these declarations of ``body`` alone, in this order."""
    one = copy.copy(body)
    written = cast("dict[str, object]", body["__annotations__"])
    for name in ("a", "b"):
        one.pop(name, None)
    for name in names:
        one[name] = body[name]
    one["__annotations__"] = {name: written[name] for name in names}
    return one


def tried(body: dict[str, object], made: Made) -> str:
    return said(lambda: made.append((body, make(body))))


def started(call: Callable[[], object]) -> Thread:
    thread = Thread(target=call, daemon=True)
    thread.start()
    return thread


def soon(body: dict[str, object], made: Made) -> str:
    """Declare in another thread; ``WAITS`` if it doesn't answer."""
    answers: list[str] = []
    started(lambda: answers.append(tried(body, made))).join(LIMIT)
    return answers[0] if answers else WAITS


def assert_read(made: Made) -> None:
    for _, record in made:
        names = [one.name for one in schema_of(record).members]
        instance = gives(record, **{name: VALUES[name] for name in names})
        for name in names:
            claim = read(instance, name) == VALUES[name]
            assert claim, name


def assert_one_class_each(body: dict[str, object], made: Made) -> None:
    for name in ("a", "b"):
        holders = sum(one.get(name) is body[name] for one, _ in made)
        claim = holders == 1
        assert claim, (name, holders)
    assert_read(made)


#: Which declarations the class has that is stopped, and which the others have that
#: come then; ``None`` stands for a body of its own.
SCENARIOS: Final[dict[str, tuple[tuple[str, ...], list[tuple[str, ...] | None]]]] = {
    "another body": (("a", "b"), [None]),
    "the same body": (("a", "b"), [("a", "b")]),
    "the first alone": (("a", "b"), [("a",)]),
    "the second alone": (("a", "b"), [("b",)]),
    "in the other order": (("a", "b"), [("b", "a")]),
    "a third one": (("b",), [("a", "b"), ("b",)]),
}


def stood(
    step: int, first: dict[str, object], others: list[dict[str, object]], made: Made
) -> tuple[bool, list[str]]:
    """Stop a thread before point ``step`` of the writing; the others declare then."""
    here, go = Event(), Event()
    answers: list[str] = []

    def pause() -> None:
        here.set()
        go.wait(LIMIT * 3)

    end = watched(step, pause)
    try:
        thread = started(lambda: answers.append(tried(first, made)))
        deadline = monotonic() + LIMIT
        while not here.wait(0.001) and thread.is_alive() and monotonic() < deadline:
            pass
        reached = here.is_set()
        after = [soon(other, made) for other in others] if reached else []
        go.set()
        thread.join(LIMIT)
    finally:
        end()
    return reached, [*(answers or [WAITS]), *after]


def inside(
    step: int, first: dict[str, object], others: list[dict[str, object]], made: Made
) -> tuple[bool, list[str]]:
    """Declare the others before point ``step``, in the same thread."""
    after: list[str] = []
    reached = Event()

    def declare() -> None:
        reached.set()
        after.extend(tried(other, made) for other in others)

    answers: list[str] = []
    end = watched(step, declare)
    try:
        thread = started(lambda: answers.append(tried(first, made)))
        thread.join(LIMIT)
    finally:
        end()
    return reached.is_set(), [*(answers or [WAITS]), *after]


@pytest.mark.parametrize("scenario", SCENARIOS)
@pytest.mark.parametrize("come", [stood, inside], ids=["another thread", "inside"])
def test_no_point_of_the_writing_makes_two_or_leaves_one_waiting(
    come: Callable[..., tuple[bool, list[str]]], scenario: str
) -> None:
    first, others = SCENARIOS[scenario]
    step = 0
    reached = True
    while reached:
        body = pair_body()
        bodies = [pair_body() if one is None else only(body, *one) for one in others]
        made: Made = []
        reached, answers = come(step, only(body, *first), bodies, made)
        claim = all(answer in ALLOWED for answer in answers)
        assert claim, (step, answers)
        if None in others:
            claim_other = answers == ["made"] * (2 if reached else 1)
            assert claim_other, (step, answers)
        # Whatever was refused has used nothing: its declarations serve alone.
        for name in ("a", "b"):
            answer = soon(only(body, name), made)
            claim_last = answer in ALLOWED
            assert claim_last, (step, name, answer)
        assert_one_class_each(body, made)
        step += 1
    claim_steps = step > 40
    assert claim_steps, step


class Stopped(BaseException):
    """What a signal handler raises, such as ``KeyboardInterrupt``."""


class TripError(Exception):
    """What a tracing tool may raise."""


@pytest.mark.parametrize("raised", [Stopped, TripError])
def test_an_exception_at_any_point_leaves_no_wait_and_never_two(
    raised: type[BaseException],
) -> None:
    step = 0
    reached = True
    while reached:
        body = pair_body()
        stop = raised()
        struck = Event()
        got: list[BaseException] = []
        made: Made = []

        def strike(stop: BaseException, struck: Event) -> None:
            struck.set()
            raise stop

        end = watched(step, lambda s=stop, e=struck: strike(s, e))
        try:
            make(body)
        except (Stopped, TripError) as out:
            got.append(out)
        finally:
            end()
        reached = struck.is_set()
        if reached:
            claim = got == [stop]
            assert claim, (step, got)
            claim_another = soon(pair_body(), made) == "made"
            assert claim_another, step
            # The one that was stopped may be used up; it never waits or breaks.
            answer = soon(body, made)
            claim_same = answer in ALLOWED
            assert claim_same, (step, answer)
            assert_read(made)
            step += 1
    claim_steps = step > 40
    assert claim_steps, step


def points() -> int:
    end = watched(-1, lambda: None)
    try:
        make(pair_body())
    finally:
        seen = end()
    return len(seen)


def waited(child: int) -> str:
    """Give how a child ended; one that doesn't end is stopped and said to wait."""
    deadline = monotonic() + LIMIT
    while monotonic() < deadline:
        ended, status = os.waitpid(child, os.WNOHANG)
        if ended:
            return str(os.waitstatus_to_exitcode(status))
        sleep(0.01)
    os.kill(child, signal.SIGKILL)
    os.waitpid(child, 0)
    return WAITS


@pytest.mark.skipif(not hasattr(os, "fork"), reason="no fork here")
@pytest.mark.parametrize("which", ["another body", "the same body"])
def test_a_child_forked_while_a_thread_declares_does_not_wait(which: str) -> None:
    body = pair_body()
    here, go = Event(), Event()
    made: Made = []

    def pause() -> None:
        here.set()
        go.wait(LIMIT * 3)

    end = watched(points() // 2, pause)
    try:
        thread = started(lambda: tried(body, made))
        claim = here.wait(LIMIT)
        assert claim
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            child = os.fork()
        if child == 0:
            code = 2
            try:
                another = which == "another body"
                answer = said(make, pair_body() if another else body)
                code = int(answer not in (("made",) if another else ALLOWED))
            finally:
                os._exit(code)
        outcome = waited(child)
        go.set()
        thread.join(LIMIT)
    finally:
        go.set()
        end()
    claim_child = outcome == "0"
    assert claim_child, outcome
    assert_read(made)


def containers() -> dict[tuple[str, str], int]:
    return {
        (module.__name__, name): len(value)
        for module in (schema_module, declared_module)
        for name, value in vars(module).items()
        if isinstance(value, (dict, list, set)) and not name.startswith("__")
    }


def test_declaring_keeps_nothing_in_the_package() -> None:
    before = containers()
    for _ in range(3):
        gives(make, pair_body())
    claim = containers() == before
    assert claim, containers()


def test_two_fields_that_are_alike_are_two() -> None:
    kind = TextField(max_length=3)

    class Made(Record):
        a: Declared[str] = field(kind)
        b: Declared[str] = field(kind)

    record = gives(Made, a="x", b="y")
    claim = read(record, "a") == "x" and read(record, "b") == "y"
    assert claim


def test_a_class_that_is_refused_renames_nothing_of_the_one_that_was_made() -> None:
    body = kept_body()
    renamed = copy.copy(body)
    renamed["c"] = renamed.pop("a")
    renamed["__annotations__"] = {"c": Declared[int]}
    made: Made = []
    # While the kind is asked, the declaration is used under another name.
    MEANWHILE.append(lambda: made.append((renamed, make(renamed))))
    claim = said(make, body)
    assert claim == USED
    record = gives(made[0][1], c=1)
    claim_read = read(record, "c") == 1
    assert claim_read


def test_a_copy_made_by_replace_is_claimed_by_nobody() -> None:
    body = kept_body()
    gives(make, body)
    again = copy.copy(body)
    del again["a"]
    again["a"] = gives(replace, body["a"])  # type: ignore[type-var]
    record = gives(gives(make, again), a=1)
    claim = read(record, "a") == 1
    assert claim


@dataclass(frozen=True)
class Pairs(Writes):
    """A kind of an author whose values are pairs of numbers."""

    @override
    def validate(self, value: object) -> Accepted[object] | Rejected[str]:
        if type(value) is tuple:
            return Accepted(cast("object", value))
        return Rejected(("no pair",))


def paired() -> Record:
    change("of", tuple)
    change("written", tuple[int, int])

    class Made(Record):
        a: Declared[tuple[int, int]] = field(
            cast("FieldType[tuple[int, int], str]", Pairs())
        )

    return gives(Made, a=(1, 2))


REFUSED: Final = "TypeError: a is refused by Pairs"


@pytest.mark.parametrize(
    "written",
    [tuple, frozenset[int], str, tuple[TextField, ...] | None, GONE],
    ids=["bare", "another class", "no type of it", "a union", "raises"],
)
def test_read_by_refuses_a_written_type_that_does_not_agree(written: object) -> None:
    values = gives(values_of, paired())
    claim = gives(values.read_by, "a", Pairs()) == (1, 2)
    assert claim
    change("written", written)
    answer = said(values.read_by, "a", Pairs())
    claim_refused = answer == REFUSED
    assert claim_refused, answer


def test_what_is_no_exception_goes_through_the_written_type() -> None:
    values = gives(values_of, paired())
    change("written", STOP)
    with pytest.raises(KeyboardInterrupt):
        values.read_by("a", Pairs())


def test_read_by_asks_both_of_a_kind_that_says_its_written_type() -> None:
    values = gives(values_of, gives(gives(declared, Writes()), a=1))
    ASKED.clear()
    claim = gives(values.read_by, "a", Writes()) == 1
    assert claim
    claim_asked = ASKED == ["of", "written"]
    assert claim_asked, ASKED


@pytest.mark.parametrize(
    ("kind", "name"),
    [(Writes, "Writes"), (lambda: Nullable(Writes()), "Nullable")],
    ids=["itself", "nullable"],
)
def test_read_by_refuses_a_kind_that_contradicts_itself(
    kind: Callable[[], FieldType[object, object]], name: str
) -> None:
    values = gives(values_of, gives(gives(declared, Told()), a=1))
    change("written", str)
    claim = said(values.read_by, "a", kind())
    assert claim == f"TypeError: a is refused by {name}"


def test_read_by_refuses_a_kind_whose_own_second_answer_is_another() -> None:
    # Without a written type of its own it says its value type twice.
    values = gives(values_of, gives(gives(declared, Told()), a=1))
    change("of", int, str)
    claim = said(values.read_by, "a", Told())
    assert claim == "TypeError: a is refused by Told"


def test_read_by_gives_null_without_asking_the_kind() -> None:
    values = gives(values_of, gives(gives(declared, Nullable(Told())), a=None))
    for what in ("of", "written"):
        change(what, GONE)
    ASKED.clear()
    claim = gives(values.read_by, "a", Writes()) is None
    assert claim
    claim_asked = ASKED == []
    assert claim_asked, ASKED


class Loose(FieldType[int, str]):
    """A kind that can change; no declaration takes it."""

    times: int = 0

    @property
    @override
    def value_type(self) -> type[int]:
        self.times += 1
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[str]:
        return Accepted(value) if type(value) is int else Rejected(("no",))


class Listed(FieldType[list[int], str]):
    """A kind whose values can change; no declaration takes it."""

    @property
    @override
    def value_type(self) -> type[list[int]]:
        return list

    @property
    @override
    def written_type(self) -> object:
        return list[int]

    @override
    def validate(self, value: object) -> Accepted[list[int]] | Rejected[str]:
        return Accepted([value] if type(value) is int else [])


def test_read_by_does_not_judge_whether_what_the_kind_gives_can_change() -> None:
    values = gives(values_of, gives(gives(declared, Told()), a=1))
    claim = gives(values.read_by, "a", Listed()) == [1]
    assert claim


def test_read_by_does_not_judge_whether_the_readers_kind_can_change() -> None:
    values = gives(values_of, gives(gives(declared, Told()), a=1))
    claim = gives(values.read_by, "a", Loose()) == 1
    assert claim


class Interrupted(FieldType[int, str]):
    """A kind during one of whose answers somebody presses Ctrl-C."""

    def __init__(self, where: str, stop: BaseException) -> None:
        self.where = where
        self.stop = stop

    def strike(self, where: str) -> None:
        if self.where == where:
            raise self.stop

    @property
    @override
    def value_type(self) -> type[int]:
        self.strike("value_type")
        return int

    @property
    @override
    def written_type(self) -> object:
        self.strike("written_type")
        return int

    @override
    def validate(self, value: object) -> Accepted[int] | Rejected[str]:
        self.strike("validate")
        return Accepted(value) if type(value) is int else Rejected(("no",))


@pytest.mark.parametrize("where", ["value_type", "written_type", "validate"])
def test_read_by_lets_out_the_very_exception_that_is_none(where: str) -> None:
    values = gives(values_of, gives(gives(declared, Told()), a=1))
    stop = KeyboardInterrupt()
    out: list[BaseException] = []
    try:
        values.read_by("a", Interrupted(where, stop))
    except (KeyboardInterrupt, TypeError) as raised:
        out.append(raised)
    claim = out == [stop]
    assert claim, out


# Written by the rule reviewer of DEC-058, and adapted here to the linters only.
def with_only(body: dict[str, object], name: str) -> dict[str, object]:
    one = copy.copy(body)
    for other in ("a", "b", "c"):
        if other != name:
            del one[other]
    written = cast("dict[str, object]", body["__annotations__"])
    one["__annotations__"] = {name: written[name]}
    return one


def test_a_class_refused_at_its_third_declaration_has_used_neither_other() -> None:
    body = kept_body()
    used = body.pop("a")
    kind = cast("FieldType[int, str]", TextField(max_length=3))
    place = used.place  # type: ignore[attr-defined]
    for name in ("b", "c"):
        body[name] = gives(Declaration, kind, MISSING, place, "")
    body["a"] = used
    body["__annotations__"] = {
        "b": Declared[str],
        "c": Declared[str],
        "a": Declared[int],
    }
    last = with_only(body, "a")
    # ``a`` is used while its own kind is asked, so the claim finds it, as the third.
    MEANWHILE.append(lambda: make(last))
    claim = said(make, body)
    assert claim == USED
    for name in ("b", "c"):
        claim = said(make, with_only(body, name))
        assert claim == "made", (name, claim)
