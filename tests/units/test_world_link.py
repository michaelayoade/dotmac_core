"""The small world of K07a: links of two authors, two IDs, one after another."""

import operator
from enum import Enum
from functools import cache, partial
from itertools import product
from operator import eq, getitem
from types import SimpleNamespace
from typing import ForwardRef, get_type_hints, override
from uuid import UUID

import lets_in
from fixed import again, anew, gives, namesake, read, said, told_apart

from dotmac_core.choice_field import ChoiceField
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, define
from dotmac_core.fields import (
    MISSING,
    Accepted,
    IsMissing,
    IsNull,
    Rejected,
    WrongType,
)
from dotmac_core.lifecycle import Lifecycle, Move
from dotmac_core.link import Link, OnDelete, WrongTarget, link_of, may_be_null
from dotmac_core.nullable import Nullable
from dotmac_core.record import record_from
from dotmac_core.registry import Owner, Registry
from dotmac_core.schema import Member, Record
from dotmac_core.snapshot import Ref
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import cannot_change


class Other(Enum):
    RESTRICT = "restrict"


#: Two owners with a ``node`` each, and a second kind of the first.
KEYS = (
    "sample.node",
    "legacy.node",
    "sample.tag",
    # Owners and names that begin alike, longer and shorter.
    "crm.point",
    "crm.points",
    "crmplus.point",
    "sample.seek",
    "sample.seeker",
    # In case only, and alike at the end.
    "CRM.point",
    "crm.checkpoint",
)


def refusal(subject: str, rule: str) -> str:
    return f"DefinitionError: {subject}: {rule}"


def rejected(answer: object, fault: type) -> object:
    """Take a refusal apart: its class, one error, and the class of that."""
    assert type(answer) is Rejected
    assert type(answer.errors) is tuple
    assert len(answer.errors) == 1
    assert type(answer.errors[0]) is fault
    return answer.errors[0]


def accepted(answer: object, value: object) -> None:
    assert type(answer) is Accepted
    assert answer.value is value


def read_as(kind: type) -> object:
    """Make a link to a name after the program has read that name as a class."""
    named = ForwardRef("ReadTwoWays")

    def reader() -> None:
        pass

    reader.__annotations__ = {"x": named}
    gives(get_type_hints, reader, localns={"ReadTwoWays": kind})
    return gives(Link, "sample.node", gives(getitem, Ref, named))


class SaysItIsItsName(type(Record)):
    """A class of records that calls itself equal to what stands for its name."""

    def __eq__(cls, other: object) -> bool:
        if type(other) is ForwardRef:
            return other.__forward_arg__ == cls.__name__
        return other is cls

    @override
    def __hash__(cls) -> int:
        return hash(ForwardRef(cls.__name__))


@cache
def records() -> SimpleNamespace:
    """The record classes of this world: ask by ``gives``."""

    class Node(Record):
        name: Declared[str] = field(TextField(max_length=9))

    class Claimed(Record, metaclass=SaysItIsItsName):
        name: Declared[str] = field(TextField(max_length=9))

    class Falsy(Record, metaclass=Empty):
        name: Declared[str] = field(TextField(max_length=9))

    class NoHash(Record, metaclass=Unhashable):
        name: Declared[str] = field(TextField(max_length=9))

    class Held(Record, metaclass=Unhashable):
        state: Declared[Odd] = field(ChoiceField(choices=Odd), default=Odd.A)

    return SimpleNamespace(
        Node=Node,
        Claimed=Claimed,
        Falsy=Falsy,
        NoHash=NoHash,
        Held=Held,
    )


def forms() -> tuple[object, ...]:
    node = gives(records).Node
    return tuple(gives(getitem, Ref, one) for one in (node, "Node", Record))


