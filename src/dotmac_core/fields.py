"""What every field shares: the answers to a value, and a wrong definition."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum, auto
from typing import Final, Protocol, Self, TypeGuard, final


@final
class Missing(Enum):
    """The type of ``MISSING``."""

    MISSING = auto()


#: No value was given at all, which is something else than an empty one.
MISSING: Final = Missing.MISSING


@final
@dataclass(frozen=True, slots=True)
class IsMissing:
    """No value was given."""


@final
@dataclass(frozen=True, slots=True)
class IsNull:
    """The value is ``None``."""


@final
@dataclass(frozen=True, slots=True)
class WrongType:
    """The value is not of the field's type."""


#: What can be wrong with a value before its field looks at it.
type Absence = IsMissing | IsNull | WrongType

# The answers below have their ``__init__`` written out. From Python 3.13 a data class
# gets a made ``__replace__``, and Pyright then refuses a narrow answer where a wide one
# is asked; with a written ``__init__`` it doesn't.


@final
@dataclass(frozen=True, slots=True)
class TooSmall[T]:
    """The value is below the lowest allowed."""

    minimum: T

    def __init__(self, minimum: T) -> None:
        """Keep it."""
        object.__setattr__(self, "minimum", minimum)


@final
@dataclass(frozen=True, slots=True)
class TooLarge[T]:
    """The value is above the highest allowed."""

    maximum: T

    def __init__(self, maximum: T) -> None:
        """Keep it."""
        object.__setattr__(self, "maximum", maximum)


@final
@dataclass(frozen=True, slots=True)
class Accepted[T]:
    """The value obeys the field, and has its type."""

    value: T

    def __init__(self, value: T) -> None:
        """Keep it."""
        object.__setattr__(self, "value", value)


@final
@dataclass(frozen=True, slots=True)
class Rejected[F]:
    """The value does not obey the field, and why.

    None of our own kinds keeps the value in a fault.
    """

    errors: tuple[F, ...]

    def __init__(self, errors: tuple[F, ...]) -> None:
        """Keep it."""
        object.__setattr__(self, "errors", errors)


@final
class DefinitionError(ValueError):
    """A field is defined wrongly: a fault of the program, not of a person."""

    def __init__(self, setting: str, rule: str) -> None:
        """Name the setting and the rule that it breaks."""
        super().__init__(f"{setting}: {rule}")
        self.setting: Final = setting
        self.rule: Final = rule


def is_text(name: object) -> TypeGuard[str]:
    """Judge by the class: a stand-in for a text says that it is one."""
    return issubclass(type(name), str)


def shown(name: object) -> str:
    """Give a wrong name as text if it is simple, and otherwise by its class.

    Any other object may fail when it is asked for its text.
    """
    if is_text(name):
        return str.__str__(name)
    if name is None or type(name) is int:
        try:
            return str(name)
        except ValueError:  # Python refuses to show a very long number
            pass
    return type(name).__name__


# The same function, with a result that has to be looked at before it is used.
_part_of: Final[Callable[[object, str, object], object]] = getattr
_CLASS: Final[type[object]] = type
#: Stands where ``needs_brackets`` isn't asked about one type.
_ANY_TYPE: Final = object()
_types: Final[Callable[[object, str, tuple[()]], tuple[object, ...]]] = getattr


def _is_exact_tuple(said: object) -> TypeGuard[tuple[object, ...]]:
    return type(said) is tuple


def _between(written: object, name: str) -> tuple[object, ...] | None:
    """Read what an object says it holds; ``None`` if it says nothing.

    Only an exact tuple is between brackets. Anything else says no type, and is
    raised as what is gone is.
    """
    said = _part_of(written, name, None)
    if said is None or _is_exact_tuple(said):
        return said
    raise ReferenceError


def named(kind: object) -> str:
    """Name a type in a message: by its name, and without one by its class."""
    try:
        name = _part_of(kind, "__name__", None)
    except ReferenceError:  # something gone has no name
        name = None
    return shown(kind if name is None else name)


