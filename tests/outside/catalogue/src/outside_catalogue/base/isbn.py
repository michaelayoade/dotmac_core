"""A kind of field from outside the core: a book number, digits only."""

from dataclasses import dataclass
from typing import final, override

from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence


@final
@dataclass(frozen=True, slots=True)
class NotIsbn:
    pass


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class IsbnField(FieldType[str, Absence | NotIsbn]):
    digits: int = 13

    @property
    @override
    def value_type(self) -> type[str]:
        return str

    @override
    def validate(self, value: object) -> Accepted[str] | Rejected[Absence | NotIsbn]:
        if type(value) is not str:
            return absence(value)
        if len(value) != self.digits or not (value.isascii() and value.isdigit()):
            return Rejected((NotIsbn(),))
        return Accepted(value)