def one_part_of_the_writing() -> None:
    """Links with one target that differ by ``to`` alone, or by what was written."""
    pairs = tuple((read_as(kind), read_as(kind)) for kind in (int, str))
    for link in (one for pair in pairs for one in pair):
        answer = read(link, "to")
        answer_2 = read(link, "to")
        assert (type(answer), answer_2) == (str, "ReadTwoWays")
    told_apart(*pairs)

    def claimed(written: object) -> object:
        return gives(Link, "sample.node", written)

    forms = (Ref[gives(records).Claimed], Ref["Claimed"])
    by_class, by_name = (claimed(one) for one in forms)
    answer = gives(
        operator.eq, read(by_class, "written_type"), read(by_name, "written_type")
    )
    assert answer is True
    answer = read(by_class, "to")
    claimed_class = gives(records).Claimed
    assert answer is claimed_class
    answer = read(by_name, "to")
    answer_2 = read(by_name, "to")
    assert (type(answer), answer_2) == (str, "Claimed")
    told_apart(*((claimed(one), claimed(one)) for one in forms))
    # A field left out of the equality would make a link count as changeable.
    answer = gives(cannot_change, claimed(forms[0]))
    assert answer is True


def two_wrong() -> None:
    """Two parts wrong at once end in the words of one of them, and nothing else."""
    targets = (("node", "node"), (None, "None"), ([], "list"), ("a.b.c", "a.b.c"))
    forms = (Ref, gives(records).Node, None, [], Ref[int])
    rules = ("cascade", None, [], Other.RESTRICT)
    goods = (("sample.node", "sample.node"),)
    for (target, shown), written, rule in product(
        (*targets, *goods),
        (*forms, Ref[gives(records).Node]),
        (*rules, OnDelete.RESTRICT),
    ):
        allowed = []
        if target != "sample.node":
            allowed.append(refusal(shown, "must be an owner and a name"))
        if written != Ref[gives(records).Node]:
            allowed.append(refusal(shown, "must be written as Ref[...]"))
        if rule is not OnDelete.RESTRICT:
            allowed.append(refusal(shown, "must have a supported rule for deleting"))
        answer = said(partial(Link, target, written, on_delete=rule))
        assert answer in (allowed or ["made"]), (target, written, rule)


def namesakes() -> None:
    """A class that only has the name of the needed one is another class."""
    words = refusal("sample.node", "must be written as Ref[...]")
    good = partial(Link, "sample.node", Ref["Node"])

    class Namesake[R]:
        pass

    Namesake.__name__ = "Ref"
    # An alias of its own class that has the name of Python's.
    alias = type(Ref[gives(records).Node])
    look_alike = type(alias.__name__, (alias,), {})(Ref, (gives(records).Node,))

    class Later:
        __forward_arg__ = "Node"
        __forward_module__ = None

        def __call__(self) -> None:
            pass

    Later.__name__ = type(ForwardRef("Node")).__name__
    text = type("str", (str,), {})("HandMadeInTheWorld")
    for written in (
        Namesake[gives(records).Node],
        look_alike,
        gives(getitem, Ref, Later()),
        gives(getitem, Ref, ForwardRef(text)),
    ):
        again(words, partial(Link, "sample.node", written), good)
    rules = Enum("OnDelete", {"RESTRICT": "restrict"})
    words = refusal("sample.node", "must have a supported rule for deleting")
    bad = partial(Link, "sample.node", Ref["Node"], on_delete=rules.RESTRICT)
    again(words, bad, good)
    answer = read(gives(Link, "sample.node", Ref[gives(records).Falsy]), "to")
    falsy = gives(records).Falsy
    assert answer is falsy
    link = gives(good)
    ref = type("Ref", (), {"target": "sample.node", "id": UUID(int=7)})()
    for answer in twice(link, ref):
        rejected(answer, WrongType)


def namesake_members() -> None:
    """A member, a link and a ``Nullable`` are told by their classes."""
    link = gives(Link, "sample.node", Ref["Node"])
    plain = gives(Member, "a", link)
    for name, held in (("Link", None), ("Nullable", link)):
        member = gives(Member, "a", link)
        other = type(name, (), {"field": held, "on_delete": OnDelete.RESTRICT})()
        object.__setattr__(member, "field", other)
        for _ in range(2):
            answer = gives(link_of, member)
            assert answer is None, name
            answer = gives(may_be_null, member)
            assert answer is False, name
        answer = gives(link_of, plain)
        assert answer is link
    words = "DefinitionError: member: must be a Member"
    other = type("Member", (), {"field": link})()
    for ask in (link_of, may_be_null):
        again(words, partial(ask, other), partial(ask, plain))


