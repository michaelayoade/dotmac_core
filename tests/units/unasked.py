"""Hold every case of a file to what its row says no kind is asked.

A row names its own ways in. While one of them runs, each question that a kind is
asked is noted, our own kinds and those of the tests alike; when the outermost one
ends, refused or not, the note must be empty. What is asked outside them, as while a
record is declared, isn't noted. The patching is undone after every case.
"""

from collections.abc import Callable, Iterator
from functools import wraps
from typing import cast

import pytest

from dotmac_core.fields import MISSING, FieldType

#: What a kind says of itself; ``validate`` is the fourth question.
ABOUT_ITSELF = ("value_type", "written_type", "basic")


def _kinds(of: type[object]) -> Iterator[type[object]]:
    yield of
    for below in type.__subclasses__(of):
        yield from _kinds(below)


def _part(owner: object, name: str) -> object:
    """Give what stands there, not what asking for it would give."""
    held = cast("dict[str, object]", vars(owner))
    return held.get(name)


def _answers(part: object) -> bool:
    """Say whether a kind answers with this itself: not only says that one must."""
    return part is not None and getattr(part, "__isabstractmethod__", False) is not True


class Watch:
    """Notes the questions asked while one of the ways in runs."""

    def __init__(
        self, patch: pytest.MonkeyPatch, *, only_missing: bool = False
    ) -> None:
        """With ``only_missing``, note no question but one about a missing value."""
        self._patch = patch
        self._only_missing = only_missing
        self._patched: set[type[object]] = set()
        self._asked: list[str] = []
        self._depth = 0

    def _note(self, kind: object, question: str) -> None:
        if self._depth:
            self._asked.append(f"{type(kind).__name__}.{question}")

    def _property(self, name: str, was: property) -> property:
        answer = cast("Callable[[object], object]", was.fget)

        def read(kind: object) -> object:
            if not self._only_missing:
                self._note(kind, name)
            return answer(kind)

        return property(read)

    def _validate(
        self, was: Callable[[object, object], object]
    ) -> Callable[[object, object], object]:
        def validate(kind: object, value: object) -> object:
            if value is MISSING or not self._only_missing:
                self._note(kind, "validate")
            return was(kind, value)

        return validate

    def _count(self) -> None:
        """Count at every kind there is by now: a case may have made one just now."""
        for one in _kinds(FieldType):
            if one in self._patched:
                continue
            self._patched.add(one)
            for name in ABOUT_ITSELF:
                part = _part(one, name)
                if isinstance(part, property) and _answers(part):
                    self._patch.setattr(one, name, self._property(name, part))
            part = _part(one, "validate")
            if _answers(part):
                was = cast("Callable[[object, object], object]", part)
                self._patch.setattr(one, "validate", self._validate(was))

    def _held[**P, T](self, call: Callable[P, T]) -> Callable[P, T]:
        named = call.__qualname__

        def held(*args: P.args, **kwargs: P.kwargs) -> T:
            if not self._depth:
                self._count()
                self._asked.clear()
            self._depth += 1
            try:
                return call(*args, **kwargs)
            finally:
                self._depth -= 1
                if not self._depth:
                    asked = list(self._asked)
                    assert asked == [], f"{named} asked a kind: {asked}"

        return wraps(call)(held)

    def way(self, owner: object, name: str) -> None:
        """Watch a way in: a function of a module, or a method or property."""
        was = _part(owner, name)
        if isinstance(was, property):
            held = self._held(cast("Callable[[object], object]", was.fget))
            self._patch.setattr(owner, name, property(held))
        else:
            self._patch.setattr(
                owner, name, self._held(cast("Callable[..., object]", was))
            )