def before_brackets(written: object) -> object:
    """Give the class before the brackets, if there are any."""
    try:
        return _part_of(written, "__origin__", None)
    except ReferenceError:  # something gone says no type
        return None


def in_brackets(written: object) -> tuple[object, ...]:
    """Give the types between the brackets."""
    try:
        return _between(written, "__args__") or ()
    except ReferenceError:  # it says no type
        return ()


def _read_through(written: object) -> None:
    """Read each part between the brackets: one that is gone raises."""
    waiting = [written]
    seen: set[int] = set()  # a part can stand in many places
    while waiting:
        one = waiting.pop()
        if not is_class(one) and id(one) not in seen:
            seen.add(id(one))
            waiting += _between(one, "__args__") or ()


def needs_brackets(kind: object, of: object = _ANY_TYPE) -> bool:
    """Say whether a type doesn't tell what is inside its values.

    With ``of``, also say whether it is a type other than ``of``: what a kind writes
    is its own type, for a declaration and for ``Values.read_by`` alike.
    """
    try:
        _read_through(kind)
        if _says_too_little(kind):
            return True
    except ReferenceError:  # it says no type
        return True
    return of is not _ANY_TYPE and not (kind is of or before_brackets(kind) is of)


def _says_too_little(kind: object) -> bool:
    # ``typing.Tuple`` says ``tuple`` in another way, and nothing more.
    bare = kind if before_brackets(kind) is None else before_brackets(kind)
    # ``tuple[()]`` does say it: nothing is inside.
    untold = bare is tuple and _between(kind, "__args__") is None
    empty = bare is frozenset and not in_brackets(kind)
    return untold or empty or bool(_between(kind, "__parameters__"))


def is_class(value: object) -> TypeGuard[type[object]]:
    """Say whether it is a class."""
    return issubclass(type(value), _CLASS)


def _without_null(written: object) -> object:
    """Give ``str`` for ``str | None``: null is said by the kind when it answers."""
    parts = in_brackets(written)
    rest = [one for one in parts if one is not type(None)]
    if is_class(before_brackets(written)) or len(rest) == len(parts):
        return written
    return rest.pop() if len(rest) == 1 else written


def _is_said(written: object) -> TypeGuard[type[object]]:
    """Say whether something is said at all; whether it is right is judged later."""
    # A type variable, for one, says nothing yet.
    try:
        with_brackets = _between(written, "__args__") is not None
    except ReferenceError:  # something is said, and it is judged later
        return True
    return written is not object and (is_class(written) or with_brackets)


class Field[T, F](Protocol):
    """What a field is to everything that is built with it."""

    @property
    @abstractmethod
    def value_type(self) -> type[object]:
        """The type of a value that is there."""

    @property
    @abstractmethod
    def written_type(self) -> type[object]:
        """The type as a declaration says it, with its brackets if it has any."""

    @property
    @abstractmethod
    def basic(self) -> "Field[object, object]":
        """The field without the parts around it."""

    @abstractmethod
    def validate(self, value: object) -> Accepted[T] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""


#: Any answer may be asked for its faults; an accepting one has none.
_attribute: Final[Callable[[object, str, object], object]] = getattr


@final
@dataclass
class NoAnswer:
    """A kind gave no answer."""

    raised: str  # the class of what it raised, never its text; empty if nothing


@final
@dataclass
class Caught:
    """Keeps the class of an ``Exception``; everything else goes through."""

    raised: str = ""

    def __enter__(self) -> None:
        """Nothing to set up."""

    def __exit__(self, raised: type[BaseException] | None, *_: object) -> bool:
        """Keep the class of an ``Exception``, and let the run go on."""
        if raised is None or not issubclass(raised, Exception):
            return False
        self.raised = raised.__name__
        return True


def _is_readable(answer: object) -> bool:
    of = type(answer)
    errors = _attribute(answer, "errors", ())
    return (of is Accepted or of is Rejected) and issubclass(
        type(errors), (tuple, list)
    )


def ask[T, F](kind: Field[T, F], value: object) -> Accepted[T] | Rejected[F] | NoAnswer:
    """Ask a kind about a value; a mistake in the kind is no answer."""
    caught = Caught()
    with caught:
        answer = kind.validate(value)
        if _is_readable(answer):
            return answer
    return NoAnswer(caught.raised)


