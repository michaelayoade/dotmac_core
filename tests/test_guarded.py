"""What the unit tests catch is one call with its arguments ready (DEC-017).

A failure in making an argument under ``pytest.raises``, or under a helper that
catches, looks like the answer of the call, and the fault run would credit it.
So the source is read: what stands in ``pytest.raises``, ``suppress`` or a
``try`` with a handler, and what is handed to a function that runs it there,
is one call whose arguments are names, literals and attributes of them. There
is no list of exceptions.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

UNITS: Final = Path(__file__).resolve().parent / "units"
NOT_READY: Final = "what is caught must be one call with its arguments ready"

type Function = ast.FunctionDef | ast.AsyncFunctionDef
type Scope = Function | ast.Module


def _parts(node: ast.expr) -> list[ast.expr | None] | None:
    """Give what a ready expression is made of, or ``None`` if it isn't ready."""
    match node:
        case ast.Name() | ast.Constant():
            found: list[ast.expr | None] | None = []
        case ast.Attribute(value=one) | ast.Starred(value=one):
            found = [one]
        case ast.UnaryOp(op=ast.USub(), operand=one):
            found = [one]
        case ast.Tuple(elts=many) | ast.List(elts=many) | ast.Set(elts=many):
            found = [*many]
        case ast.Dict(keys=keys, values=values):
            found = [*keys, *values]
        case ast.Lambda(args=arguments):
            found = [*arguments.defaults, *arguments.kw_defaults]
        case _:
            found = None
    return found


def _ready(node: ast.expr | None) -> bool:
    """Say whether working this out runs nothing that could raise for a test."""
    if node is None:
        return True
    parts = _parts(node)
    return parts is not None and all(map(_ready, parts))


def _operation(node: ast.expr) -> bool:
    """Say whether this is one call, or one step like it, on what is ready."""
    match node:
        case ast.Call(func=function, args=args, keywords=keywords):
            parts = (function, *args, *(one.value for one in keywords))
            return all(map(_ready, parts))
        case ast.Subscript(value=owner, slice=key):
            return _ready(owner) and _ready(key)
        case ast.Compare(left=left, comparators=[right]):
            return _ready(left) and _ready(right)
        case ast.BinOp(left=left, right=right):
            return _ready(left) and _ready(right)
        case _:
            return _ready(node)


def _target(node: ast.expr) -> bool:
    match node:
        case ast.Name():
            return True
        case ast.Tuple(elts=many):
            return all(map(_target, many))
        case ast.Attribute(value=owner):
            return _ready(owner)
        case ast.Subscript(value=owner, slice=key):
            return _ready(owner) and _ready(key)
        case _:
            return False


def _heads(node: ast.ClassDef) -> bool:
    """Say whether what a class statement is given is ready.

    The statement is the one call. What its body says is what it declares:
    ``field(...)`` counts only there, so it can't be made before.
    """
    heads = (*node.bases, *(one.value for one in node.keywords))
    return all(map(_ready, heads)) and all(map(_operation, node.decorator_list))


def _one_step(line: ast.stmt) -> bool:
    match line:
        case ast.Expr(value=value) | ast.Return(value=ast.expr() as value):
            return _operation(value)
        case ast.Assign(targets=targets, value=value):
            return all(map(_target, targets)) and _operation(value)
        case ast.Delete(targets=targets):
            return all(map(_target, targets))
        case ast.ClassDef():
            return _heads(line)
        case ast.Pass():
            return True
        case _:
            return False


def _bookkeeping(line: ast.stmt) -> bool:
    """Say whether this stands beside class statements without running a thing."""
    match line:
        case ast.Assign(targets=targets, value=value):
            said = all(map(_target, targets)) and _ready(value)
        case ast.AnnAssign(target=target, value=value):
            said = _target(target) and _ready(value)
        case ast.Return(value=value):
            said = _ready(value)
        case ast.For(iter=many, body=body, orelse=[]):
            said = _ready(many) and all(map(_bookkeeping, body))
        case ast.Expr(value=ast.Constant()):
            said = True
        case _:
            said = _one_step(line)
    return said


