"""K08a Registry: the public calls, written by hand from docs/K08a-registry.md."""

from functools import partial
from operator import eq, getitem
from types import SimpleNamespace

from fixed import gives, read
from rows import Listening, answered, like_object, like_text, like_tuple

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import define
from dotmac_core.fields import Rejected
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

MODULE = "dotmac_core.registry"
#: Each public name and what it has.
MEMBERS = {
    "UnknownDocType": {"key"},
    "Owner": {"name", "doctypes"},
    "Registry": {"owners", "doctypes", "__getitem__", "find"},
}
#: Each callable and its parameters, as ``rows.MARKS`` says.
HOW = {
    "UnknownDocType": "key",
    "Owner": "name doctypes=",
    "Registry": "owners",
    "Registry[]": "record",
    "Registry.find": "key",
}


def declared() -> type[Record]:
    word = gives(TextField, max_length=9)

    def node() -> type[Record]:
        class Node(Record):
            name: Declared[str] = field(word)

        return Node

    return gives(node)


def world() -> SimpleNamespace:
    """The parts of the right calls."""
    node = declared()
    defined = gives(define, "sample.node", 1, node)
    owner = gives(Owner, "sample", (defined.doctype,))
    return SimpleNamespace(
        Node=node,
        defined=defined,
        doctype=defined.doctype,
        owner=owner,
        registry=gives(Registry, (owner,)),
    )


def right(w: SimpleNamespace) -> dict[str, tuple[object, dict[str, object]]]:
    """One right call of each, with every parameter."""
    return {
        "UnknownDocType": (UnknownDocType, {"key": "sample.node"}),
        "Owner": (Owner, {"name": "sample", "doctypes": (w.doctype,)}),
        "Registry": (Registry, {"owners": (w.owner,)}),
        "Registry[]": (w.registry.__getitem__, {"record": w.Node}),
        "Registry.find": (w.registry.find, {"key": "sample.node"}),
    }


def found(call: object, **given: object) -> str:
    """What ``find`` answers: its text for a key that nobody has."""
    answer = gives(call, **given)
    if type(answer) is Rejected:
        return f"unknown {[read(one, 'key') for one in answer.errors]}"
    return "found"


def refused(words: str) -> str:
    return f"DefinitionError: {words}"


#: K04's words for a name, which the paper takes over.
NAME = "must be ASCII letters, digits and _, starting with a letter"
KINDS = refused("sample: must have a tuple of DocTypes")
OWNERS = refused("owners: must be a tuple of owners")
ABSENT = "must be in the registry"


def near(w: SimpleNamespace) -> dict[tuple[str, str], tuple]:
    """For each argument: how its answer is read, what is near it, what it says.

    ``UnknownDocType.key`` has none: the paper has no rule that refuses there.
    """
    other = declared()
    again = gives(define, "sample.node", 1, w.Node).doctype
    kinds = like_object(w.doctype, wrapper=w.defined, key="sample.node", equal=again)
    kinds["record"] = w.Node
    same = gives(Owner, "sample", (w.doctype,))
    owners = like_object(w.owner, wrapper=w.registry, key="sample", equal=same)
    classes = like_object(w.Node, wrapper=w.defined, key="sample.node", equal=other)
    # A class's class, not the class of a class object's stand-in.
    classes["stand-in"] = like_object(w.doctype, wrapper=1, key=1, equal=1)["stand-in"]
    return {
        ("Owner", "name"): (
            answered,
            like_text("sample"),
            {
                "bytes": refused(f"bytes: {NAME}"),
                "subclass": refused(f"sample: {NAME}"),
                "space before": refused(f" sample: {NAME}"),
                "space after": refused(f"sample : {NAME}"),
                "line end": refused(f"sample\n: {NAME}"),
                "accent after": refused(f"sampleé: {NAME}"),
                "accent before": refused(f"ésample: {NAME}"),
                # Names of their own: only a registry judges what they own.
                "first part": "made",
                "last part": "made",
                "empty": refused(f": {NAME}"),
            },
        ),
        ("Owner", "doctypes"): (
            answered,
            like_tuple(w.doctype, kinds),
            {
                **dict.fromkeys(like_tuple(w.doctype, kinds), KINDS),
                # Twice the same key is for the registry to refuse.
                "equal first": "made",
                "equal last": "made",
            },
        ),
        ("Registry", "owners"): (
            answered,
            like_tuple(w.owner, owners),
            {
                **dict.fromkeys(like_tuple(w.owner, owners), OWNERS),
                "equal first": refused("sample: must be an owner once"),
                "equal last": refused("sample: must be an owner once"),
            },
        ),
        ("Registry[]", "record"): (
            answered,
            classes,
            {
                "wrapper": refused(f"Defined: {ABSENT}"),
                "key": refused(f"sample.node: {ABSENT}"),
                # An object, no class, of a class named as that of ``Node``.
                "namesake": refused(f"{type(w.Node).__name__}: {ABSENT}"),
                "equal": refused(f"Node: {ABSENT}"),
                "stand-in": refused(f"Stand: {ABSENT}"),
                # A class is named by its name, here that of the class of records.
                "class": refused(f"{type(w.Node).__name__}: {ABSENT}"),
                "null": refused(f"None: {ABSENT}"),
            },
        ),
        ("Registry.find", "key"): (
            found,
            like_text("sample.node"),
            {
                "bytes": "unknown ['']",
                "subclass": "unknown ['']",
                "space before": "unknown [' sample.node']",
                "space after": "unknown ['sample.node ']",
                "line end": "unknown ['sample.node\\n']",
                "accent after": "unknown ['sample.nodeé']",
                "accent before": "unknown ['ésample.node']",
                "first part": "unknown ['sample']",
                "last part": "unknown ['node']",
                "empty": "unknown ['']",
            },
        ),
    }


def silent() -> tuple[dict[str, object], dict[str, list[str]]]:
    """Each operation on a registry whose one kind listens, and what it may ask.

    The paper: nothing is asked of a kind, and ``repr`` shows no schema.
    """
    word = gives(Listening)

    def listened() -> type[Record]:
        class Heard(Record):
            count: Declared[int] = field(word, default=1)

        return Heard

    record = gives(listened)
    doctype = gives(define, "sample.heard", 1, record).doctype
    owner = gives(Owner, "sample", (doctype,))
    registry = gives(Registry, (owner,))
    same = gives(Registry, (gives(Owner, "sample", (doctype,)),))
    calls = {
        "Owner": partial(Owner, "sample", (doctype,)),
        "Registry": partial(Registry, (owner,)),
        "registry[]": partial(getitem, registry, record),
        "find": partial(registry.find, "sample.heard"),
        "find unknown": partial(registry.find, "sample.other"),
        "doctypes": partial(getattr, registry, "doctypes"),
        "equal": partial(eq, registry, same),
        "hash": partial(hash, registry),
        "repr owner": partial(repr, owner),
        "repr registry": partial(repr, registry),
    }
    return calls, {name: [] for name in calls}