class Empty(type(Record)):
    """A class of records that counts as false."""

    def __bool__(cls) -> bool:
        return False


class Unhashable(type(Record)):
    """A class of records that has no hash."""

    __hash__ = None


def without_hash() -> None:
    """A link to a class without a hash is compared like any other."""
    cases = (Ref[gives(records).NoHash], Ref["NoHash"], Ref[gives(records).Falsy])

    def link(written: object) -> object:
        return gives(Link, "sample.node", written)

    # The paper gives a link no hash of its own: only equality is asked.
    told_apart(*((link(one), link(one)) for one in cases), hashed=False)


class Odd(Enum):
    """Choices without a hash."""

    A = "a"
    B = "b"

    def __eq__(self, other: object) -> bool:
        return self is other

    __hash__ = None


def never_hashed() -> None:
    """No call of the program hashes a link or a record by itself."""

    def holding() -> type[Record]:
        class Holder(Record):
            one: Declared[Ref[gives(records).Held]] = field(
                Link("sample.held", Ref[gives(records).Held])
            )
            maybe: Declared[Ref[gives(records).Held] | None] = field(
                Nullable(Link("sample.held", Ref[gives(records).Held])), default=None
            )

        return Holder

    Holder = gives(holding)  # noqa: N806 - a class

    held = gives(define, "sample.held", 1, gives(records).Held).doctype
    holder = gives(define, "sample.holder", 1, Holder).doctype
    registry = gives(Registry, (gives(Owner, "sample", (held, holder)),))
    answer = gives(registry.find, "sample.holder")
    assert answer.value is holder
    answer = gives(getitem, registry, gives(records).Held)
    assert answer.doctype is held
    answer = gives(operator.eq, registry, registry)
    assert answer is True
    answer = gives(hash, registry)
    assert type(answer) is int
    made = gives(record_from, gives(records).Held, {})
    assert type(made) is Accepted
    record = made.value
    ref = gives(Ref, held, UUID(int=1))
    held_links = gives(record_from, Holder, {"one": ref, "maybe": ref})
    assert type(held_links) is Accepted
    link_holder = held_links.value
    for doctype, value in ((held, record), (holder, link_holder)):
        own = gives(Ref, doctype, UUID(int=2))
        one, two = (gives(own.at, doctype, 1, value) for _ in range(2))
        answer = gives(operator.eq, gives(one.next, value), two)
        assert answer is False
        answer = gives(operator.eq, one, two)
        assert answer is True
        answer = gives(hash, one)
        answer_2 = gives(hash, two)
        same = gives(eq, answer, answer_2)
        assert same
        answer = gives(repr, one)
        assert answer
    moves = (gives(Move, "go", Odd.A, Odd.B),)
    life = gives(Lifecycle, held, gives(records).Held.state, start=Odd.A, moves=moves)
    answer = gives(life.after, "go", Odd.A)
    assert answer.value is Odd.B
    answer = gives(operator.eq, life, life)
    assert answer is True
    answer = gives(hash, life)
    assert type(answer) is int
    answer = gives(repr, life)
    assert answer
    # The limit itself: what holds such a part has no hash, as anywhere in Python.
    for value in (record, gives(Link, "sample.held", Ref[gives(records).Held])):
        answer = said(hash, value)
        assert answer.startswith("TypeError: unhashable type")


def target_names() -> None:
    """A target may be named with any name of K04, also a word of Python's own."""
    for key in ("class.def", "None.True", "a_b.c1", "A.B"):
        link = gives(Link, key, Ref["Node"])
        answer = gives(
            eq, (type(read(link, "target")), read(link, "target")), (str, key)
        )
        assert answer


