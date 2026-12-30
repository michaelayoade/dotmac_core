"""A field that points to a record of another kind, or of its own kind."""

from abc import abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from keyword import iskeyword
from typing import Final, Protocol, TypeGuard, final, override

from dotmac_core.doctype import check_key
from dotmac_core.fields import (
    Absence,
    Accepted,
    DefinitionError,
    FieldType,
    Rejected,
    absence,
    before_brackets,
    in_brackets,
    is_class,
)
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Member, Record
from dotmac_core.snapshot import Ref
from dotmac_core.unchangeable import Spelling

# The same functions, with a result that has to be looked at before it is used.
_type_of: Final[Callable[[object], type[object]]] = type
_part_of: Final[Callable[[object, str], object]] = getattr
_give: Final[Callable[[object, str], Callable[[object], type[object]]]] = getattr

#: ``Ref[...]`` as it is made now, to know one and to write one again.
_written_as: Final = _give(Ref, "__class_getitem__")


def _sample() -> object:
    return _written_as("x")


@final
class OnDelete(Enum):
    """What happens when what is pointed to shall be deleted."""

    RESTRICT = "restrict"


@final
@dataclass(frozen=True, slots=True)
class WrongTarget:
    """The reference is to another kind of record. It names the one asked for."""

    target: str


type LinkFault = Absence | WrongTarget


class Pointer(Protocol):
    """What can be read of every link."""

    @property
    @abstractmethod
    def target(self) -> str:
        """The key of the other DocType."""

    @property
    @abstractmethod
    def to(self) -> type[object] | str:
        """What stood in ``Ref[...]``: a class, or its name."""

    @property
    @abstractmethod
    def on_delete(self) -> OnDelete:
        """What holds when the other side shall be deleted."""


def _is_record(part: object) -> TypeGuard[type[object]]:
    return is_class(part) and issubclass(part, Record)


def _stood_in(written: object) -> type[object] | str | None:
    """Give what stands in ``Ref[...]``; ``None`` if it isn't written so."""
    # By its class first: a stand-in, or what is gone, can't be asked.
    alias = _type_of(written) is _type_of(_sample())
    if not alias or before_brackets(written) is not Ref:
        return None
    parts = in_brackets(written)
    if len(parts) != 1:  # Python can make an alias with any number of them
        return None
    (part,) = parts
    if _is_record(part):
        return part
    # What stands for a class that is written between quotes.
    (later,) = in_brackets(_sample())
    if _type_of(part) is not _type_of(later):
        return None
    name = _part_of(part, "__forward_arg__")
    # A module of its own would be lost when ``Ref[...]`` is written again.
    plain = _part_of(part, "__forward_module__") is None
    if plain and type(name) is str and name.isidentifier() and not iskeyword(name):
        return name
    return None


@final
@dataclass(frozen=True, slots=True)
class Link[R: Record](FieldType[Ref[R], LinkFault]):
    """Accept a reference to one kind of record, unchanged, and nothing else.

    Nothing of the other side has to be there yet: it is named by its key.
    """

    target: str
    to: type[object] | str
    on_delete: OnDelete
    _written: Spelling = field(init=False, repr=False, compare=False)

    def __init__(
        self,
        target: str,
        written: type[Ref[R]],
        *,
        on_delete: OnDelete = OnDelete.RESTRICT,
    ) -> None:
        """Refuse a definition that makes no sense, also one made from data."""
        check_key(target)
        to = _stood_in(written)
        if to is None:
            raise DefinitionError(target, "must be written as Ref[...]")
        if type(on_delete) is not OnDelete:
            raise DefinitionError(target, "must have a supported rule for deleting")
        spelling = object.__new__(Spelling)
        object.__setattr__(spelling, "alias", written)
        object.__setattr__(self, "_written", spelling)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "to", to)
        object.__setattr__(self, "on_delete", on_delete)

    @property
    @override
    def value_type(self) -> type[object]:
        """The type of an accepted value."""
        return Ref

    @property
    @override
    def written_type(self) -> type[object]:
        """``Ref[...]`` as it was written."""
        return self._written.alias

    @override
    def validate(self, value: object) -> Accepted[Ref[R]] | Rejected[LinkFault]:
        """Say whether the value may be used, and if not, why."""
        if not self._is_ref(value):
            return absence(value)
        if value.target != self.target:
            return Rejected((WrongTarget(self.target),))
        return Accepted(value)

    def _is_ref(self, value: object) -> TypeGuard[Ref[R]]:
        # The class of its record can't be seen; the key is asked for above.
        return type(value) is Ref


def _is_nullable(kind: object) -> TypeGuard[Nullable[object, object]]:
    return type(kind) is Nullable


def _is_link(kind: object) -> TypeGuard[Pointer]:
    return type(kind) is Link


def _kind_of(member: Member) -> object:
    if not _is_member(member):
        setting = "member"
        raise DefinitionError(setting, "must be a Member")
    return member.field


def _is_member(member: object) -> bool:
    return type(member) is Member


def link_of(member: Member) -> Pointer | None:
    """Give the link of a member, also inside ``Nullable``; no kind is asked."""
    kind = _kind_of(member)
    inside = kind.field if _is_nullable(kind) else kind
    return inside if _is_link(inside) else None


def may_be_null(member: Member) -> bool:
    """Say whether the field of a member is a ``Nullable``; no kind is asked."""
    return _is_nullable(_kind_of(member))
