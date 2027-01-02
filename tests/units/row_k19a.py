"""K19a: the public calls, written by hand from docs/K19a-assembly.md."""

from collections.abc import Callable
from types import SimpleNamespace

from fixed import gives

from dotmac_core.assembly import Assembly
from dotmac_core.module import Module, Needs


def _row(
    module: str,
    members: dict[str, set[str]],
    how: dict[str, str],
    right: Callable[[SimpleNamespace], dict[str, tuple[object, dict[str, object]]]],
) -> SimpleNamespace:
    return SimpleNamespace(
        MODULE=f"dotmac_core.{module}",
        MEMBERS=members,
        HOW=how,
        world=world,
        right=right,
        __name__=module,
    )


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    needs = gives(Needs, module="measure", lowest=1, highest=1)
    one = gives(Module, name="sample", version=1, stores=False)
    enabled = frozenset({"sample"})
    made = gives(Assembly, (one,), enabled=enabled)
    return SimpleNamespace(needs=needs, module=one, assembly=made)


def _of_module(
    w: SimpleNamespace,
) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    return {
        "Needs": (
            Needs,
            {"module": "measure", "lowest": 1, "highest": 1, "optional": False},
        ),
        "Module": (
            Module,
            {
                "name": "sample",
                "version": 1,
                "stores": False,
                "needs": (w.needs,),
                "doctypes": (),
                "structures": (),
                "lives": (),
            },
        ),
    }


def _of_assembly(
    w: SimpleNamespace,
) -> dict[str, tuple[object, dict[str, object]]]:
    return {
        "Assembly": (
            Assembly,
            {"installed": (w.module,), "enabled": frozenset({"sample"})},
        ),
        "Assembly.presence": (
            gives(getattr, w.assembly, "presence"),
            {"module": "sample"},
        ),
    }


#: One table for each module, in the shape of the other rows.
ROWS = (
    _row(
        "module",
        {
            "Needs": {"module", "lowest", "highest", "optional"},
            "Module": {
                "name",
                "version",
                "stores",
                "needs",
                "doctypes",
                "structures",
                "lives",
            },
        },
        {
            "Needs": "*module *lowest *highest *optional=",
            "Module": "*name *version *stores *needs= *doctypes= *structures= *lives=",
        },
        _of_module,
    ),
    _row(
        "assembly",
        {
            "Presence": {"ABSENT", "INSTALLED", "ENABLED"},
            "Assembly": {"installed", "enabled", "graph", "presence"},
        },
        {"Assembly": "installed *enabled", "Assembly.presence": "module"},
        _of_assembly,
    ),
)