def is_tuple_of_faults(errors: object) -> bool:
    """Say whether it is exactly a tuple, with at least one fault."""
    # Exactly, as for values: a class of its own would answer for itself.
    return type(errors) is tuple and errors > ()


def judge[T, F](
    kind: Field[T, F], value: object
) -> Accepted[T] | Rejected[F] | Rejected[WrongType]:
    """Give the answer of a kind, or ``WrongType`` where it gave no proper one.

    Every value, default and setting is judged through here.
    """
    answer = ask(kind, value)
    if isinstance(answer, NoAnswer) or (
        isinstance(answer, Rejected) and not is_tuple_of_faults(answer.errors)
    ):
        return Rejected((WrongType(),))
    return answer


class KeepsIdentity:
    """What never changes is its own copy: a part keeps which classes it holds."""

    __slots__ = ()

    def __copy__(self) -> Self:
        """Give itself."""
        return self

    def __deepcopy__(self, memo: object, /) -> Self:
        """Give itself."""
        return self


class FieldType[T, F](KeepsIdentity, ABC):
    """What every kind of field stands on, from here or from elsewhere.

    ``accepts`` takes a ``T`` and ``validate`` gives one. So the type checkers
    keep ``T`` exact: a field of ``str`` is never one of ``str | None``.
    """

    __slots__ = ()

    @property
    @abstractmethod
    def value_type(self) -> type[object]:
        """The type of a value that is there."""

    @property
    def written_type(self) -> type[object]:
        """The type as a declaration says it, taken from ``FieldType[...]``.

        A kind that is made in another way, and has brackets, says it itself.
        """
        for base in _types(type(self), "__orig_bases__", ()):
            if _is_kind(before_brackets(base)):
                for one in in_brackets(base)[:1]:
                    written = _without_null(one)
                    if _is_said(written):
                        return written
        return self.value_type

    @property
    def basic(self) -> Field[object, object]:
        """The field itself: nothing is around it."""
        return self

    @abstractmethod
    def validate(self, value: object) -> Accepted[T] | Rejected[F]:
        """Say whether the value may be used, and if not, why."""

    def accepts(self, value: T) -> bool:
        """Say whether a value of the right type obeys."""
        return isinstance(judge(self, value), Accepted)


_KIND: Final[type[object]] = FieldType


def derives(kind: type[object], base: type[object]) -> bool:
    """Say whether a class really stands on another.

    ``issubclass`` remembers, for an abstract class, an answer about every class that
    calls itself the same as one it was asked about.
    """
    return any(one is base for one in kind.__mro__)


def _is_kind(kind: object) -> bool:
    return is_class(kind) and derives(kind, _KIND)


def absence(value: object) -> Rejected[Absence]:
    """Say why a value that is not of the field's type is refused."""
    if value is MISSING:
        return Rejected((IsMissing(),))
    if value is None:
        return Rejected((IsNull(),))
    return Rejected((WrongType(),))


def check_whole(setting: str, limit: object) -> None:
    """Refuse a limit that is not exactly a whole number."""
    if type(limit) is not int:
        raise DefinitionError(setting, "must be a whole number")


class Ordered(Protocol):
    """A type whose values stand in an order."""

    @abstractmethod
    def __lt__(self, other: Self, /) -> bool:
        """Say whether this value comes before the other."""


def check_order[T: Ordered](minimum: T | None, maximum: T | None) -> None:
    """Refuse limits that no value can meet."""
    if minimum is not None and maximum is not None and maximum < minimum:
        raise DefinitionError(setting="maximum", rule="is below minimum")


def outside[T: Ordered](
    value: T, minimum: T | None, maximum: T | None
) -> tuple[TooSmall[T] | TooLarge[T], ...]:
    """Say which limit the value breaks, if any; a limit may be left out."""
    if minimum is not None and value < minimum:
        return (TooSmall(minimum),)
    if maximum is not None and maximum < value:
        return (TooLarge(maximum),)
    return ()
