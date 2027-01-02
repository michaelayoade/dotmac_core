"""What the cases of K19a are made of (``docs/kernel-plan/evidence/K19a-cases.md``).

Each module is made once, through ``gives``; each assembly by ``assembly_of``, so that
a later row that adds an argument changes one line.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from functools import cache
from typing import override
from uuid import UUID

from fixed import gives, said

from dotmac_core.assembly import Assembly
from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, define
from dotmac_core.fields import Absence, Accepted, FieldType, Rejected, absence
from dotmac_core.integer_field import IntegerField
from dotmac_core.lifecycle import Lifecycle, Move, NoLifecycle
from dotmac_core.link import Link
from dotmac_core.module import Module, Needs
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record, schema_of
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Reverse, Tree
from dotmac_core.text_field import TextField


def told(where: str, rule: str) -> str:
    return f"DefinitionError: {where}: {rule}"


def not_a_name(text: str) -> str:
    return told(text, "must be ASCII letters, digits and _, starting with a letter")


def kept_name(name: str) -> str:
    return told(name, "must not be the name of a module")


# Records, each made once.


@cache
def Node() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Node(Record):
            name: Declared[str] = field(TextField(max_length=20))

        return Node

    return gives(build)


@cache
def NodeUp() -> type[Record]:  # noqa: N802  # another ``Node``, with a link to itself
    def build() -> type[Record]:
        class Node(Record):
            name: Declared[str] = field(TextField(max_length=20))
            up: Declared[Ref["Node"] | None] = field(
                Nullable(Link("sample.node", Ref["Node"])), default=None
            )

        return Node

    return gives(build)


@cache
def NodeSized() -> type[Record]:  # noqa: N802  # the second author's ``Node``
    def build() -> type[Record]:
        class Node(Record):
            size: Declared[int] = field(IntegerField())

        return Node

    return gives(build)


@cache
def LastNode() -> type[Record]:  # noqa: N802  # ``Node`` of sample+last
    def build() -> type[Record]:
        class Node(Record):
            last: Declared[Ref[Record] | None] = field(
                Nullable(Link("measure.point", Ref[Record])), default=None
            )

        return Node

    return gives(build)


@cache
def Point() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Point(Record):
            node: Declared[Ref[Record]] = field(Link("sample.node", Ref[Record]))

        return Point

    return gives(build)


@cache
def PlainPoint() -> type[Record]:  # noqa: N802  # a ``Point`` without a link
    def build() -> type[Record]:
        class Point(Record):
            at: Declared[int] = field(IntegerField())

        return Point

    return gives(build)


@cache
def Thing() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Thing(Record):
            name: Declared[str] = field(TextField(max_length=20))

        return Thing

    return gives(build)


@cache
def Mark(owner: str) -> type[Record]:  # noqa: N802  # two strangers, each a ``Mark``
    del owner  # it only makes a second class of the same name
    of_node = Node()

    def build() -> type[Record]:
        class Mark(Record):
            node: Declared[Ref[of_node]] = field(Link("sample.node", Ref[of_node]))

        return Mark

    return gives(build)


@cache
def Li() -> type[Record]:  # noqa: N802  # the name it has
    of_node = Node()

    def build() -> type[Record]:
        class Li(Record):
            node: Declared[Ref[of_node]] = field(Link("sample.node", Ref[of_node]))
            place: Declared[int] = field(IntegerField())

        return Li

    return gives(build)


@cache
def Tr() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Tr(Record):
            up: Declared[Ref["Tr"] | None] = field(
                Nullable(Link("sample.tr", Ref["Tr"])), default=None
            )

        return Tr

    return gives(build)


@cache
def Two() -> type[Record]:  # noqa: N802  # a tree by either of two links
    def build() -> type[Record]:
        class Two(Record):
            a_up: Declared[Ref["Two"] | None] = field(
                Nullable(Link("sample.two", Ref["Two"])), default=None
            )
            b_up: Declared[Ref["Two"] | None] = field(
                Nullable(Link("sample.two", Ref["Two"])), default=None
            )

        return Two

    return gives(build)


@cache
def Lower() -> type[Record]:  # noqa: N802  # ``sample.a``: to the higher target
    of_target = PlainPoint()

    def build() -> type[Record]:
        class Lower(Record):
            b_link: Declared[Ref[of_target]] = field(Link("sample.z", Ref[of_target]))
            b_place: Declared[int] = field(IntegerField())

        return Lower

    return gives(build)


@cache
def Upper() -> type[Record]:  # noqa: N802  # ``sample.b``: to the lower target
    of_target = Thing()

    def build() -> type[Record]:
        class Upper(Record):
            a_link: Declared[Ref[of_target]] = field(Link("sample.y", Ref[of_target]))
            a_place: Declared[int] = field(IntegerField())

        return Upper

    return gives(build)


@cache
def Row() -> type[Record]:  # noqa: N802  # rows with two fields for an order
    of_node = Node()

    def build() -> type[Record]:
        class Row(Record):
            node: Declared[Ref[of_node]] = field(Link("sample.node", Ref[of_node]))
            a_place: Declared[int] = field(IntegerField())
            b_place: Declared[int] = field(IntegerField())

        return Row

    return gives(build)


@cache
def Extra() -> type[Record]:  # noqa: N802  # what another source adds
    def build() -> type[Record]:
        class Extra(Record):
            extra: Declared[int] = field(IntegerField(), default=1)

        return Extra

    return gives(build)


#: A field as a record says it: its name, the written type, the kind, the default.
type Spec = tuple[str, object, object, dict[str, object]]


def record_with(*specs: Spec, qualname: str = "build.<locals>.Made") -> type[Record]:
    """A record with one to three fields, each declared in its class statement."""
    first, second, third = (*specs, None, None)[:3]
    notes = {name: Declared[written] for name, written, _, _ in specs}

    def build() -> type[Record]:
        class Made(Record):
            __qualname__ = qualname
            __annotations__ = notes
            locals()[first[0]] = field(first[2], **first[3])
            if second:
                locals()[second[0]] = field(second[2], **second[3])
            if third:
                locals()[third[0]] = field(third[2], **third[3])

        return Made

    return gives(build)


# DocTypes.


@cache
def kind(key: str, record: type[Record], revision: int = 1) -> AnyDocType:
    return gives(define, key, revision, record).doctype


def remade(key: str, record: type[Record], revision: int = 1) -> AnyDocType:
    """An equal DocType made a second time, in an object of its own."""
    return gives(define, key, revision, record).doctype


def extended(
    key: str, record: type[Record], *sources: str, revision: int = 1
) -> AnyDocType:
    """A DocType as an application extended it, with a field of each source."""

    def build() -> AnyDocType:
        schema = schema_of(record)
        for source in sources:
            schema = schema.extended(source, schema_of(Extra()))
        return define(key, revision, record, schema=schema).doctype

    return gives(build)


# Lifecycles.


class State(Enum):
    NEW = "new"
    READY = "ready"


@cache
def Job() -> type[Record]:  # noqa: N802  # the name it has
    def build() -> type[Record]:
        class Job(Record):
            state: Declared[State] = field(
                ChoiceField(choices=State), default=State.NEW
            )

        return Job

    return gives(build)


def life(doctype: AnyDocType, code: str = "ready") -> object:
    move = gives(Move, code, State.NEW, State.READY)
    return gives(Lifecycle, doctype, Job().state, start=State.NEW, moves=(move,))


def no_life(doctype: AnyDocType) -> object:
    return gives(NoLifecycle, doctype)


# Needs and modules.


def need(
    module: str, lowest: int = 1, highest: int | None = None, *, optional: bool = False
) -> Needs:
    top = lowest if highest is None else highest
    return gives(Needs, module=module, lowest=lowest, highest=top, optional=optional)


def parts(name: str, *doctypes: AnyDocType, **given: object) -> dict[str, object]:
    """The arguments of a module that brings these, each with its ``NoLifecycle``."""
    lives = given.get("lives")
    if lives is None:
        lives = tuple(no_life(one) for one in doctypes)
    said_already = {"version": 1, "stores": True, "needs": (), "structures": ()}
    return {
        "name": name,
        **said_already,
        **given,
        "doctypes": doctypes,
        "lives": lives,
    }


def module(name: str, *doctypes: AnyDocType, **given: object) -> Module:
    return gives(Module, **parts(name, *doctypes, **given))


def declared(name: str, *doctypes: AnyDocType, **given: object) -> str:
    """What declaring such a module says."""
    return said(Module, **parts(name, *doctypes, **given))


def bare(name: str, *needs: Needs, version: int = 1) -> Module:
    return module(name, needs=needs, version=version, stores=False)


# The modules of the table "What the cases are made of".


@cache
def node_kind() -> AnyDocType:
    return kind("sample.node", Node())


@cache
def sample(version: int = 1) -> Module:
    return module("sample", node_kind(), version=version)


@cache
def sample_last(lowest: int = 1, highest: int = 2) -> Module:
    wanted = need("measure", lowest, highest, optional=True)
    return module("sample", kind("sample.node", LastNode()), needs=(wanted,))


@cache
def point_kind() -> AnyDocType:
    return kind("measure.point", Point())


@cache
def measure() -> Module:
    return module("measure", point_kind(), version=2, needs=(need("sample", 1, 1),))


@cache
def separate() -> Module:
    return module("separate", kind("separate.thing", Thing()))


@cache
def mark_kind(owner: str) -> AnyDocType:
    return kind(f"{owner}.mark", Mark(owner))


def way(doctype: AnyDocType, name: str, source: AnyDocType, by: object) -> Reverse:
    return gives(Reverse, doctype, name, source, by=by)


@cache
def stranger(owner: str, lowest: int = 1, highest: int = 1) -> Module:
    """``alpha`` and ``beta``: a ``mark`` that points to ``sample.node``."""
    notes = way(node_kind(), "notes", mark_kind(owner), Mark(owner).node)
    return module(
        owner,
        mark_kind(owner),
        needs=(need("sample", lowest, highest),),
        structures=(notes,),
    )


@cache
def rows_kinds() -> tuple[AnyDocType, AnyDocType, AnyDocType]:
    return (node_kind(), kind("sample.li", Li()), kind("sample.tr", Tr()))


def rows_structures() -> tuple[object, object, object]:
    node, li, tr = rows_kinds()
    owned = gives(Owned, li, by=Li().node, order=Li().place)
    tree = gives(Tree, tr, by=Tr().up)
    return owned, way(node, "lis", li, Li().node), tree


# Assemblies.


def names_on(installed: tuple[Module, ...], on: object) -> frozenset[str]:
    if on is None:
        return frozenset(one.name for one in installed)
    return frozenset(on)


def assembly_of(installed: object, enabled: object) -> Assembly:
    """The one place where an assembly of a test is made."""
    return Assembly(installed, enabled=enabled)


def assembled(*installed: Module, on: object = None) -> Assembly:
    return gives(assembly_of, installed, names_on(installed, on))


def refusal(*installed: Module, on: object = None) -> str:
    return said(assembly_of, installed, names_on(installed, on))


def answer(made: Assembly) -> dict[str, tuple[object, ...]]:
    """What a case calls an answer: the parts that are not empty."""

    def read_all() -> dict[str, tuple[object, ...]]:
        graph = made.graph
        all_parts = {
            "installed": tuple(one.name for one in made.installed),
            "enabled": tuple(one.name for one in made.enabled),
            "keys": tuple(one.key for one in graph.registry.doctypes),
            "links": tuple((one.start.key, one.by, one.end.key) for one in graph.links),
            "inactive": tuple(
                (one.start.key, one.by, one.target) for one in graph.inactive
            ),
        }
        return {name: part for name, part in all_parts.items() if part}

    return gives(read_all)


def a4() -> Assembly:
    return assembled(sample_last())


def a5() -> Assembly:
    return assembled(sample_last(), measure(), on={"sample"})


def a6() -> Assembly:
    return assembled(sample_last(), measure())


def a22() -> Assembly:
    """A2 of a second author: the same name, key and revision, another class."""
    return assembled(module("sample", kind("sample.node", NodeSized())))


# References that are no ``Link``, and the kinds that hold them.


@dataclass(frozen=True)
class Pointing(FieldType[Ref[Record], Absence]):
    """A kind from outside with references as its values: it is no ``Link``."""

    @property
    @override
    def value_type(self) -> type[Ref[Record]]:
        return Ref

    @property
    @override
    def written_type(self) -> type[object]:
        return Ref[Record]

    @override
    def validate(self, value: object) -> Accepted[Ref[Record]] | Rejected[Absence]:
        return Accepted(value) if type(value) is Ref else absence(value)


@dataclass(frozen=True)
class Several(FieldType[tuple[Ref[Record], ...], Absence]):
    """References deeper inside a value: the named limit."""

    @property
    @override
    def value_type(self) -> type[tuple[Ref[Record], ...]]:
        return tuple

    @property
    @override
    def written_type(self) -> type[object]:
        return tuple[Ref[Record], ...]

    @override
    def validate(
        self, value: object
    ) -> Accepted[tuple[Ref[Record], ...]] | Rejected[Absence]:
        return Accepted(value) if type(value) is tuple else absence(value)


def a_reference(doctype: AnyDocType) -> object:
    return gives(Ref, doctype, UUID(int=1))


@cache
def misspelt() -> Module:
    """``measure`` with an optional link to ``sample.nod`` (A16, A50)."""

    def build() -> type[Record]:
        class Point(Record):
            x: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.nod", Ref[Record])), default=None
            )

        return Point

    wanted = need("sample", optional=True)
    return module("measure", kind("measure.point", gives(build)), needs=(wanted,))


def declared_again() -> Module:
    return module("measure", point_kind(), version=2, needs=(need("sample"),))


def refused_by_2a() -> str:
    return refusal(sample(), on={"sample", "measur"})


def refused_by_3a() -> str:
    return refusal(measure())


def refused_by_6() -> str:
    return refusal(sample(), misspelt())


def refused_when_declared() -> str:
    return declared("sample", node_kind(), lives=())


#: The nine steps of A105.
STEPS: dict[str, Callable[[], object]] = {
    "a4": a4,
    "a5": a5,
    "a6": a6,
    "a22": a22,
    "2a": refused_by_2a,
    "3a": refused_by_3a,
    "6": refused_by_6,
    "again": declared_again,
    "declared": refused_when_declared,
}
