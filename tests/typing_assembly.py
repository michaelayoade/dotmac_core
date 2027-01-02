"""An assembly of modules, as both type checkers see it."""

from enum import Enum
from typing import assert_type

from dotmac_core.assembly import Assembly, Presence
from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType, DocType, define
from dotmac_core.graph import Graph
from dotmac_core.integer_field import IntegerField
from dotmac_core.lifecycle import Life, Lifecycle, Move, NoLifecycle
from dotmac_core.link import Link
from dotmac_core.module import CUSTOM, KERNEL, Module, Needs
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Reverse, Structure


class Node(Record):
    """A node of ``sample``."""

    at: Declared[int] = field(IntegerField())


class State(Enum):
    """The states of a job."""

    NEW = "new"
    READY = "ready"


class Job(Record):
    """A job of ``sample``."""

    state: Declared[State] = field(ChoiceField(choices=State), default=State.NEW)


class Point(Record):
    """A point of ``measure``, on a node."""

    node: Declared[Ref[Node]] = field(Link("sample.node", Ref[Node]))


NODE = define("sample.node", 1, Node).doctype
POINT = define("measure.point", 1, Point).doctype
JOB = define("sample.job", 1, Job).doctype
# On a line of its own: mypy refuses it written directly inside ``lives=``.
LIFE = Lifecycle(
    JOB, Job.state, start=State.NEW, moves=(Move("ready", State.NEW, State.READY),)
)
NEEDS = Needs(module="measure", lowest=1, highest=2, optional=True)
SAMPLE = Module(
    name="sample",
    version=1,
    stores=True,
    doctypes=(NODE, JOB),
    lives=(NoLifecycle(NODE), LIFE),
    needs=(NEEDS,),
)
MEASURE = Module(
    name="measure",
    version=2,
    stores=True,
    doctypes=(POINT,),
    lives=(NoLifecycle(POINT),),
    needs=(Needs(module="sample", lowest=1, highest=1),),
    structures=(Reverse(NODE, "points", POINT, by=Point.node),),
)
MADE = Assembly((SAMPLE, MEASURE), enabled=frozenset({"sample", "measure"}))

custom: str = CUSTOM
kernel: str = KERNEL
assert_type(NEEDS.module, str)
assert_type(NEEDS.lowest, int)
assert_type(NEEDS.highest, int)
assert_type(NEEDS.optional, bool)
assert_type(SAMPLE.name, str)
assert_type(SAMPLE.version, int)
assert_type(SAMPLE.stores, bool)
assert_type(SAMPLE.needs, tuple[Needs, ...])
assert_type(SAMPLE.doctypes, tuple[AnyDocType, ...])
assert_type(SAMPLE.structures, tuple[Structure, ...])
assert_type(SAMPLE.lives, tuple[Life, ...])
assert_type(MADE.installed, tuple[Module, ...])
assert_type(MADE.enabled, tuple[Module, ...])
assert_type(MADE.graph, Graph)
assert_type(MADE.graph.registry[Node].doctype, DocType[Node])
assert_type(MADE.presence("sample"), Presence)
Assembly((), enabled=frozenset())