def crossed_targets() -> None:
    """Every key, every way of writing, on both sides of a comparison."""
    keys = (*lets_in.KEYS, *lets_in.LIKE_KEYS)
    writings = {"class": lets_in.node(), "quoted": "Node", "record": Record}
    made = []
    for key in keys:
        first, second = gives(lets_in.links, key), gives(lets_in.links, key)
        assert set(first) == set(writings)
        for name, link in first.items():
            to = writings[name]
            answer = read(link, "target")
            answer_2 = read(link, "target")
            assert (type(answer), answer_2) == (str, key)
            answer = read(link, "to")
            answer_2 = read(link, "to")
            answer_3 = read(link, "to")
            assert answer is to or (type(answer_2), answer_3) == (str, to)
            answer = read(link, "on_delete")
            assert answer is OnDelete.RESTRICT
            answer = read(link, "value_type")
            assert answer is Ref
            answer = read(link, "written_type")
            assert answer is not None
            made.append((link, second[name]))
    assert len(made) == len(keys) * len(writings)
    told_apart(*made)


def crossed_refs() -> None:
    """A reference to every DocType of a key, with every ID, asked of every link."""
    keys = (*lets_in.KEYS, *lets_in.LIKE_KEYS)
    kinds = {key: gives(lets_in.doctypes, key) for key in keys}
    ends = (lets_in.IDS["one"], lets_in.IDS["highest"])
    refs = [
        (key, gives(Ref, doctype, identity))
        for key in keys
        for doctype, identity in product(kinds[key].values(), ends)
    ]
    refs += [
        (key, gives(Ref, kinds[key]["plain"], one))
        for key, one in product(keys, lets_in.IDS.values())
    ]
    assert len(refs) > len(keys) * len(lets_in.IDS)
    asked = 0
    for target in keys:
        link = gives(lets_in.links, target)["class"]
        for key, ref in refs:
            answer = gives(link.validate, ref)
            if key == target:
                accepted(answer, ref)
            else:
                named = read(rejected(answer, WrongTarget), "target")
                assert named == target
            asked += 1
    assert asked == len(keys) * len(refs)


def crossed_values() -> None:
    """Every value of the list and every state, and references made of them."""
    links = gives(lets_in.links)
    states = gives(lets_in.states).values()
    values = [*lets_in.VALUES.values(), *(one for group in states for one in group)]
    values += [MISSING, *lets_in.IDS.values()]
    asked = 0
    for link, value in product(links.values(), values):
        fault = (
            IsNull if value is None else IsMissing if value is MISSING else WrongType
        )
        rejected(gives(link.validate, value), fault)
        nullable = gives(Nullable, link)
        answer = gives(nullable.validate, value)
        if value is None:
            accepted(answer, None)
        else:
            rejected(answer, fault)
        asked += 1
    assert asked == len(links) * len(values) > 150


def declare(written: object, kind: object) -> type:
    """A record that declares its field so, around this kind."""

    class Declaring(Record):
        one: Declared[written] = field(kind)

    return Declaring


def declaring() -> None:
    """The declaration says the same ``Ref[...]`` as the link, with null if it may."""
    links = gives(lets_in.links)
    writings = {name: read(link, "written_type") for name, link in links.items()}
    asked = 0
    for (name, link), (other, written) in product(links.items(), writings.items()):
        nullable = gives(Nullable, link)
        for declared, kind, right in (
            (written, link, True),
            (written | None, nullable, True),
            (written | None, link, False),
            (written, nullable, False),
        ):
            answer = said(declare, declared, kind)
            if right and name == other:
                assert answer == "made", (name, other)
            else:
                words = "DefinitionError: one: must have its type written as "
                assert answer.startswith(words), (name, other, answer)
            asked += 1
    assert asked == len(links) * len(writings) * 4


