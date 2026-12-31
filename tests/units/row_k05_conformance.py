"""K05.1c Proof from outside: the public call, by hand from the K05.1c paper."""

from types import SimpleNamespace

from fixed import gives

from dotmac_core.conformance import problems
from dotmac_core.text_field import TextField

MODULE = "dotmac_core.conformance"
#: Each public name and what it has.
MEMBERS = {"problems": set()}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {"problems": "kind *good *wrong *not_made_again="}


def world() -> SimpleNamespace:
    """The parts of the right call."""
    return SimpleNamespace(kind=gives(TextField, max_length=3))


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    given = {"kind": w.kind, "good": ("a",), "wrong": ("abcd",), "not_made_again": ()}
    return {"problems": (problems, given)}
