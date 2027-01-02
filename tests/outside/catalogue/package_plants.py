"""Plant mistakes in a copy of the installed package, and say which cases notice each.

    python package_plants.py WORKFOLDER

Run from this folder, with dotmac-core and outside-catalogue installed. Each mistake is
code appended to a module of a copy of the package; it uses public names only. The copy
comes first on the path of a child process, which runs every row, every refusal, the
recovery and the page's examples, each on its own. Nothing is deleted: WORKFOLDER keeps
the copies. For each mistake that no case of the consumer notices, a probe shows that it
is there: false on the unplanted copy, true on the planted one. Ends with 1 if the
unplanted copy does not pass everything or a probe does not tell the two apart.
"""

import contextlib
import importlib.metadata
import io
import os
import re
import runpy
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from collections.abc import Callable
from enum import Enum
from functools import partial
from pathlib import Path

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import DefinitionError, Rejected
from dotmac_core.graph import Graph
from dotmac_core.lifecycle import Blocked, Lifecycle, Move
from dotmac_core.link import Link
from dotmac_core.nullable import Nullable
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField

HERE = Path(__file__).parent

# name -> (module that gets the code, the code)
PLANTS: dict[str, tuple[str, str]] = {
    "needs-ignored": (
        "lifecycle",
        """
_after = Lifecycle.after
def _planted(self, code, now, met=frozenset()):
    every = frozenset(need for move in self.moves for need in move.needs)
    return _after(self, code, now, every)
Lifecycle.after = _planted
""",
    ),
    "one-need-only": (
        "lifecycle",
        """
_after = Lifecycle.after
def _planted(self, code, now, met=frozenset()):
    answer = _after(self, code, now, met)
    errors = getattr(answer, "errors", ())
    if errors and type(errors[0]) is Blocked:
        return type(answer)((Blocked(errors[0].needs[:1]),))
    return answer
Lifecycle.after = _planted
""",
    ),
    "wrong-move-fault": (
        "lifecycle",
        """
_after = Lifecycle.after
def _planted(self, code, now, met=frozenset()):
    answer = _after(self, code, now, met)
    errors = getattr(answer, "errors", ())
    if errors and type(errors[0]) is NotFromHere:
        return type(answer)((UnknownMove(),))
    return answer
Lifecycle.after = _planted
""",
    ),
    "version-stays": (
        "snapshot",
        """
_next = Snapshot.next
def _planted(self, record):
    answer = _next(self, record)
    object.__setattr__(answer, "version", self.version)
    return answer
Snapshot.next = _planted
""",
    ),
    "unknown-names-dropped": (
        "record",
        """
_record_from = record_from
def record_from(record, given, schema=None):
    if type(given) is dict:
        from dotmac_core.schema import schema_of
        known = {one.key for one in (schema or schema_of(record)).members}
        given = {key: value for key, value in given.items() if key in known}
    return _record_from(record, given, schema)
""",
    ),
    "inactive-dropped": (
        "graph",
        """
_init = Graph.__init__
def _planted(self, *args, **kwargs):
    _init(self, *args, **kwargs)
    object.__setattr__(self, "inactive", ())
Graph.__init__ = _planted
""",
    ),
    "misspelt-is-absent": (
        "graph",
        """
_init = Graph.__init__
def _planted(self, registry, structures=(), may_be_absent=frozenset()):
    from dotmac_core.link import link_of
    there = {owner.name for owner in registry.owners}
    named = set()
    for doctype in registry.doctypes:
        for member in doctype.schema.members:
            link = link_of(member)
            if link is not None:
                named.add(link.target.split(".")[0])
    if type(may_be_absent) is frozenset:
        may_be_absent = may_be_absent | frozenset(named - there)
    _init(self, registry, structures, may_be_absent)
Graph.__init__ = _planted
""",
    ),
    "pointing-to-short": (
        "graph",
        """
_pointing_to = Graph.pointing_to
def _planted(self, doctype):
    return _pointing_to(self, doctype)[:-1]
Graph.pointing_to = _planted
""",
    ),
    "way-back-unprefixed": (
        "graph",
        """
_init = Graph.__init__
def _planted(self, *args, **kwargs):
    _init(self, *args, **kwargs)
    for one in (*self.links, *self.inactive):
        object.__setattr__(one, "reverse", one.reverse.rsplit(".", 1)[-1])
Graph.__init__ = _planted
""",
    ),
    "graphs-all-equal": (
        "graph",
        """
Graph.__eq__ = lambda self, other: type(other) is Graph
Graph.__hash__ = lambda self: 0
""",
    ),
    "find-raises": (
        "registry",
        """
_find = Registry.find
def _planted(self, key):
    answer = _find(self, key)
    if not hasattr(answer, "value"):
        raise KeyError(key)
    return answer
Registry.find = _planted
""",
    ),
    "constraint-lost": (
        "description",
        """
_constraints_of = constraints_of
def constraints_of(member):
    return _constraints_of(member)[:1]
""",
    ),
    "names-lost": (
        "fields",
        """
DefinitionError.__str__ = lambda self: self.setting + ": is wrong"
""",
    ),
    "check-alone-accepts": (
        "graph",
        """
import dotmac_core.structure as _structure
_structure.check_structures = lambda structures: None
""",
    ),
    "tenant-field-taken": (
        "doctype",
        """
_define = define
def define(key, revision, record, *, schema=None):
    try:
        return _define(key, revision, record, schema=schema)
    except Exception:
        from dotmac_core.declared import Declared, field
        from dotmac_core.schema import Record, schema_of
        from dotmac_core.text_field import TextField
        if "tenant" not in {one.key for one in schema_of(record).members}:
            raise
        class Other(Record):
            name: Declared[str] = field(TextField(max_length=9))
        return _define(key, revision, Other)
""",
    ),
    "start-not-default": (
        "lifecycle",
        """
_init = Lifecycle.__init__
def _planted(self, doctype, state, *, start, moves):
    try:
        _init(self, doctype, state, start=start, moves=moves)
    except Exception as error:
        if "default" not in str(error):
            raise
        for other in type(start):
            try:
                _init(self, doctype, state, start=other, moves=moves)
            except Exception:
                continue
            object.__setattr__(self, "start", start)
            return
        raise error
Lifecycle.__init__ = _planted
""",
    ),
}


