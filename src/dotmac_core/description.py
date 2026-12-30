"""What a kind of record holds, read in one place."""

from dataclasses import Field, dataclass, fields
from typing import TypeGuard, final, override

from dotmac_core.doctype import AnyDocType, check_doctype
from dotmac_core.fields import DefinitionError, KeepsIdentity, shown
from dotmac_core.same import Data, is_data, is_same, part_of
from dotmac_core.schema import Member
from dotmac_core.snapshot import BESIDE
from dotmac_core.unchangeable import cannot_change


@final
@dataclass(frozen=True, slots=True)
class Constraint(KeepsIdentity):
    """One setting of a field: its name and its value."""

    name: str
    value: object

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense, also one made from data."""
        if type(self.name) is not str or not self.name.isidentifier():
            raise DefinitionError(shown(self.name), "must be a name")
        if not cannot_change(self.value):
            raise DefinitionError(self.name, "must have a value that can't change")

    @override
    def __eq__(self, other: object) -> bool:
        """Compare name and value, and the value by what a field may tell apart."""
        return (
            _is_constraint(other)
            and self.name == other.name
            and is_same(self.value, other.value)
        )

    @override
    def __hash__(self) -> int:
        """Agree with what is equal."""
        return hash(self.name)

    @override
    def __repr__(self) -> str:
        """Show the name only: Python can't show every value."""
        return f"Constraint({self.name})"


def _is_constraint(value: object) -> TypeGuard[Constraint]:
    return type(value) is Constraint


def _check_member(member: object) -> None:
    if type(member) is not Member:
        setting = "member"
        raise DefinitionError(setting, "must be a Member")


def _settings(kind: Data) -> tuple[str, ...]:
    parts: tuple[Field[object], ...] = fields(kind)
    return tuple(one.name for one in parts if not one.name.startswith("_"))


def constraints_of(member: Member) -> tuple[Constraint, ...]:
    """Give the settings of a field, without the parts around it."""
    _check_member(member)
    return tuple(
        Constraint(name, part_of(kind, name))
        for kind in (member.basic,)
        if is_data(kind)  # every kind is one
        for name in _settings(kind)
    )


@final
@dataclass(frozen=True, slots=True)
class Description:
    """What a DocType holds. Nothing is said to it, and nothing is copied."""

    doctype: AnyDocType

    def __post_init__(self) -> None:
        """Refuse what is no kind of record."""
        check_doctype(self.doctype)

    @property
    def fields(self) -> tuple[Member, ...]:
        """What may be said: the members of the schema."""
        return self.doctype.schema.members

    @property
    def beside(self) -> tuple[Member, ...]:
        """What only the application says, beside a record."""
        return BESIDE.members

    @override
    def __repr__(self) -> str:
        """Show which kind: a default may be a company's own."""
        revision = shown(self.doctype.revision)
        return f"Description({self.doctype.key}, revision {revision})"
