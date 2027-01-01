"""Refuse whatever a module of access could keep between two calls (DEC-047).

For something to stay from one call to the next, the code must write to an object
that was there before the call, or make such an object refer to a new one. Python
code writes in two ways only:

1. by a statement that stores into a name outside its call, into an attribute or
   into an item, or that leaves something at a function: a default;
2. by calling something that writes.

So this reads the source and lets through only what is listed. Everything else is
refused, whatever it is called: a new form of memory doesn't have to be foreseen.

- The first way is refused by its form. A module holds only the constants listed,
  a class only its declarations, a function has no default, no other function or
  class inside, and no ``global``. An attribute is set only on an object that the
  same function has just made, or on ``self`` in ``__init__``. No item is set.
- The second is refused by what can be named: only the listed imports, builtins
  and attributes can be reached at all. None of them writes, but for what the host
  has (``verify``, ``find``, ``ended``, ``made``) and ``pop`` of a set that the
  same function made. A generic of the module is not subscripted in a function:
  ``typing`` would keep what is put in the brackets.

It does **not** see: what an imported name does inside (the fields, records,
``_unpicklable``: they have their own units), what the host's own objects keep,
the interpreter's own caches that no listed name reads, and a change made to a
module from outside while it runs.
"""

import ast
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Final

#: The kinds of syntax that the program needs. No other is read.
SYNTAX: Final = frozenset(
    "And AnnAssign Assign Attribute BinOp BitOr BoolOp Call ClassDef Compare "  # noqa: SIM905
    "Constant Del Delete Eq ExceptHandler Expr For FormattedValue FunctionDef "
    "GeneratorExp If IfExp Import ImportFrom Is IsNot JoinedStr Lambda List "
    "ListComp Load Lt Module Name Not NotEq Or Raise Return SetComp Starred Store "
    "Subscript Try Tuple TypeAlias TypeVar UnaryOp With alias arg arguments "
    "comprehension keyword withitem".split()
)
BUILTINS: Final = frozenset(
    "Exception all any bool callable frozenset isinstance len map object property "  # noqa: SIM905
    "str super tuple type".split()
)
DECORATORS: Final = frozenset(
    ("abstractmethod", "dataclass", "final", "override", "property")
)


@dataclass(frozen=True)
class Allowed:
    """What one module of access is made of."""

    imports: frozenset[str]
    attributes: frozenset[str] = frozenset()
    #: Each by its whole line.
    constants: frozenset[str] = frozenset()
    #: The classes of which a function makes an object and fills it.
    made: frozenset[str] = frozenset()


def _names(module: str, *names: str) -> frozenset[str]:
    return frozenset(f"{module}.{name}" for name in names)


_STANDARD: Final = (
    frozenset(("dataclasses",))
    | _names("abc", "ABC", "abstractmethod")
    | _names("dataclasses", "dataclass")
    | _names("datetime", "datetime")
    | _names("enum", "Enum", "auto")
    | _names("typing", "Final", "Never", "Self", "TypeGuard", "final", "override")
    | _names("uuid", "UUID")
    | _names("dotmac_core._asking", "asked as _asked")
    | _names("dotmac_core._unpicklable", "unpicklable as _unpicklable")
    | _names("dotmac_core.datetime_field", "DateTimeField")
    | _names("dotmac_core.fields", "Accepted", "DefinitionError", "Rejected")
    | _names("dotmac_core.fields", "derives")
    | _names("dotmac_core.snapshot", "ID")
)
ACTOR: Final = Allowed(
    imports=_STANDARD
    | _names("collections.abc", "Callable")
    | _names("dotmac_core.choice_field", "ChoiceField")
    | _names("dotmac_core.declared", "Declared", "field")
    | _names("dotmac_core.same", "is_tuple")
    | _names("dotmac_core.schema", "Record", "SchemaFault")
    | _names("dotmac_core.text_field", "TextField"),
    attributes=frozenset(
        "ENDED EXPIRED INACTIVE MISSING NOT_YET_VALID OTHER_KIND REFUSED TOO_OLD "  # noqa: SIM905
        "UNKNOWN WITHDRAWN WRONG_ISSUER _clock _directory _judged _mark _verifier "
        "active ended evidence_id field find id issuer kind needs_proof_after origin "
        "outside_id part pop proved_since subject_id valid_from valid_until validate "
        "value verify withdrawn".split()
    ),
    constants=frozenset(
        (
            "_LINE: Final = TextField(max_length=512)",
            "_MOMENT: Final = DateTimeField()",
            "_PAIR: Final = 2",
        )
    ),
    made=frozenset(("Actor",)),
)
CONTEXT: Final = Allowed(
    imports=_STANDARD
    | _names(
        "dotmac_core.actor",
        "Actor",
        "ActorKind",
        "Clock",
        "Entry",
        "EntryError",
        "NotSignedIn",
        "Reason",
        "Subject",
    )
    | _names("dotmac_core.declared", "check_name")
    | _names("dotmac_core.doctype", "check_key")
    | _names("dotmac_core.same", "is_set", "is_tuple"),
    attributes=frozenset(
        "EXPIRED GIVER OTHER_SERVICE SERVICE UNKNOWN USER WITHDRAWN _check_actor "  # noqa: SIM905
        "_clock _delegations _entries _mark _now action active doctype field fields "
        "find giver_id id kind lines made origin reach service_id subject_id "
        "tenant_id valid_until validate withdrawn".split()
    ),
    constants=frozenset(("_MOMENT: Final = DateTimeField()", "_PAIR: Final = 2")),
    made=frozenset(("Context",)),
)
ASKING: Final = Allowed(
    imports=_names("collections.abc", "Callable") | _names("contextlib", "suppress")
)

