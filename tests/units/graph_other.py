"""Records of another Python module than the one of the graph's tests.

Their names are those of records there, which a quoted name must never mean.
"""

from functools import cache

from fixed import gives

from dotmac_core.declared import Declared, field
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref


@cache
def Node() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Node(Record):
            """Another node."""

            __qualname__ = "Node"

            at: Declared[int] = field(IntegerField())

        return Node

    return gives(build)


@cache
def Tag() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Tag(Record):
            """Another tag."""

            __qualname__ = "Tag"

            at: Declared[int] = field(IntegerField())

        return Tag

    return gives(build)


@cache
def Point() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Point(Record):
            """Another point."""

            __qualname__ = "Point"

            at: Declared[int] = field(IntegerField())

        return Point

    return gives(build)


@cache
def QuotesPoint() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class QuotesPoint(Record):
            """Means the ``Point`` of this module."""

            __qualname__ = "QuotesPoint"

            node: Declared[Ref["Point"] | None] = field(
                Nullable(Link("measure.point", Ref["Point"])), default=None
            )

        return QuotesPoint

    return gives(build)