def other_classes() -> None:
    """Where the exact class is asked for, a class of the same name is another."""
    good = partial(Link, "sample.node", Ref["Node"])
    words = refusal("sample.node", "must be written as Ref[...]")
    for written in (namesake(type(Ref[gives(records).Node])), namesake(Ref)):
        heard = said(Link, "sample.node", written)
        assert heard == words
    heard = said(Link, namesake(str), Ref["Node"])
    assert heard == refusal("str", "must be an owner and a name")
    rule = refusal("sample.node", "must have a supported rule for deleting")
    heard = said(good, on_delete=namesake(OnDelete))
    assert heard == rule
    link = gives(good)
    rejected(gives(link.validate, namesake(Ref)), WrongType)
    member = gives(Member, "a", link)
    words = refusal("member", "must be a Member")
    for ask in (link_of, may_be_null):
        heard = said(ask, namesake(Member))
        assert heard == words
    for name in (Link, Nullable):
        other = gives(Member, "a", link)
        object.__setattr__(other, "field", namesake(name))
        answer = gives(link_of, other)
        assert answer is None
        answer = gives(may_be_null, other)
        assert answer is False
    answer = gives(link_of, member)
    assert answer is link

    class Claims:
        """What only claims to be a name between quotes."""

        __forward_arg__ = "Node"
        __forward_module__ = None

        @property
        def __class__(self) -> type:
            return ForwardRef

        def __call__(self) -> None:
            pass

    words = refusal("sample.node", "must be written as Ref[...]")
    written = gives(getitem, Ref, Claims())
    heard = said(Link, "sample.node", written)
    assert heard == words


def claimed_ref() -> None:
    """What only claims to be a reference is none."""

    class Claims:
        target = "sample.node"

        @property
        def __class__(self) -> type:
            return Ref

    for link in gives(lets_in.links).values():
        rejected(gives(link.validate, Claims()), WrongType)


def crossed_members() -> None:
    """A member of every name and kind, asked for its link and whether null."""
    link = gives(lets_in.links)["class"]
    plain = [make() for make, _taken, _no in lets_in.KINDS.values()]
    allowed = gives(lets_in.allowed_kinds)
    plain += [gives(one.build, {}, null=False).value for one in allowed]
    states = gives(lets_in.states).values()
    plain += [gives(ChoiceField, choices=type(group[0])) for group in states]
    assert len(plain) == len(lets_in.KINDS) + len(allowed) + len(states)
    names = (*lets_in.FIELD_NAMES, *lets_in.ADDED_ONLY, *lets_in.LIKE_NAMES)
    sources = ("", *lets_in.SOURCES, *lets_in.LIKE_SOURCES)
    cases = (
        (link, link, False),
        (link, gives(Nullable, link), True),
        (None, plain[0], False),
        (None, gives(Nullable, plain[0]), True),
    )
    asked = 0
    for name, source in product(names, sources):
        for found, kind, null in cases:
            member = gives(Member, name, kind, source=source)
            answer = gives(link_of, member)
            assert answer is found, (name, source)
            answer = gives(may_be_null, member)
            assert answer is null, (name, source)
            asked += 1
    assert asked == len(names) * len(sources) * len(cases)
    for kind in plain:
        for inside in (kind, gives(Nullable, kind)):
            answer = gives(link_of, gives(Member, "a", inside))
            assert answer is None, kind


def crossed_counts() -> None:
    """None to three links, each found by its own member."""
    links = list(gives(lets_in.links).values())
    for count in lets_in.HOW_MANY:
        chosen = links[:count]
        members = [gives(Member, f"a{at}", one) for at, one in enumerate(chosen)]
        found = [gives(link_of, one) for one in members]
        assert len(found) == count
        assert all(map(operator.is_, found, chosen))


def keywords() -> None:
    """A name is looked up among Python's words: whole, not by its beginning."""
    words = refusal("sample.node", "must be written as Ref[...]")
    good = partial(Link, "sample.node", Ref["Nonesuch"])
    for name in ("None", "True", "False"):
        again(words, partial(Link, "sample.node", Ref[name]), good)
    for name in ("Non", "Nonesuch", "Tru", "Trues", "i", "iff", "cla", "classic"):
        link = gives(Link, "sample.node", gives(getitem, Ref, name))
        answer = gives(eq, (type(read(link, "to")), read(link, "to")), (str, name))
        assert answer


