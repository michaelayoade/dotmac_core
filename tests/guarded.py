"""What catches in the unit tests, and what stands in it (DEC-017).

Only two things catch: the helper of ``fixed.py``, which judges what it is handed
when it is handed it, and ``pytest.raises`` in a ``with``. Under that stands one
step with ready arguments, calling a name from outside the tests. This reads the
source against mistakes of an author, not against somebody who hides a catch.
"""

from __future__ import annotations

import ast
import builtins
from typing import Final

import ready

NOT_READY: Final = "only the helper and ``pytest.raises`` on one ready call catch"
CATCHES: Final = ("raises", "suppress")
#: The files of the tests, which a name under ``pytest.raises`` can't come from.
OWN: Final = ("test_", "fixed", "pickled", "outside", "ready")


def _raises(node: ast.AST) -> bool:
    match node:
        case ast.With(items=items):
            return any(
                isinstance(one.context_expr, ast.Call)
                and ast.unparse(one.context_expr.func) == "pytest.raises"
                for one in items
            )
        case _:
            return False


def _other_catch(node: ast.AST, blocks: set[ast.expr]) -> bool:
    """Say whether this could catch, or make a fixture, in a way not allowed."""
    match node:
        case ast.Attribute(attr=name) | ast.Name(id=name) if name in CATCHES:
            return node not in blocks
        case ast.Attribute(attr=name):
            return name == "getfixturevalue" or name.startswith("assertRaises")
        case ast.ImportFrom(module="pytest" | "contextlib", names=names):
            return any(one.name in CATCHES for one in names)
        case ast.FunctionDef(name="__exit__"):
            return True
        case (
            ast.Try(handlers=handlers, finalbody=lines)
            | ast.TryStar(handlers=handlers, finalbody=lines)
        ):
            leaving = (ast.Return, ast.Break, ast.Continue)
            walked = (one for line in lines for one in ast.walk(line))
            return bool(handlers) or any(isinstance(one, leaving) for one in walked)
        case _:
            return False


def _outside(tree: ast.Module) -> set[str]:
    """Give the names that this file takes from outside the tests, or Python's."""
    imported = {
        (one.asname or one.name).partition(".")[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        or (isinstance(node, ast.ImportFrom) and not str(node.module).startswith(OWN))
        for one in node.names
    }
    # A name that the file also gives to something of its own can't be told.
    own = {
        node.arg if isinstance(node, ast.arg) else node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.arg)
        or (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store))
    }
    return (imported | set(dir(builtins))) - own


def _stands(body: list[ast.stmt], tree: ast.Module) -> bool:
    """Say whether this can stand under ``pytest.raises``."""
    if len(body) != 1 or not ready.step(body[0]):
        return False
    match body[0]:
        case ast.ClassDef():
            return ready.declares(body[0], tree)
        case (
            ast.Expr(value=ast.Call(func=function))
            | ast.Assign(value=ast.Call(func=function))
        ):
            root: ast.expr = function
            while isinstance(root, ast.Attribute):
                root = root.value
            return isinstance(root, ast.Name) and root.id in _outside(tree)
        case _:
            return True


def _refused(tree: ast.Module) -> set[int]:
    blocks = {
        item.context_expr.func
        for node in ast.walk(tree)
        if isinstance(node, ast.With) and _raises(node)
        for item in node.items
        if isinstance(item.context_expr, ast.Call)
    }
    lines: set[int] = set()
    for node in ast.walk(tree):
        if _other_catch(node, blocks):
            lines.add(getattr(node, "lineno", 0))
        if (
            isinstance(node, ast.With)
            and _raises(node)
            and not _stands(node.body, tree)
        ):
            lines.add(node.body[0].lineno)
    return lines


def problems(files: dict[str, str]) -> list[str]:
    """Say where the unit tests catch otherwise. ``fixed.py`` is the helper."""
    return [
        f"{name}:{line}: {NOT_READY}"
        for name, text in sorted(files.items())
        if name != "fixed.py"
        for line in sorted(_refused(ast.parse(text)))
    ]