type Function = ast.FunctionDef | ast.Lambda


def kept(source: str, allowed: Allowed) -> list[str]:
    """Each place that isn't known to keep nothing, with its line."""
    tree = ast.parse(source)
    found = [
        *_syntax(tree),
        *_imports(tree, allowed),
        *_module(tree, allowed),
        *_functions(tree),
        *_reached(tree, allowed),
        *_written(tree),
        *_special(tree, allowed),
        *_subscripted(tree),
    ]
    return sorted({f"{getattr(node, 'lineno', 0)}: {what}" for node, what in found})


type Found = Iterator[tuple[ast.AST, str]]


def _syntax(tree: ast.Module) -> Found:
    for node in ast.walk(tree):
        kind = type(node).__name__
        if kind not in SYNTAX:
            yield node, f"syntax {kind}"


def _imports(tree: ast.Module, allowed: Allowed) -> Found:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Import | ast.ImportFrom):
            continue
        if node not in tree.body:
            yield node, "an import inside"
        source = f"{node.module}." if isinstance(node, ast.ImportFrom) else ""
        for one in node.names:
            also = f" as {one.asname}" if one.asname else ""
            if f"{source}{one.name}{also}" not in allowed.imports:
                yield node, f"import {source}{one.name}{also}"


def _text(node: ast.AST) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)


def _listed(node: ast.stmt, allowed: Allowed) -> bool:
    return ast.unparse(node) in allowed.constants


def _module(tree: ast.Module, allowed: Allowed) -> Found:
    plain = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            yield from _class(node)
        elif isinstance(node, ast.TypeAlias):
            if any(isinstance(one, ast.Call) for one in ast.walk(node)):
                yield node, "a call in a type alias"
        elif not (isinstance(node, plain) or _text(node) or _listed(node, allowed)):
            yield node, f"held by the module: {ast.unparse(node)}"


def _declares(value: ast.expr) -> bool:
    """Say whether a class attribute may have this value: it can't be written to."""
    if isinstance(value, ast.Constant):
        return True
    if not isinstance(value, ast.Call):
        return False
    name = ast.unparse(value.func)
    given = [*value.args, *(word.value for word in value.keywords)]
    if name == "field":
        return all(
            isinstance(one, ast.Name)
            or ast.unparse(one) == "ChoiceField(choices=ActorKind)"
            for one in given
        )
    constant = all(isinstance(one, ast.Constant) for one in given)
    return name in ("auto", "dataclasses.field") and constant


def _class(node: ast.ClassDef) -> Found:
    for one in node.body:
        if isinstance(one, ast.FunctionDef) or _text(one):
            continue
        if isinstance(one, ast.AnnAssign):
            if one.value is None or _declares(one.value):
                continue
        elif isinstance(one, ast.Assign):
            line = ast.unparse(one)
            refusal = "__reduce_ex__ = __setstate__ = _unpicklable"
            if line == refusal or _declares(one.value):
                continue
        yield one, f"held by the class {node.name}: {ast.unparse(one)[:60]}"


def _functions(tree: ast.Module) -> Found:
    """No default, no function or class inside, and no other decorator."""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.Lambda):
            if node.args.defaults or any(node.args.kw_defaults):
                yield node, "a default"
            for one in ast.walk(node):
                inner = isinstance(one, ast.FunctionDef | ast.ClassDef)
                if inner and one is not node:
                    yield one, "a function or class inside a function"
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            for one in node.decorator_list:
                name = one.func if isinstance(one, ast.Call) else one
                if ast.unparse(name) not in DECORATORS:
                    yield one, f"decorator {ast.unparse(one)}"


def _bound(tree: ast.AST) -> frozenset[str]:
    """Every name that is given a meaning somewhere inside."""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.FunctionDef | ast.ClassDef | ast.TypeVar):
            names.add(node.name)
        elif isinstance(node, ast.alias):
            names.add(node.asname or node.name)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
    return frozenset(names)


