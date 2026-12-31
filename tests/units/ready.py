"""One step with its arguments ready (DEC-017): the one rule, read in the source.

A failure in making an argument of what is caught looks like its answer. The
helper in ``fixed.py`` asks this, when it has caught something, of every function
of the tests that was running; ``guarded.py`` asks it of what stands in
``pytest.raises``. The running ones are read from the exception itself, up to the
first frame of the program: what the program calls back is the program running.
Python's library and generated code are passed over.

It guards against a mistake of an author, not against somebody who hides a catch.
Two cases are accepted, since no frame or line tells them apart:

- a failure in C leaves no frame, so a lazy argument whose function is not of the
  tests, such as ``sorted(map(int, ["x"]))``, fails as the call's own;
- a one-step function that calls itself fits each time it ran.
"""

import ast
import functools
import types
from pathlib import Path
from typing import Final

import dotmac_core

TESTS: Final = Path(__file__).resolve().parent.parent
#: Where the program that is tested really is, installed or not.
PROGRAM: Final = Path(dotmac_core.__file__).resolve().parent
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


@functools.cache
def _read(path: str) -> ast.Module:
    return ast.parse(Path(path).read_text(encoding="utf-8"))


@functools.cache
def _fits(code: types.CodeType) -> bool:
    """Say whether the source at the place of this code is one ready step.

    Of a class body, whether it calls only what a declaration is made with.
    What can't be placed or read doesn't fit.
    """
    tree = _read(code.co_filename)
    there = [
        node
        for node in ast.walk(tree)
        if (
            isinstance(node, ast.Lambda)
            and code.co_name == "<lambda>"
            and node.lineno == code.co_firstlineno
        )
        or (
            isinstance(node, (ast.FunctionDef, ast.ClassDef))
            and node.name == code.co_name
            and min(one.lineno for one in (node, *node.decorator_list))
            == code.co_firstlineno
        )
    ]
    return bool(there) and all(
        operation(node.body)
        if isinstance(node, ast.Lambda)
        else declares(node, tree)
        if isinstance(node, ast.ClassDef)
        else _one_step(node)
        for node in there
    )


def judge(raised: BaseException) -> None:
    """Refuse, with no assertion, what did not come from one ready call.

    Asked by the helper about what it has just caught: the first frame of the
    traceback is the helper's own.
    """
    frame = raised.__traceback__ and raised.__traceback__.tb_next
    while frame:
        code = frame.tb_frame.f_code
        # ``<string>`` and the like name generated code, which is no file.
        if not code.co_filename.startswith("<"):
            path = Path(code.co_filename).resolve()
            if path.is_relative_to(PROGRAM):
                return
            if path.is_relative_to(TESTS) and not _fits(code):
                place = f"{path.name}:{code.co_firstlineno}"
                message = f"not one ready call: {code.co_name} at {place}"
                raise TypeError(message) from raised
        frame = frame.tb_next