def noticed(copy: Path, work: Path) -> None:
    """In the child: run every case on its own and print those that fail."""
    sys.path.insert(0, str(HERE))
    import dotmac_core

    file: str | None = getattr(dotmac_core, "__file__", None)
    if file is None or not Path(file).is_relative_to(copy):
        sys.exit("the planted copy is not the package in use")
    failed: list[str] = []

    def case(name: str, run: Callable[[], object]) -> None:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                run()
        except Exception:
            failed.append(name)

    def rows_and_refusals() -> None:
        import app
        import refusals
        from common import STRUCTURES
        from outside_catalogue.assembly import HERE as ASSEMBLED

        graph = Graph(ASSEMBLED, STRUCTURES)
        for name in (
            "types identity links rows tree authors order left_out never_seen lifecycle"
        ).split():
            show: Callable[..., None] = getattr(app, f"show_{name}")
            takes_graph = name in ("links", "rows", "tree", "order", "left_out")
            case(name, partial(show, graph) if takes_graph else show)
        for name in (
            "two_owners owner_circle unknown_target wrong_revision not_there "
            "other_class dangling_way_back conflicting_moves required_left_out "
            "twice_there default_left_out same_way_back two_ways_back "
            "way_back_is_field hidden_reference"
        ).split():
            refuse: Callable[..., None] = getattr(refusals, f"refuse_{name}")
            case(name, partial(refuse, graph))

    case("the application does not load", rows_and_refusals)
    case("recovery", lambda: runpy.run_path(str(HERE / "recovery.py"), {}, "__main__"))
    metadata = importlib.metadata.distribution("dotmac-core").read_text("METADATA")
    blocks: list[str] = re.findall(
        r"^```python\n(.*?)^```", metadata or "", re.M | re.S
    )
    if not blocks:
        sys.exit("the installed package carries no page with examples")
    page = work / "page_examples.py"
    page.write_text("\n".join(blocks))
    case("page examples", lambda: runpy.run_path(str(page), {}, "__main__"))
    print(", ".join(failed) or "-")


