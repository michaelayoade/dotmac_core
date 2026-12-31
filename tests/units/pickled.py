"""Every road of ``pickle`` for an object that carries a mark (D-060)."""

import copy
import copyreg
import dataclasses
import io
import pickle
from collections.abc import Callable

import pytest
from fixed import gives, refuses

PROTOCOLS = range(pickle.HIGHEST_PROTOCOL + 1)


@dataclasses.dataclass(frozen=True)
class Holding:
    one: object


#: Stands in a stream where the unpickler puts the trusted mark.
PLACE = object()


class Out(pickle.Pickler):
    """Names these objects instead of saving them."""

    def __init__(self, file: io.BytesIO, protocol: int, named: object) -> None:
        super().__init__(file, protocol)
        self.named = named

    def persistent_id(self, obj: object) -> str | None:
        return "mark" if obj is self.named else None


class In(pickle.Unpickler):
    def __init__(self, file: io.BytesIO, mark: object) -> None:
        super().__init__(file)
        self.mark = mark

    def persistent_load(self, pid: object) -> object:
        assert pid == "mark"
        return self.mark


def rebuilt(one: object) -> tuple[object, ...]:
    """A reduction of one's own: an empty object of the class, then a state."""
    return (object.__new__, (type(one),), [PLACE])


class Overriding(Out):
    def __init__(self, file: io.BytesIO, protocol: int, of: type) -> None:
        super().__init__(file, protocol, PLACE)
        self.of = of

    def reducer_override(self, obj: object) -> object:
        return rebuilt(obj) if type(obj) is self.of else NotImplemented


class Swapping(pickle.Pickler):
    """Would put another mark in the place of the object's own."""

    def __init__(
        self, file: io.BytesIO, protocol: int, mark: object, other: object
    ) -> None:
        super().__init__(file, protocol)
        self.mark, self.other = mark, other

    def reducer_override(self, obj: object) -> object:
        return (str, ("swapped",)) if obj is self.mark else NotImplemented


def assert_refused(word: str, call: Callable[[], object]) -> None:
    wrong = refuses(TypeError, call)
    assert str(wrong) == f"{word}: must not be pickled"
    assert (wrong.__cause__, wrong.__context__) == (None, None)


def assert_not_pickled(
    word: str,
    one: object,
    carried: object,
    trusted: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``carried`` is the mark of ``one``, ``trusted`` the one wanted on it."""
    for protocol in PROTOCOLS:
        hashed = gives(lambda: {one})
        for held in (one, [one], (one,), {"a": one}, hashed, Holding(one)):
            assert_refused(word, lambda p=protocol, h=held: pickle.dumps(h, p))
        for pickler in (
            lambda file, p: Out(file, p, carried),
            lambda file, p: Swapping(file, p, carried, trusted),
        ):
            saving = pickler(io.BytesIO(), protocol)
            assert_refused(word, lambda s=saving: s.dump(one))
        table = Out(io.BytesIO(), protocol, carried)
        table.dispatch_table = {object: lambda _: (str, ("swapped",))}
        assert_refused(word, lambda t=table: t.dump(one))
        _assert_no_state(word, one, trusted, protocol, monkeypatch)
    state = [trusted] * 6
    assert_refused(word, lambda: one.__setstate__(state))
    kind = type(one)
    assert_refused(word, lambda: kind.__setstate__(one, state))
    got = gives(copy.copy, one)
    assert got is one
    got = gives(copy.deepcopy, one)
    assert got is one
    got = gives(copy.deepcopy, [one])
    assert got[0] is one


def _assert_no_state(
    word: str,
    one: object,
    mark: object,
    protocol: int,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A reduction that goes around ``one`` can still give its copy no state."""
    streams: list[io.BytesIO] = []
    overriding = io.BytesIO()
    Overriding(overriding, protocol, type(one)).dump(one)
    streams.append(overriding)
    own = io.BytesIO()
    table = Out(own, protocol, PLACE)
    table.dispatch_table = {type(one): rebuilt}
    table.dump(one)
    streams.append(own)
    with monkeypatch.context() as patch:
        patch.setitem(copyreg.dispatch_table, type(one), rebuilt)
        registered = io.BytesIO()
        Out(registered, protocol, PLACE).dump(one)
        streams.append(registered)
    for stream in streams:
        loading = In(io.BytesIO(stream.getvalue()), mark)
        assert_refused(word, loading.load)