def _one_call(function: ast.FunctionDef) -> bool:
    """Say whether a function that runs under a guard is one call or declaration."""
    if any(isinstance(node, ast.ClassDef) for node in ast.walk(function)):
        return all(map(_bookkeeping, function.body))
    steps = [
        line
        for line in function.body
        if not (isinstance(line, ast.Expr) and isinstance(line.value, ast.Constant))
        and not (isinstance(line, ast.Return) and _ready(line.value))
    ]
    return len(steps) <= 1 and all(map(_one_step, steps))


def _is_raises(node: ast.expr) -> bool:
    if not isinstance(node, ast.Call):
        return False
    name = node.func
    last = name.attr if isinstance(name, ast.Attribute) else getattr(name, "id", "")
    return last in ("raises", "suppress")


def _guarded(node: ast.AST) -> list[ast.stmt]:
    match node:
        case ast.With(items=items, body=body) if any(
            _is_raises(one.context_expr) for one in items
        ):
            return body
        case ast.Try(body=body, handlers=[_, *_]):
            return body
        case _:
            return []


def _called(line: ast.stmt) -> Iterator[ast.expr]:
    """Give what a guarded step calls."""
    match line:
        case (
            ast.Expr(value=ast.Call(func=function))
            | ast.Return(value=ast.Call(func=function))
            | ast.Assign(value=ast.Call(func=function))
        ):
            yield function
        case _:
            pass


def _parameters(function: Function) -> list[str]:
    arguments = function.args
    return [one.arg for one in (*arguments.posonlyargs, *arguments.args)]


