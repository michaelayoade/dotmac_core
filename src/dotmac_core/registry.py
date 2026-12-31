"""The DocTypes of one application, by owner, to be found by their key or class."""

from dataclasses import dataclass
from typing import TypeGuard, final

from dotmac_core.declared import check_name
from dotmac_core.doctype import AnyDocType, Defined, DocType, check_doctype
from dotmac_core.fields import (
    Accepted,
    DefinitionError,
    Rejected,
    is_class,
    shown,
)
from dotmac_core.schema import Record


@final
@dataclass(frozen=True, slots=True)
class UnknownDocType:
    """No DocType has this key; it is empty if what was asked wasn't text."""

    key: str


def _key_of(doctype: AnyDocType) -> str:
    return doctype.key


@final
@dataclass(frozen=True, slots=True)
class Owner:
    """Who brings DocTypes, and which: its name stands before the point in them."""

    name: str
    doctypes: tuple[AnyDocType, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a definition that makes no sense; keep the order of the keys."""
        check_name(self.name)
        rule = "must have a tuple of DocTypes"
        if type(self.doctypes) is not tuple:
            raise DefinitionError(self.name, rule)
        try:
            for one in self.doctypes:
                check_doctype(one)
        except DefinitionError:
            raise DefinitionError(self.name, rule) from None
        ordered = tuple(sorted(self.doctypes, key=_key_of))
        object.__setattr__(self, "doctypes", ordered)


def _name_of(owner: Owner) -> str:
    return owner.name


def _check_together(owners: tuple[Owner, ...]) -> None:
    """Refuse what can't stand side by side; ``owners`` are in order of name.

    The first fault is that of the lowest name and then of the lowest key, whatever
    order was given: so what is there twice is counted, not met a second time.
    """
    names = [owner.name for owner in owners]
    # By identity: a class may have no hash, or take another one for itself.
    keyed: dict[int, str] = {}
    for owner in owners:
        if names.count(owner.name) > 1:
            raise DefinitionError(owner.name, "must be an owner once")
        keys = [one.key for one in owner.doctypes]
        for one in owner.doctypes:
            if not one.key.startswith(f"{owner.name}."):
                raise DefinitionError(owner.name, f"must not own {one.key}")
            if keys.count(one.key) > 1:
                raise DefinitionError(one.key, "must be there once")
            # Any key met before is another: each is there once.
            if id(one.record) in keyed:
                rule = f"must have one key, not {keyed[id(one.record)]} and {one.key}"
                raise DefinitionError(one.record.__name__, rule)
            keyed[id(one.record)] = one.key


def _is_of[R: Record](doctype: AnyDocType, record: type[R]) -> TypeGuard[DocType[R]]:
    # Only a DocType is an ``AnyDocType``, and its record says which kind it is.
    return doctype.record is record


@final
@dataclass(frozen=True, slots=True)
class Registry:
    """The DocTypes of one application. Another composition is another registry."""

    owners: tuple[Owner, ...]

    def __post_init__(self) -> None:
        """Refuse what is no composition, and keep it in one order."""
        if type(self.owners) is not tuple or not all(
            type(owner) is Owner for owner in self.owners
        ):
            setting = "owners"
            raise DefinitionError(setting, "must be a tuple of owners")
        owners = tuple(sorted(self.owners, key=_name_of))
        _check_together(owners)
        object.__setattr__(self, "owners", owners)

    @property
    def doctypes(self) -> tuple[AnyDocType, ...]:
        """The DocTypes of every owner, in the order of the owners and their keys."""
        return tuple(one for owner in self.owners for one in owner.doctypes)

    def __getitem__[R: Record](self, record: type[R]) -> Defined[R]:
        """Give the kind of a class; one that isn't there is a program's mistake."""
        for one in self.doctypes:
            if _is_of(one, record):
                return Defined(one)
        name = shown(record.__name__ if is_class(record) else record)
        raise DefinitionError(name, "must be in the registry")

    def find(self, key: object) -> Accepted[AnyDocType] | Rejected[UnknownDocType]:
        """Answer a key from outside."""
        text = key if type(key) is str else ""
        for one in self.doctypes:
            if one.key == text:
                return Accepted(one)
        return Rejected((UnknownDocType(text),))