class Bare(Record):
    near: Declared[Ref[Record] | None] = field(
        Nullable(Link("nowhere.thing", Ref[Record])), default=None
    )


class Tenanted(Record):
    tenant: Declared[str] = field(TextField(max_length=9))


class Step(Enum):
    ONE = "one"
    TWO = "two"


class Walk(Record):
    step: Declared[Step] = field(ChoiceField(choices=Step), default=Step.ONE)


def accepted(declare: Callable[[], object]) -> bool:
    try:
        declare()
    except DefinitionError:
        return False
    return True


def one_need_only() -> bool:
    walk = define("probe.walk", 1, Walk).doctype
    move = Move("go", Step.ONE, Step.TWO, needs=("a", "b"))
    life = Lifecycle(walk, Walk.step, start=Step.ONE, moves=(move,))
    return life.after("go", Step.ONE) != Rejected((Blocked(("a", "b")),))


def misspelt_is_absent() -> bool:
    bare = define("probe.bare", 1, Bare).doctype
    return accepted(lambda: Graph(Registry((Owner("probe", (bare,)),))))


def graphs_all_equal() -> bool:
    bare = define("probe.bare", 1, Bare).doctype
    here = Registry((Owner("probe", (bare,)),))
    absent = frozenset({"nowhere"})
    return Graph(here, may_be_absent=absent) == Graph(Registry(()))


def tenant_field_taken() -> bool:
    return accepted(lambda: define("probe.tenanted", 1, Tenanted))


def start_not_default() -> bool:
    walk = define("probe.walk", 1, Walk).doctype
    move = Move("go", Step.TWO, Step.ONE)
    return accepted(lambda: Lifecycle(walk, Walk.step, start=Step.TWO, moves=(move,)))


PROBES: dict[str, Callable[[], bool]] = {
    "one-need-only": one_need_only,
    "misspelt-is-absent": misspelt_is_absent,
    "graphs-all-equal": graphs_all_equal,
    "tenant-field-taken": tenant_field_taken,
    "start-not-default": start_not_default,
}


def run_copy(
    work: Path, name: str, plant: tuple[str, str] | None, probe: str = ""
) -> str:
    folder = Path(tempfile.mkdtemp(prefix=f"{name}-", dir=work))
    shutil.copytree(
        Path(sysconfig.get_path("purelib")) / "dotmac_core",
        folder / "dotmac_core",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    if plant is not None:
        module, code = plant
        with (folder / "dotmac_core" / f"{module}.py").open("a") as handle:
            handle.write(code)
    done = subprocess.run(
        [sys.executable, __file__, "--child", str(folder), probe],
        cwd=HERE,
        env={**os.environ, "PYTHONPATH": str(folder), "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        last = done.stderr.strip().splitlines()[-1:]
        return f"CHILD ENDED {done.returncode}: {last}"
    return done.stdout.strip()


def main() -> int:
    if sys.argv[1:2] == ["--child"]:
        copy = Path(sys.argv[2])
        if sys.argv[3]:
            print(PROBES[sys.argv[3]]())
        else:
            noticed(copy, copy)
        return 0
    work = Path(sys.argv[1]).resolve()
    control = run_copy(work, "unplanted", None)
    print(f"unplanted | {control}")
    count = 0
    for name, plant in PLANTS.items():
        answer = run_copy(work, name, plant)
        by_cases = [one for one in answer.split(", ") if one not in ("-", "")]
        own = [one for one in by_cases if one != "page examples"]
        count += bool(own)
        print(f"{name} | {answer}")
    print(f"noticed by a case of the consumer: {count} of {len(PLANTS)}")
    sound = control == "-"
    for name in PROBES:
        clean = run_copy(work, "clean", None, name)
        planted = run_copy(work, name, PLANTS[name], name)
        sound = sound and (clean, planted) == ("False", "True")
        print(f"probe {name}: unplanted {clean}, planted {planted}")
    return 0 if sound else 1


if __name__ == "__main__":
    sys.exit(main())