def held(value: object) -> tuple[object, ...]:
    """The very objects that what is handed in holds."""
    if type(value) is Ref:
        number = value.id.int if type(value.id) is UUID else None
        return (read(value, "target"), value.id, number)
    if type(value) is UUID:
        return (value.int,)
    if type(value) is gives(records).Node:
        return (value.name,)
    return ()


def same_parts(value: object, before: tuple[object, ...]) -> bool:
    after = held(value)
    return len(after) == len(before) and all(map(operator.is_, after, before))


def links() -> list[tuple[str, int, object]]:
    """Every target in every form, with the rule left out and said."""
    assert [(rule.name, rule.value) for rule in OnDelete] == [("RESTRICT", "restrict")]
    made = []
    for key, form, rule in product(KEYS, range(3), ({}, {"on_delete": "said"})):
        how = dict.fromkeys(rule, OnDelete.RESTRICT)
        given = forms()[form]
        link = gives(Link, key, given, **how)
        assert type(link) is Link, (key, form)
        answer = gives(
            eq, (type(read(link, "target")), read(link, "target")), (str, key)
        )
        assert answer, (key, form)
        if form == 1:
            answer = gives(
                eq, (type(read(link, "to")), read(link, "to")), (str, "Node")
            )
            assert answer, (key, form)
        else:
            answer = read(link, "to")
            node = gives(records).Node
            assert answer is (node, "Node", Record)[form], (key, form)
        answer = read(link, "on_delete")
        assert answer is OnDelete.RESTRICT, (key, form)
        answer = read(link, "written_type")
        assert answer is given, (key, form)
        answer = read(link, "value_type")
        assert answer is Ref, (key, form)
        made.append((key, form, link))
    return made


def refusals() -> None:
    good = partial(Link, "sample.node", Ref[gives(records).Node])
    for key, written in product(KEYS, forms()):
        fine = partial(Link, key, written)
        words = refusal(key, "must have a supported rule for deleting")
        for rule in ("restrict", "cascade", None, Other.RESTRICT, OnDelete, [], {}):
            again(words, partial(Link, key, written, on_delete=rule), fine)
    bad_forms = (
        Ref,
        gives(records).Node,
        Ref[int],
        Ref[Ref[gives(records).Node]],
        Ref["a.b"],
    )
    # Another generic class of the core, between whose brackets all is right.
    bad_forms += (
        Defined[gives(records).Node],
        Defined["Node"],
        None,
        "Ref[Node]",
        [gives(records).Node],
        {},
    )
    for key, bad in product(KEYS, bad_forms):
        words = refusal(key, "must be written as Ref[...]")
        again(
            words, partial(Link, key, bad), partial(Link, key, Ref[gives(records).Node])
        )
    targets = ("node", "a.b.c", "", None, "sample._bad", "_sample.node")
    for target, written in product(targets, forms()):
        words = refusal(str(target), "must be an owner and a name")
        again(words, partial(Link, target, written), good)
    for target, shown in (([], "list"), ({}, "dict")):
        words = refusal(shown, "must be an owner and a name")
        again(words, partial(Link, target, Ref[gives(records).Node]), good)


def twice(kind: object, value: object) -> tuple[object, object]:
    """The same question twice running: nothing is kept from it, nothing changed."""
    before = held(value)
    answers = gives(kind.validate, value), gives(kind.validate, value)
    assert same_parts(value, before), before
    return answers


def absent(kinds: list, others: tuple, *, optional: bool) -> None:
    """What is no reference, for every link."""
    for value, fault in others:
        for _target, kind in kinds:
            for answer in twice(kind, value):
                if optional and value is None:
                    accepted(answer, None)
                else:
                    rejected(answer, fault)


