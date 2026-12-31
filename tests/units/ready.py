"""One step with its arguments ready (DEC-017): the one rule, read in the source.

A failure in making an argument of what is caught looks like its answer. The
helper in ``fixed.py`` asks this of the function that it is handed, when it is
handed it, and of every function of the tests that its step names;
``guarded.py`` asks it of what stands in ``pytest.raises``.

What remains unjudged: calls that the program's own code makes back into the
tests, which is the program running.
"""

import ast
import builtins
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


#: A parameter whose value nothing here can tell.
UNKNOWN: Final = object()

type Led = tuple[types.FunctionType, tuple[object, ...], dict[str, object]]


def _led_to(
    call: object, args: tuple[object, ...], given: dict[str, object]
) -> Iterator[Led]:
    """Give the functions that calling this runs first, with their arguments."""
    match call:
        case functools.partial():
            yield from _led_to(
                call.func, (*call.args, *args), {**call.keywords, **given}
            )
        case types.MethodType():
            yield from _led_to(call.__func__, (call.__self__, *args), given)
        case types.FunctionType():
            yield call, args, given
            if hasattr(call, "__wrapped__"):
                yield from _led_to(inspect.unwrap(call), args, given)
        case type():
            for owner, name, first in (
                (type(call), "__call__", call),
                (call, "__new__", call),
                (call, "__init__", UNKNOWN),
                (call, "__post_init__", UNKNOWN),
            ):
                made: object = getattr(owner, name, None)
                if isinstance(made, types.FunctionType):
                    yield from _led_to(made, (first, *args), given)
        case _:
            own: object = getattr(type(call), "__call__", None)  # noqa: B004
            if isinstance(own, types.FunctionType):
                yield from _led_to(own, (call, *args), given)


def _bound(
    function: types.FunctionType,
    args: tuple[object, ...],
    given: dict[str, object],
) -> dict[str, object]:
    """Give the parameters whose values can be told."""
    code = function.__code__
    positional = code.co_varnames[: code.co_argcount]
    names = code.co_varnames[: code.co_argcount + code.co_kwonlyargcount]
    defaults = function.__defaults__ or ()
    bound = dict(
        zip(positional[len(positional) - len(defaults) :], defaults, strict=True)
    )
    bound |= function.__kwdefaults__ or {}
    bound |= dict(zip(positional, args, strict=False))
    bound |= {name: value for name, value in given.items() if name in names}
    return {name: value for name, value in bound.items() if value is not UNKNOWN}


def _calls(node: ast.AST) -> Iterator[ast.expr]:
    """Give what is called here, not in a function that is only defined here."""
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, (*FUNCTIONS, ast.Lambda)):
            if isinstance(child, ast.Call):
                yield child.func
            yield from _calls(child)


def _found(function: types.FunctionType, name: str, bound: dict[str, object]) -> object:
    """Give what a name is where the function would find it, or ``UNKNOWN``."""
    code = function.__code__
    cells = dict(zip(code.co_freevars, function.__closure__ or (), strict=True))
    if name in bound:
        return bound[name]
    if name in code.co_varnames or name in code.co_cellvars:
        return UNKNOWN
    if name in cells:
        return cells[name].cell_contents
    return function.__globals__.get(name, getattr(builtins, name, UNKNOWN))


def _named(
    function: types.FunctionType, called: ast.expr, bound: dict[str, object]
) -> object:
    """Give what a call leads to, or ``UNKNOWN`` if it can't be told.

    A call of a constant or a display is Python's own, and the call of a call
    is read at the inner one: ``None`` for both, which leads nowhere.
    """
    attributes: list[str] = []
    while isinstance(called, ast.Attribute):
        attributes.insert(0, called.attr)
        called = called.value
    if not isinstance(called, ast.Name):
        return UNKNOWN if isinstance(called, ast.Lambda) else None
    found = _found(function, called.id, bound)
    for attribute in attributes:
        if found is UNKNOWN or not hasattr(found, attribute):
            return UNKNOWN
        found = getattr(found, attribute)
    return found


@functools.cache
def _read(path: str) -> ast.Module:
    return ast.parse(Path(path).read_text(encoding="utf-8"))


@functools.cache
def _places(code: types.CodeType) -> tuple[ast.Lambda | ast.FunctionDef, ...]:
    """Give what stands in the source at the place of this code."""
    anonymous = code.co_name == "<lambda>"
    return tuple(
        node
        for node in ast.walk(_read(code.co_filename))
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
    )


@functools.cache
def _fits(code: types.CodeType) -> bool:
    """Say whether the source at the place of this code is one ready step."""
    tree = _read(code.co_filename)
    there = _places(code)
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


type Way = tuple[tuple[types.CodeType, tuple[tuple[str, int], ...]], ...]


def judge(
    call: object,
    args: tuple[object, ...] = (),
    given: dict[str, object] | None = None,
    way: Way = (),
) -> None:
    """Refuse, with no assertion, what would be more than one ready call.

    ``way`` is what led here, so that going round is refused too.
    """
    for function, positional, keywords in _led_to(call, args, given or {}):
        code = function.__code__
        if not Path(code.co_filename).is_relative_to(TESTS):
            continue
        place = f"{Path(code.co_filename).name}:{code.co_firstlineno}"
        refused = f"not one ready call: {code.co_name} at {place}"
        bound = _bound(function, positional, keywords)
        here = (code, tuple(sorted((name, id(one)) for name, one in bound.items())))
        if here in way or not _fits(code):
            raise TypeError(refused)
        # Two lambdas may stand on one line: take the names that this one has.
        own = {*code.co_names, *code.co_freevars, *code.co_varnames}
        for node in _places(code):
            for called in _calls(node):
                root = called
                while isinstance(root, ast.Attribute):
                    root = root.value
                other = isinstance(node, ast.Lambda) and isinstance(root, ast.Name)
                if other and root.id not in own:
                    continue
                led = _named(function, called, bound)
                if led is UNKNOWN:
                    message = f"{refused}: what it calls can't be told"
                    raise TypeError(message)
                judge(led, way=(*way, here))
