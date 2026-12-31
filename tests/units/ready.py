"""One step with its arguments ready (DEC-017): the one rule, read in the source.

A failure in making an argument of what is caught looks like its answer. The
helper in ``fixed.py`` asks this of the function that it is handed, when it is
handed it; ``guarded.py`` asks it of what stands in ``pytest.raises``.
"""

import ast
import functools
import inspect
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Final

TESTS: Final = Path(__file__).resolve().parent.parent
FUNCTIONS: Final = (ast.FunctionDef, ast.AsyncFunctionDef)


def _ready(node: ast.expr | None) -> bool:
    """Say whether working this out runs nothing that could raise for a test."""
    match node:
        case None | ast.Name() | ast.Constant():
            parts: list[ast.expr | None] | None = []
        case ast.Attribute(value=one) | ast.Starred(value=one):
            parts = [one]
        case ast.UnaryOp(op=ast.USub(), operand=one):
            parts = [one]
        case ast.Tuple(elts=many) | ast.List(elts=many) | ast.Set(elts=many):
            parts = [*many]
        case ast.Dict(keys=keys, values=values):
            parts = [*keys, *values]
        case ast.Lambda(args=arguments):
            parts = [*arguments.defaults, *arguments.kw_defaults]
        case _:
            parts = None
    return parts is not None and all(map(_ready, parts))


def operation(node: ast.expr | None) -> bool:
    """Say whether this is one call, or one step like it, on what is ready."""
    match node:
        case ast.Call(func=function, args=args, keywords=keywords):
            parts = [function, *args, *(one.value for one in keywords)]
        case ast.Subscript(value=owner, slice=key):
            parts = [owner, key]
        case ast.Compare(left=left, comparators=[right]):
            parts = [left, right]
        case ast.BinOp(left=left, right=right):
            parts = [left, right]
        case _:
            return _ready(node)
    return all(map(_ready, parts))


def _target(node: ast.expr) -> bool:
    match node:
        case ast.Tuple(elts=many):
            return all(map(_target, many))
        case ast.Subscript(value=owner, slice=key):
            return _ready(owner) and _ready(key)
        case _:
            return _ready(node)


def step(line: ast.stmt) -> bool:
    """Say whether a statement is one ready call or declaration."""
    match line:
        case ast.Expr(value=value) | ast.Return(value=value):
            return operation(value)
        case ast.Assign(targets=targets, value=value):
            return all(map(_target, targets)) and operation(value)
        case ast.Delete(targets=targets):
            return all(map(_target, targets))
        case ast.ClassDef(bases=bases, keywords=keywords, decorator_list=marks):
            heads = [*bases, *(one.value for one in keywords)]
            return all(map(_ready, heads)) and all(map(operation, marks))
        case _:
            return isinstance(line, ast.Pass)


def _beside(line: ast.stmt) -> bool:
    """Say whether this can stand beside class statements and run nothing."""
    match line:
        case ast.Assign(targets=targets, value=value):
            return all(map(_target, targets)) and _ready(value)
        case ast.Return(value=value):
            return _ready(value)
        case ast.For(iter=many, body=body, orelse=[]):
            return _ready(many) and all(map(_beside, body))
        case _:
            return step(line)


def _one_step(function: ast.FunctionDef) -> bool:
    """Say whether a function is one step, or only declares classes."""
    lines = [
        line
        for line in function.body
        if not (isinstance(line, ast.Expr) and isinstance(line.value, ast.Constant))
    ]
    if any(isinstance(node, ast.ClassDef) for node in ast.walk(function)):
        return all(map(_beside, lines))
    if lines and isinstance(lines[-1], ast.Return) and _ready(lines[-1].value):
        lines = lines[:-1]
    return len(lines) <= 1 and all(map(step, lines))


def declares(node: ast.ClassDef, tree: ast.Module) -> bool:
    """Say whether its body calls only what a declaration is made with.

    ``field``, or a function of the same file that is itself one step, each with
    ready arguments; and Python's ``locals`` to say it another way.
    """
    fields = {"field"} | {
        one.asname
        for line in ast.walk(tree)
        if isinstance(line, ast.ImportFrom) and line.module == "dotmac_core.declared"
        for one in line.names
        if one.name == "field" and one.asname
    }
    steps = {
        one.name
        for one in ast.walk(tree)
        if isinstance(one, ast.FunctionDef) and _one_step(one)
    }

    def allowed(call: ast.Call) -> bool:
        match call.func:
            case ast.Name(id="locals"):
                return not call.args and not call.keywords
            case ast.Name(id=name) if name in fields | steps:
                return operation(call)
            case ast.Attribute(
                value=ast.Call(func=ast.Name(id="locals"), args=[]), attr="update"
            ):
                said = [*call.args, *(one.value for one in call.keywords)]
                return all(_ready(one) or isinstance(one, ast.Call) for one in said)
            case _:
                return False

    return all(
        allowed(call)
        for line in node.body
        if not isinstance(line, FUNCTIONS)
        for call in ast.walk(line)
        if isinstance(call, ast.Call)
    )


def _led_to(call: object) -> Iterator[types.FunctionType]:
    """Give the functions that calling this object runs first."""
    match call:
        case functools.partial():
            yield from _led_to(call.func)
        case types.MethodType():
            yield from _led_to(call.__func__)
        case types.FunctionType():
            yield call
            if hasattr(call, "__wrapped__"):
                yield from _led_to(inspect.unwrap(call))
        case type():
            for owner, name in (
                (type(call), "__call__"),
                (call, "__new__"),
                (call, "__init__"),
                (call, "__post_init__"),
            ):
                made: object = getattr(owner, name, None)
                if isinstance(made, types.FunctionType):
                    yield from _led_to(made)
        case _:
            own: object = getattr(type(call), "__call__", None)  # noqa: B004
            if isinstance(own, types.FunctionType):
                yield from _led_to(own)


@functools.cache
def _read(path: str) -> ast.Module:
    return ast.parse(Path(path).read_text(encoding="utf-8"))


@functools.cache
def _fits(code: types.CodeType) -> bool:
    """Say whether the source at the place of this code is one ready step."""
    if not Path(code.co_filename).is_relative_to(TESTS):
        return True
    tree = _read(code.co_filename)
    anonymous = code.co_name == "<lambda>"
    there = [
        node
        for node in ast.walk(tree)
        if (
            isinstance(node, ast.Lambda)
            and anonymous
            and node.lineno == code.co_firstlineno
        )
        or (
            isinstance(node, ast.FunctionDef)
            and node.name == code.co_name
            and min(one.lineno for one in (node, *node.decorator_list))
            == code.co_firstlineno
        )
    ]
    return bool(there) and all(
        operation(node.body)
        if isinstance(node, ast.Lambda)
        else _one_step(node)
        and all(
            declares(one, tree)
            for one in ast.walk(node)
            if isinstance(one, ast.ClassDef)
        )
        for node in there
    )


def judge(call: object) -> None:
    """Refuse, with no assertion, what would be more than one ready call."""
    for function in _led_to(call):
        code = function.__code__
        if not _fits(code):
            place = f"{Path(code.co_filename).name}:{code.co_firstlineno}"
            message = f"not one ready call: {code.co_name} at {place}"
            raise TypeError(message)
