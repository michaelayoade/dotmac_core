"""One shape for the public calls of a row: its table is written from its paper.

A row's table (``row_*.py``) gives ``MODULE``, ``MEMBERS``, ``HOW``, ``world`` and
``right``; the questions in ``test_rows.py`` are the same for every row.
"""

import inspect
from collections.abc import Callable

#: A parameter as ``HOW`` writes it: ``name`` by place or by name, ``/name`` by place
#: only, ``*name`` by name only; ``=`` after it, if it may be left out.
MARKS = {
    inspect.Parameter.POSITIONAL_ONLY: "/",
    inspect.Parameter.POSITIONAL_OR_KEYWORD: "",
    inspect.Parameter.KEYWORD_ONLY: "*",
    inspect.Parameter.VAR_POSITIONAL: "**args:",
    inspect.Parameter.VAR_KEYWORD: "**kwargs:",
}


def how(call: Callable[..., object]) -> str:
    """Write the signature of a call as the tables do."""
    return " ".join(
        MARKS[one.kind] + one.name + ("" if one.default is one.empty else "=")
        for one in inspect.signature(call).parameters.values()
    )


def public(module: object) -> dict[str, set[str]]:
    """Each class and function that the module makes public, with its members."""
    return {
        name: {
            one
            for one in (vars(value) if isinstance(value, type) else ())
            if not one.startswith("_") or one == "__getitem__"
        }
        for name, value in vars(module).items()
        if not name.startswith("_")
        and getattr(value, "__module__", None) == module.__name__
    }