class _Unit:
    """One file of the unit tests."""

    def __init__(self, tree: ast.Module) -> None:
        self.tree = tree
        self.parents = {
            child: node
            for node in ast.walk(tree)
            for child in ast.iter_child_nodes(node)
        }
        self.functions = {
            node.name: node
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.imported = {
            one.asname or one.name: (node.module or "", one.name)
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            for one in node.names
        }

    def scopes(self, node: ast.AST) -> Iterator[Scope]:
        while node in self.parents:
            node = self.parents[node]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
                yield node

    def bound(self, name: str, at: ast.AST) -> list[ast.AST]:
        """Give what the name can stand for where it is used."""
        for scope in self.scopes(at):
            found = list(self._bindings(name, scope))
            if found:
                return found
        return []

    def _bindings(self, name: str, scope: Scope) -> Iterator[ast.AST]:
        if not isinstance(scope, ast.Module) and name in _parameters(scope):
            yield from _from_table(name, scope)
        for node in ast.walk(scope):
            if node is not scope:
                yield from _bound_by(name, node)


def _from_table(name: str, function: Function) -> Iterator[ast.AST]:
    """Give the tables that hand this parameter its values."""
    for mark in function.decorator_list:
        match mark:
            case ast.Call(args=[names, values, *_]) if name in ast.unparse(names):
                yield values
            case _:
                pass
    # A parameter of a helper is judged where the helper is called.
    yield ast.Constant(None)


def _names(name: str, node: ast.AST) -> bool:
    return any(isinstance(one, ast.Name) and one.id == name for one in ast.walk(node))


def _bound_by(name: str, node: ast.AST) -> Iterator[ast.AST]:
    """Give what this statement makes the name stand for."""
    match node:
        case ast.FunctionDef(name=own) if own == name:
            yield node
        case ast.Assign(targets=targets, value=value):
            if any(_names(name, one) for one in targets):
                yield value
        case ast.AnnAssign(target=target, value=ast.expr() as value):
            if _names(name, target):
                yield value
        case (
            ast.For(target=target, iter=many)
            | ast.comprehension(target=target, iter=many)
        ):
            if _names(name, target):
                yield many
        case _:
            pass


def _helpers(units: Sequence[_Unit]) -> dict[str, set[int]]:
    """Find the functions that run an argument of theirs where it is caught."""
    found: dict[str, set[int]] = {}
    grew = True
    while grew:
        grew = False
        for unit in units:
            for name, function in unit.functions.items():
                run = [
                    one
                    for node in ast.walk(function)
                    for line in _guarded(node)
                    for one in _called(line)
                ]
                run += [
                    handed
                    for node in ast.walk(function)
                    if isinstance(node, ast.Call)
                    for handed in _handed(node, found)
                ]
                names = {one.id for one in run if isinstance(one, ast.Name)}
                for place, parameter in enumerate(_parameters(function)):
                    if parameter in names and place not in found.get(name, set()):
                        found.setdefault(name, set()).add(place)
                        grew = True
    return found


def _handed(call: ast.Call, helpers: dict[str, set[int]]) -> Iterator[ast.expr]:
    if isinstance(call.func, ast.Name):
        for place in helpers.get(call.func.id, ()):
            if place < len(call.args):
                yield call.args[place]


class _Check:
    def __init__(self, unit: _Unit, helpers: dict[str, set[int]]) -> None:
        self.unit = unit
        self.helpers = helpers
        self.seen: set[ast.AST] = set()
        #: Functions whose returns were read, apart from those judged as run.
        self.read: set[ast.AST] = set()
        self.wrong: set[int] = set()

    def run(self) -> set[int]:
        items = {
            one.context_expr
            for node in ast.walk(self.unit.tree)
            if isinstance(node, ast.With)
            for one in node.items
        }
        for node in ast.walk(self.unit.tree):
            self._block(node)
            match node:
                case ast.Call():
                    for handed in _handed(node, self.helpers):
                        self.supplier(handed)
                    # ``pytest.raises`` that takes the call itself is no block.
                    if _is_raises(node) and node not in items:
                        self.wrong.add(node.lineno)
                case ast.Attribute(attr="getfixturevalue"):
                    self.wrong.add(node.lineno)
                case ast.ImportFrom(module="pytest" | "contextlib", names=names):
                    if any(one.name in ("raises", "suppress") for one in names):
                        self.wrong.add(node.lineno)
                case _:
                    pass
        return self.wrong

    def _block(self, node: ast.AST) -> None:
        """Judge what stands where it is caught."""
        body = _guarded(node)
        if not body:
            return
        if len(body) != 1 or not _one_step(body[0]):
            self.wrong.add(body[0].lineno)
        for line in body:
            for one in _called(line):
                self.supplier(one)

    def supplier(self, node: ast.AST) -> None:
        """Judge what can be run when this is called under a guard."""
        if node in self.seen:
            return
        self.seen.add(node)
        match node:
            case ast.Lambda(body=body):
                if not _operation(body):
                    self.wrong.add(node.lineno)
                if isinstance(body, ast.Call):
                    self.supplier(body.func)
            case ast.FunctionDef():
                if not _one_call(node):
                    self.wrong.add(node.lineno)
            case ast.Name(id=name):
                for one in self.unit.bound(name, node):
                    self.values(one)
            case ast.Subscript(value=owner):
                self.supplier(owner)
            case _:
                pass

    def values(self, node: ast.AST) -> None:
        """Judge every function that stands in a value the test built."""
        match node:
            case ast.Lambda() | ast.FunctionDef() | ast.Name():
                self.supplier(node)
            case ast.Call():
                self._made_by(node)
            case _:
                for child in ast.iter_child_nodes(node):
                    self.values(child)

    def _made_by(self, call: ast.Call) -> None:
        """Judge the functions that a call of a value hands on or gives."""
        # ``partial`` and ``param`` hand their arguments on.
        for one in call.args:
            if not isinstance(one, ast.Name):
                self.values(one)
        if not isinstance(call.func, ast.Name):
            return
        if call.func.id == "partial" and call.args:
            self.supplier(call.args[0])
        made = self.unit.functions.get(call.func.id)
        if made is not None:
            self._held(made)

    def _held(self, function: ast.AST) -> None:
        if function in self.read:
            return
        self.read.add(function)
        for node in ast.walk(function):
            if isinstance(node, ast.Return) and node.value is not None:
                self.values(node.value)


def problems(files: dict[str, str]) -> list[str]:
    """Say where the unit tests could catch more than the one call."""
    units = {name: _Unit(ast.parse(text)) for name, text in sorted(files.items())}
    helpers = _helpers(list(units.values()))
    return [
        f"{name}:{line}: {NOT_READY}"
        for name, unit in units.items()
        for line in sorted(_Check(unit, helpers).run())
    ]


def test_the_unit_tests_catch_one_ready_call_only() -> None:
    files = {path.name: path.read_text("utf-8") for path in UNITS.rglob("*.py")}
    assert files
    assert problems(files) == []


HELPER = """
def caught(call):
    with pytest.raises(TypeError):
        call()

def through(word, make):
    caught(make)
"""


@pytest.mark.parametrize(
    "text",
    [
        "with pytest.raises(E):\n    f(g())\n",
        "with pytest.raises(E):\n    f().g()\n",
        "with pytest.raises(E):\n    a = make()\n    f(a)\n",
        "with pytest.raises(E):\n    f(x + 1)\n",
        "with contextlib.suppress(E):\n    f(g())\n",
        "try:\n    f(g())\nexcept E:\n    pass\n",
        "pytest.raises(E, f, g())\n",
        "from pytest import raises\n",
        "def test(request):\n    request.getfixturevalue('one')\n",
        "with pytest.raises(E):\n    class A(g()):\n        pass\n",
        HELPER + "def test():\n    def make():\n        a = g()\n"
        "        class A:\n            x: int = a\n    caught(make)\n",
        HELPER + "caught(lambda: f(g()))\n",
        HELPER + "def make():\n    a = g()\n    return f(a)\n"
        "TABLE = [make()]\ncaught(make)\n",
        HELPER + "through('a', lambda: f(g()))\n",
        HELPER + "def test():\n    def make():\n        a = g()\n        f(a)\n"
        "    caught(make)\n",
        HELPER + "def test():\n    for make in (lambda: f(g()),):\n"
        "        caught(make)\n",
        HELPER + "@pytest.mark.parametrize('make', [lambda: f(g())])\n"
        "def test(make):\n    caught(make)\n",
        HELPER + "def table():\n    return [lambda: f(g())]\n"
        "@pytest.mark.parametrize('make', table())\n"
        "def test(make):\n    caught(make)\n",
        (
            "def test():\n    for make in (lambda: f(g()),):\n"
            "        with pytest.raises(E):\n            make()\n"
        ),
    ],
)
def test_more_than_the_one_call_is_refused(text: str) -> None:
    assert problems({"test_made_up.py": text})


@pytest.mark.parametrize(
    "text",
    [
        "with pytest.raises(E):\n    f(a, b.c, (d, -1), {**e, 'k': g}, lambda: h())\n",
        "with pytest.raises(E):\n    a.b = 1\n",
        "with pytest.raises(E):\n    del a[b]\n",
        "with pytest.raises(E):\n    class A(B):\n        x: C[D] = field(e)\n",
        HELPER + "def test():\n    def make():\n        for _ in (1, 2):\n"
        "            class A:\n                x: int = field(e)\n"
        "    caught(make)\n",
        HELPER + "caught(lambda: f(a))\n",
        HELPER + "caught(pickle.dumps)\n",
        "def test():\n    value = g()\n    with pytest.raises(E):\n        f(value)\n",
        # A table that no guard runs may make what it likes.
        (
            "@pytest.mark.parametrize('make', [lambda: f(g())])\n"
            "def test(make):\n    make()\n"
        ),
    ],
)
def test_one_ready_call_is_accepted(text: str) -> None:
    assert problems({"test_made_up.py": text}) == []