def validating(made: list[tuple[str, int, object]]) -> None:
    """Every value for every link, one link after another, there and back."""
    refs = []
    for key, number in product(KEYS, (7, 8)):
        # A text of its own: equal to the link's target, and another object.
        doctype = gives(define, anew(key), 1, gives(records).Node).doctype
        identity = UUID(int=number)
        # Two equal references: each is given back as itself.
        refs += [(key, gives(Ref, doctype, identity)) for _ in range(2)]
    others = (
        (MISSING, IsMissing),
        (None, IsNull),
        (UUID(int=7), WrongType),
        ("sample.node", WrongType),
        (gives(gives(records).Node, name="a"), WrongType),
        (0, WrongType),
        ([], WrongType),
        ({}, WrongType),
    )
    nullable = [(key, gives(Nullable, link)) for key, _form, link in made]
    plain = [(key, link) for key, _form, link in made]
    for kinds, optional in (
        (plain, False),
        (nullable, True),
        (plain[::-1], False),
        (nullable[::-1], True),
    ):
        for key, ref in (*refs, *refs[::-1]):
            for target, kind in kinds:
                for answer in twice(kind, ref):
                    if key == target:
                        accepted(answer, ref)
                    else:
                        error = rejected(answer, WrongTarget)
                        named = read(error, "target")
                        again_named = read(error, "target")
                        assert (type(named), again_named) == (str, target)
        absent(kinds, others, optional=optional)


def reading(made: list[tuple[str, int, object]]) -> None:
    """Ask members of every shape in turn: link, what may be null, and neither."""
    text = gives(TextField, max_length=9)
    members = [
        (gives(Member, "name", text), None, False),
        (gives(Member, "maybe", gives(Nullable, text)), None, True),
    ]
    for (_key, _form, link), name in product(made, ("parent", "node")):
        members.append((gives(Member, name, link), link, False))
        members.append((gives(Member, name, gives(Nullable, link)), link, True))
        members.append(gives(getitem, members, len(members) % 2))
    for member, link, empty in (*members, *reversed(members)):
        found = gives(link_of, member)
        assert found is link, (member.name, empty)
        answer = gives(may_be_null, member)
        assert answer is empty, (member.name, link)
    one = made[0][2]
    good = gives(getitem, gives(getitem, members, 2), 0)
    words = refusal("member", "must be a Member")
    for bad in (one, gives(Nullable, one), None, "name", Member, [], {}):
        again(words, partial(link_of, bad), partial(link_of, good))
        again(words, partial(may_be_null, bad), partial(may_be_null, good))


def comparing(made: list[tuple[str, int, object]]) -> None:
    for (key, form, one), (other_key, other_form, other) in product(made, repeat=2):
        same = (key, form) == (other_key, other_form)
        answer = gives(operator.eq, one, other)
        assert answer is same, (key, form, other_key)
        if same:
            answer = gives(hash, one)
            answer_2 = gives(hash, other)
            assert answer == answer_2, (key, form)


def parts() -> None:
    """Exactly one part different, for a refusal and for a link."""
    told_apart(*((gives(WrongTarget, key), gives(WrongTarget, key)) for key in KEYS))
    cases = list(product(KEYS, forms()))
    told_apart(*((gives(Link, *case), gives(Link, *case)) for case in cases))
    # Quoted names alike at the beginning, at the end, and in case only.
    names = ("Point", "Points", "POINT", "Checkpoint")
    quoted = [gives(getitem, Ref, name) for name in names]
    told_apart(
        *(
            (gives(Link, "crm.point", one), gives(Link, "crm.point", one))
            for one in quoted
        )
    )


def test_the_world_of_links() -> None:
    made = links()
    one_part_of_the_writing()
    refusals()
    keywords()
    namesakes()
    namesake_members()
    without_hash()
    never_hashed()
    target_names()
    crossed_targets()
    crossed_refs()
    crossed_values()
    other_classes()
    claimed_ref()
    declaring()
    crossed_members()
    crossed_counts()
    two_wrong()
    validating(made)
    reading(made)
    comparing(made)
    parts()