def _reached(tree: ast.Module, allowed: Allowed) -> Found:
    """Name only what the module has, a listed builtin, or a listed attribute."""
    known = _bound(tree) | BUILTINS
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id not in known:
                yield node, f"name {node.id}"
        elif isinstance(node, ast.Attribute) and not node.attr.startswith("__"):
            if node.attr not in allowed.attributes:
                yield node, f"attribute {node.attr}"
        elif isinstance(node, ast.Call) and not isinstance(
            node.func, ast.Name | ast.Attribute
        ):
            yield node, f"a call of {ast.unparse(node.func)[:40]}"


def _of_self(node: ast.AST) -> bool:
    """Say whether it sets an attribute of ``self``."""
    if not isinstance(node, ast.Attribute) or not isinstance(node.ctx, ast.Store):
        return False
    return isinstance(node.value, ast.Name) and node.value.id == "self"


def _written(tree: ast.Module) -> Found:
    """No attribute and no item is set, but ``self``'s in ``__init__``."""
    own: set[ast.AST] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "__init__":
            own |= {one for one in ast.walk(node) if _of_self(one)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute | ast.Subscript) and node not in own:
            if isinstance(node.ctx, ast.Load):
                continue
            yield node, f"written: {ast.unparse(node)}"


def _special(tree: ast.Module, allowed: Allowed) -> Found:
    """Every dunder, and every ``pop``, has to be in one of the forms below."""
    good: set[ast.Attribute] = set()
    for function in ast.walk(tree):
        if isinstance(function, ast.FunctionDef):
            good |= _good(function, allowed)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node not in good:
            if not node.attr.startswith("__") and node.attr != "pop":
                continue
            yield node, f"reached: {ast.unparse(node)}"


def _subscripted(tree: ast.Module) -> Found:
    """No generic of the module is subscripted while a function runs."""
    held = {one.name for one in tree.body if isinstance(one, ast.ClassDef)}
    for node in tree.body:
        if isinstance(node, ast.Import | ast.ImportFrom):
            held |= {one.asname or one.name for one in node.names}
    for function in ast.walk(tree):
        if not isinstance(function, ast.FunctionDef):
            continue
        for one in ast.walk(function):
            if not isinstance(one, ast.Subscript):
                continue
            if _root(one) in held and not _annotates(function, one):
                yield one, f"subscripted in a function: {ast.unparse(one)}"


def _root(node: ast.Subscript) -> str:
    return node.value.id if isinstance(node.value, ast.Name) else ""


def _good(function: ast.FunctionDef, allowed: Allowed) -> set[ast.Attribute]:
    """The dunders and ``pop`` of a function that stand as they may."""
    fresh = _bound_only_by(function, _is_new(allowed))
    own_sets = _bound_only_by(function, lambda value: isinstance(value, ast.SetComp))
    if function.name == "__init__":
        fresh = fresh | {"self"}
    good = set()
    for one in ast.walk(function):
        if not isinstance(one, ast.Call) or not isinstance(one.func, ast.Attribute):
            continue
        written = ast.unparse(one.func)
        if written == "object.__new__":
            fits = _is_new(allowed)(one)
        elif written == "super().__init__":
            fits = function.name == "__init__"
        elif written == "object.__setattr__":
            fits = _sets_its_own(one, fresh)
        else:
            mine = written.endswith(".pop") and not one.args
            fits = mine and written.removesuffix(".pop") in own_sets
        if fits:
            good.add(one.func)
    return good


def _sets_its_own(call: ast.Call, fresh: set[str]) -> bool:
    """Say whether ``object.__setattr__`` sets a plain name of a new object."""
    if len(call.args) != len(("target", "name", "value")):
        return False
    target, name = call.args[0], call.args[1]
    if not isinstance(target, ast.Name) or target.id not in fresh:
        return False
    return isinstance(name, ast.Constant) and not str(name.value).startswith("__")


def _is_new(allowed: Allowed) -> Callable[[ast.expr], bool]:
    wanted = {f"object.__new__({name})" for name in allowed.made}
    return lambda value: ast.unparse(value) in wanted


def _bound_only_by(
    function: ast.FunctionDef, is_one: Callable[[ast.expr], bool]
) -> set[str]:
    """Names of a function that are given such a value, and never anything else."""
    made: dict[ast.Name, bool] = {}
    for node in ast.walk(function):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    made[target] = bool(is_one(node.value))
    names = {name.id for name, yes in made.items() if yes}
    for node in ast.walk(function):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            if not made.get(node, False):
                names.discard(node.id)
        elif isinstance(node, ast.arg):
            names.discard(node.arg)
    return names


def _annotates(function: ast.FunctionDef, node: ast.Subscript) -> bool:
    """Say whether it is part of what a function says of its types."""
    arguments = function.args
    written = [function.returns]
    written += [
        one.annotation
        for one in (*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs)
    ]
    return any(node in ast.walk(one) for one in written if one is not None)
