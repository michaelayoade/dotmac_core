"""The small world of K08a: owners of authors who don't know each other (DEC-023)."""

import operator
from dataclasses import fields
from functools import cache, partial
from itertools import combinations, permutations, product
from operator import eq, getitem
from weakref import proxy

import lets_in
from fixed import again, anew, gives, namesake, read, said, told_apart

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, define
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Member, Record, Schema, schema_of
from dotmac_core.text_field import TextField
from dotmac_core.unchangeable import cannot_change


@cache
def classes() -> tuple[type[Record], ...]:
    """Twelve records of one field: ask by ``gives``."""
    word = TextField(max_length=9)

    class C0(Record):
        name: Declared[str] = field(word, default="secret")

    class C1(Record):
        name: Declared[str] = field(word)

    class C2(Record):
        name: Declared[str] = field(word)

    class C3(Record):
        name: Declared[str] = field(word)

    class C4(Record):
        name: Declared[str] = field(word)

    class C5(Record):
        name: Declared[str] = field(word)

    class C6(Record):
        name: Declared[str] = field(word)

    class C7(Record):
        name: Declared[str] = field(word)

    class C8(Record):
        name: Declared[str] = field(word)

    class C9(Record):
        name: Declared[str] = field(word)

    class C10(Record):
        name: Declared[str] = field(word)

    class C11(Record):
        name: Declared[str] = field(word)

    return (C0, C1, C2, C3, C4, C5, C6, C7, C8, C9, C10, C11)


#: Owners in the order of their names; the empty ones stand first, between and last.
FULL = ("aa", "mm", "zz")
EMPTY = ("a0", "bb", "nn", "zzz")
#: Nine DocTypes, three for each full owner: (key, number of the class, revision).
BASE = {
    **{
        name: tuple(
            (f"{name}.{letter}", 3 * place + at, 1) for at, letter in enumerate("abc")
        )
        for place, name in enumerate(FULL)
    },
    **dict.fromkeys(EMPTY, ()),
}


def layout(**changed: tuple[tuple[str, int, int], ...]) -> list[tuple[str, tuple]]:
    """The base, with some owners changed."""
    return [(name, changed.get(name, BASE[name])) for name in sorted(BASE)]


def replaced(name: str, at: int, one: tuple[str, int, int]) -> tuple:
    kinds = BASE[name]
    return (*kinds[:at], one, *kinds[at + 1 :])


def added(name: str, at: int, one: tuple[str, int, int]) -> tuple:
    kinds = BASE[name]
    return (*kinds[: at + 1], one, *kinds[at + 1 :])


def words(spec: list[tuple[str, tuple]]) -> str | None:
    """List every fault with its place; the paper takes the lowest name, then key.

    A class with two keys stands at the higher one. At one place the rules come in
    the order of the paper's table.
    """
    names = [name for name, _kinds in spec]
    found = [
        (name, "", 0, f"{name}: must be an owner once")
        for name in names
        if names.count(name) > 1
    ]
    places = [(name, key, number) for name, own in spec for key, number, _ in own]
    keys = [(name, key) for name, key, _number in places]
    for name, key, number in places:
        if not key.startswith(name + "."):
            found.append((name, key, 1, f"{name}: must not own {key}"))
        if keys.count((name, key)) > 1:
            found.append((name, key, 2, f"{key}: must be there once"))
        lower = [(a, b) for a, b, c in places if c == number and (a, b) < (name, key)]
        if lower:
            rule = f"must have one key, not {min(lower)[1]} and {key}"
            found.append((name, key, 3, f"C{number}: {rule}"))
    return min(found)[3] if found else None


def within_one_owner() -> list[list[tuple[str, tuple]]]:
    """Two faults of one owner that touch other places: every such pair."""
    made = []
    for name in FULL:
        own = BASE[name]
        # (places touched, place changed, what it becomes, what is added)
        single = [({at}, at, own[at], (own[at],)) for at in range(3)]
        for at, (key, number, _revision) in enumerate(own):
            single.append(({at}, at, own[at], ((key, number, 2),)))
        for at, key in product(range(3), ("a.q", "qq.q")):
            single.append(({at}, at, (key, 9 + at, 1), ()))
        for low, high in combinations(range(3), 2):
            twice = (own[high][0], own[low][1], 1)
            single.append(({low, high}, high, twice, ()))
        earlier = [BASE[one] for one in FULL if one < name]
        for kinds, at in product(earlier, range(3)):
            single.append(({at}, at, (own[at][0], kinds[1][1], 1), ()))
        for (first, at, one, more), (second, to, two, rest) in combinations(single, 2):
            # A key doubled as it is and in another revision may stand at once.
            if not first & second or (first == second and one == two == own[at]):
                changed = list(own)
                changed[at], changed[to] = one, two
                made.append(layout(**{name: (*changed, *more, *rest)}))
    return made


def two_faults() -> list[list[tuple[str, tuple]]]:
    """One fault in each of two owners, and two in one owner."""
    made = []

    def faulty(name: str, kind: str) -> list[tuple[str, tuple]]:
        other = {"aa": 9, "mm": 10, "zz": 11}[name]
        if kind == "misplaced":
            return [(name, replaced(name, 1, ("qq.q", other, 1)))]
        if kind == "key":
            return [(name, added(name, 1, (f"{name}.b", other, 1)))]
        if kind == "class":
            number = BASE[name][0][1]
            return [(name, replaced(name, 2, (f"{name}.c", number, 1)))]
        return [(name, BASE[name]), (name, ())]

    kinds = ("misplaced", "key", "class", "twice")
    for (low, high), first, second in product(combinations(FULL, 2), kinds, kinds):
        spec = [one for one in layout() if one[0] not in (low, high)]
        made.append([*spec, *faulty(low, first), *faulty(high, second)])
    return made


def faults() -> list[list[tuple[str, tuple]]]:
    """Each fault at each place: first, middle and last owner and DocType."""
    made = []
    for name, at in product(FULL, range(3)):
        key, number, _revision = BASE[name][at]
        other = FULL[(FULL.index(name) + 1) % 3]
        wrongs = ("a.q", f"{name}x.q", f"{other}.q", "zzzz.q")
        twins = ((key, number, 1), (key, number, 2), (key, 9, 1))
        made += [layout(**{name: replaced(name, at, (one, 9, 1))}) for one in wrongs]
        made += [layout(**{name: added(name, at, twin)}) for twin in twins]
    for empty, wrong in product(EMPTY, ("aa.q", "qq.q")):
        made.append(layout(**{empty: ((wrong, 9, 1),)}))
    places = list(product(FULL, range(3)))
    for (name, at), (other, to) in combinations(places, 2):
        key = BASE[other][to][0]
        number = BASE[name][at][1]
        if name == other:
            kinds = list(BASE[name])
            kinds[to] = (key, number, 1)
            made.append(layout(**{name: tuple(kinds)}))
        else:
            made.append(layout(**{other: replaced(other, to, (key, number, 1))}))
    for name in sorted(BASE):
        copies = (BASE[name], (), ((f"{name}.z", 9, 1),))
        made += [[*layout(), (name, copy)] for copy in copies]
    return made


def built(spec: list[tuple[str, tuple]], kinds: dict) -> tuple[object, ...]:
    """The owners of a specification, made by the program."""
    return tuple(
        # Equal names are objects of their own.
        gives(Owner, anew(name), tuple(kinds[one] for one in own))
        for name, own in spec
    )


def orders(spec: list[tuple[str, tuple]]) -> tuple[list, ...]:
    """As given, all backwards, and begun in the middle."""
    back = [(name, own[::-1]) for name, own in spec[::-1]]
    half = len(spec) // 2
    return spec, back, spec[half:] + spec[:half]


def doctypes(specs: list) -> dict:
    """One DocType for each (key, class, revision) that is used."""
    made = {}
    for spec in specs:
        for _name, own in spec:
            for one in own:
                if one not in made:
                    key, number, revision = one
                    answer = gives(define, key, revision, gives(classes)[number])
                    made[one] = answer.doctype
    return made


def made_as_said(spec: list, owners: tuple, kinds: dict) -> Registry:
    """Make a registry and look at all that it keeps, object by object."""
    registry = gives(Registry, owners)
    assert type(registry) is Registry
    order = sorted(range(len(spec)), key=lambda at: spec[at][0])
    assert type(registry.owners) is tuple
    assert len(registry.owners) == len(owners)
    assert all(a is owners[at] for a, at in zip(registry.owners, order, strict=True))
    listed = [kinds[one] for _name, own in sorted(spec) for one in sorted(own)]
    answer = read(registry, "doctypes")
    assert type(answer) is tuple
    answer = read(registry, "doctypes")
    assert len(answer) == len(listed)
    answer = read(registry, "doctypes")
    assert all(a is b for a, b in zip(answer, listed, strict=True))
    return registry


def judging() -> None:
    specs = [layout(), [], [(name, ()) for name in EMPTY]]
    specs += faults() + two_faults() + within_one_owner()
    kinds = doctypes(specs)
    good = built(layout(), kinds)
    for spec in specs:
        expected = words(spec)
        for turned in orders(spec):
            owners = built(turned, kinds)
            if expected is None:
                made_as_said(turned, owners, kinds)
            else:
                words_of = f"DefinitionError: {expected}"
                again(words_of, partial(Registry, owners), partial(Registry, good))


def asked(registry: Registry, held: dict, keys: dict, others: tuple) -> None:
    """Every class and key, those that are there and those that aren't."""
    for number, record in enumerate(gives(classes)):
        if number in held:
            found = gives(registry.__getitem__, record)
            assert type(found) is Defined, number
            assert found.doctype is held[number], number
        else:
            words_of = f"DefinitionError: C{number}: must be in the registry"
            good = partial(registry.__getitem__, gives(classes)[min(held)])
            again(words_of, partial(registry.__getitem__, record), good)
    unknown = ("aa.d", "a.a", "AA.a", "Aa.A", " aa.a ", "aa", "", None, 5)
    asked_for = (*keys, *others, *unknown, [], {}, *others, *keys)
    # Each twice running.
    for key in (one for one in asked_for for _ in range(2)):
        answer = gives(registry.find, key)
        if type(key) is str and key in keys:
            assert type(answer) is Accepted, key
            assert answer.value is keys[key], key
        else:
            text = key if type(key) is str else ""
            assert type(answer) is Rejected, key
            assert type(answer.errors) is tuple, key
            assert [type(error) for error in answer.errors] == [UnknownDocType], key
            told = read(gives(getitem, answer.errors, 0), "key")
            answer = gives(eq, (type(told), told), (str, text))
            assert answer, key


def looking_up() -> None:
    """Registries side by side, asked in turn and after a refusal."""
    one = layout()
    other = layout(
        aa=replaced("aa", 0, ("aa.a", 9, 1)),
        mm=(*replaced("mm", 1, ("mm.b", 4, 2)), ("mm.d", 10, 1)),
        zz=(),
    )
    both = []
    # The last is equal to the first, made of DocTypes of its own.
    for spec in (one, other, one):
        kinds = doctypes([spec])
        for turned in orders(spec):
            owners = built(turned, kinds)
            for owner, (name, own) in zip(owners, turned, strict=True):
                assert (type(owner.name), owner.name) == (str, name), turned
                answer = read(owner, "doctypes")
                assert type(answer) is tuple, turned
                answer = read(owner, "doctypes")
                assert len(answer) == len(own), turned
                expected = [kinds[kind] for kind in sorted(own)]
                answer = read(owner, "doctypes")
                assert all(map(operator.is_, answer, expected)), turned
            registry = made_as_said(turned, owners, kinds)
            shown = gives(repr, registry)
            assert "secret" not in shown, shown
            held = {kind[1]: kinds[kind] for _name, own in spec for kind in own}
            keys = {kind[0]: kinds[kind] for _name, own in spec for kind in own}
            for part in (*(name for name, _own in spec), *keys):
                assert part in shown, (part, shown)
            both.append((registry, held, keys))
    every = tuple(dict.fromkeys(key for _r, _h, keys in both for key in keys))
    for first, second in ((3, 0), (0, 3), (1, 5), (4, 2), (0, 6), (7, 1)):
        for turn in (first, second, first):
            asked(*both[turn], every)


def derived() -> None:
    """The owners are all a registry holds; its DocTypes are read from them."""
    kinds = doctypes([layout()])
    owners = built(layout(), kinds)
    registry = gives(Registry, owners)
    assert [part.name for part in fields(Registry)] == ["owners"]
    expected = [one for owner in registry.owners for one in read(owner, "doctypes")]
    for _ in range(2):
        held = read(registry, "doctypes")
        assert type(held) is tuple
        assert len(held) == len(expected)
        assert all(map(operator.is_, held, expected))
    # Python 3.12 refuses with a ``TypeError`` here (slots and a frozen class).
    refusals = ("FrozenInstanceError", "TypeError", "AttributeError")
    for call in (
        partial(setattr, registry, "doctypes", ()),
        partial(object.__setattr__, registry, "doctypes", ()),
        partial(delattr, registry, "doctypes"),
    ):
        heard = said(call)
        assert heard.partition(":")[0] in refusals, heard
    answer = read(registry, "doctypes")
    assert all(map(operator.is_, answer, expected))


def owners_and_registries() -> None:
    """What may not be an owner, or a tuple of owners, in every position."""
    kinds = doctypes([layout()])
    record = gives(classes)[0]
    good = tuple(kinds.values())[:2]
    fine = partial(Owner, "aa", good)
    rule = "must be ASCII letters, digits and _, starting with a letter"
    for name, shown in (
        ("", ""),
        ("a b", "a b"),
        ("_a", "_a"),
        (None, "None"),
        (3, "3"),
        ("a.b", "a.b"),
        ([], "list"),
        ({}, "dict"),
    ):
        again(f"DefinitionError: {shown}: {rule}", partial(Owner, name, good), fine)
    wrong = "DefinitionError: aa: must have a tuple of DocTypes"
    for bad in (None, record, "x", read(good[0], "key"), [], {}):
        for at in range(3):
            mixed = (*good[:at], bad, *good[at:])
            again(wrong, partial(Owner, "aa", mixed), fine)
    for bad in (list(good), None, good[0]):
        again(wrong, partial(Owner, "aa", bad), fine)
    owners = built(layout()[:2], kinds)
    fine = partial(Registry, owners)
    wrong = "DefinitionError: owners: must be a tuple of owners"
    for bad in (None, good[0], "x", record, [], {}):
        for at in range(3):
            mixed = (*owners[:at], bad, *owners[at:])
            again(wrong, partial(Registry, mixed), fine)
    for bad in (list(owners), None, owners[0]):
        again(wrong, partial(Registry, bad), fine)


#: Keys whose owners or names begin alike, and those that nobody has.
ALIKE = ("crm.point", "crm.points", "crmplus.point", "sample.seek", "sample.seeker")
# In case only, and alike at the end.
ALIKE += ("CRM.point", "crm.Point", "crm.checkpoint")
NEAR = ("crm.poin", "crm.pointss", "crmplu.point", "cr.point", "crm.point ", "crm")
NEAR += ("sample.see", "sample.seekers", "sampl.seek")


def extensions() -> None:
    """Owners and registries whose DocTypes differ only in what was added."""
    own = gives(schema_of, gives(classes)[0])
    added = [()] + [(name,) for name in "ab"] + [("a", "b"), ("a", "c")]

    def made(names: tuple) -> object:
        wide = own
        if names:
            members = tuple(
                gives(Member, one, gives(TextField, max_length=3)) for one in names
            )
            wide = gives(own.extended, "hr", gives(Schema, "Added", members))
        kind = gives(define, "sample.wide", 1, gives(classes)[0], schema=wide).doctype
        return gives(Owner, "sample", (kind,))

    told_apart(*((made(one), made(one)) for one in added))
    told_apart(
        *(
            (gives(Registry, (made(one),)), gives(Registry, (made(one),)))
            for one in added
        )
    )
    gone = proxy(Gone())
    words = "DefinitionError: sample: must have a tuple of DocTypes"
    kind = gives(define, "sample.wide", 1, gives(classes)[0]).doctype
    for items in ((gone, kind), (kind, gone)):
        good = partial(Owner, "sample", (kind,))
        again(words, partial(Owner, "sample", items), good)
    owner = gives(Owner, "sample", (kind,))
    words = "DefinitionError: owners: must be a tuple of owners"
    for owners in ((gone, owner), (owner, gone)):
        again(words, partial(Registry, owners), partial(Registry, (owner,)))


class Gone:
    pass


def named_alike() -> None:
    """A class that only has the name of the needed one is another class."""
    kind = gives(define, "sample.wide", 1, gives(classes)[0]).doctype
    owner = gives(Owner, "sample", (kind,))
    registry = gives(Registry, (owner,))
    tuples = type("tuple", (tuple,), {})
    words = "DefinitionError: sample: must have a tuple of DocTypes"
    again(
        words,
        partial(Owner, "sample", tuples((kind,))),
        partial(Owner, "sample", (kind,)),
    )
    words = "DefinitionError: owners: must be a tuple of owners"
    held = ("name", "doctypes")
    double = type("Owner", (), dict(zip(held, ("sample", (kind,)), strict=True)))
    for bad in (tuples((owner,)), (double(),), (owner, double())):
        again(words, partial(Registry, bad), partial(Registry, (owner,)))
    text = type("str", (str,), {})
    for _ in range(2):
        answer = gives(registry.find, text("sample.wide"))
        assert type(answer) is Rejected
        found = [(type(one), read(one, "key")) for one in answer.errors]
        assert found == [(UnknownDocType, "")]
        answer = gives(registry.find, "sample.wide")
        assert answer.value is kind


class Unhashable(type(Record)):
    """A class of records that has no hash."""

    __hash__ = None


class Alike(type(Record)):
    """Classes of records that all call themselves equal, with one hash."""

    def __eq__(cls, other: object) -> bool:
        return type(other) is Alike

    def __hash__(cls) -> int:
        return 1


def metaclassed() -> tuple[type[Record], type[Record], type[Record]]:
    """A record of an unhashable class and two of classes that call themselves equal."""

    class NoHash(Record, metaclass=Unhashable):
        name: Declared[str] = field(TextField(max_length=3))

    class Left(Record, metaclass=Alike):
        name: Declared[str] = field(TextField(max_length=3))

    class Right(Record, metaclass=Alike):
        name: Declared[str] = field(TextField(max_length=3))

    return NoHash, Left, Right


def by_which_class() -> None:
    """A class is told by which it is, not by its hash or by what it says."""
    none, left, right = gives(metaclassed)
    records = {"sample.left": left, "sample.right": right, "sample.none": none}
    kinds = [gives(define, key, 1, one).doctype for key, one in records.items()]
    for turned in permutations(kinds):
        owner = gives(Owner, "sample", turned)
        registry = gives(Registry, (owner,))
        for kind in kinds:
            answer = gives(getitem, registry, kind.record)
            assert answer.doctype is kind
            answer = gives(registry.find, read(kind, "key"))
            assert answer.value is kind
        for kind in kinds:
            others = tuple(one for one in kinds if one is not kind)
            without = gives(Registry, (gives(Owner, "sample", others),))
            words = f"DefinitionError: {kind.record.__name__}: must be in the registry"
            heard = said(getitem, without, kind.record)
            assert heard == words

    def one_of(kind: object) -> tuple[object, object]:
        owner = gives(Owner, "sample", (kind,))
        return owner, gives(Registry, (owner,))

    owners, registries = zip(*(one_of(kind) for kind in kinds * 2), strict=True)
    for made in (owners, registries):
        told_apart(*zip(made[:3], made[3:], strict=True))
    for kind in kinds:
        twice = (kind, gives(define, "sample.z", 1, kind.record).doctype)
        rule = f"must have one key, not {read(kind, 'key')} and sample.z"
        words = f"DefinitionError: {kind.record.__name__}: {rule}"
        owner = gives(Owner, "sample", twice)
        heard = said(Registry, (owner,))
        assert heard == words


def refusal(subject: str, rule: str) -> str:
    return f"DefinitionError: {subject}: {rule}"


def whatever_revision_or_extension() -> None:
    """A key is there once and a class has one key, however its DocTypes differ."""
    left = gives(metaclassed)[1]
    member = gives(Member, "more", gives(TextField, max_length=3))
    wide = gives(
        gives(schema_of, left).extended, "hr", gives(Schema, "Added", (member,))
    )

    def kind(key: str, revision: int, schema: Schema | None = None) -> object:
        return gives(define, key, revision, left, schema=schema).doctype

    plain, later = kind("sample.a", 1), kind("sample.a", 2)
    extended = kind("sample.a", 1, wide)
    others = (kind("sample.b", 1), kind("sample.b", 2), kind("sample.b", 1, wide))
    for one, other in product((plain, later, extended), others):
        words = refusal("Left", "must have one key, not sample.a and sample.b")
        for pair in ((one, other), (other, one)):
            owner = gives(Owner, "sample", pair)
            again(words, partial(Registry, (owner,)), partial(Registry, ()))
    for one, other in combinations((plain, later, extended), 2):
        owner = gives(Owner, "sample", (one, other))
        words = refusal("sample.a", "must be there once")
        again(words, partial(Registry, (owner,)), partial(Registry, ()))
    for one in (later, extended):
        registry = gives(Registry, (gives(Owner, "sample", (one,)),))
        answer = gives(getitem, registry, left)
        assert answer.doctype is one
        answer = gives(registry.find, "sample.a")
        assert answer.value is one


def names_and_counts() -> None:
    """Every name that K04 allows, an owner three times, a name that isn't first."""
    left = gives(metaclassed)[1]
    for name in ("class", "None", "def", "a_b", "a1", "A"):
        key = f"{name}.node"
        kind = gives(define, key, 1, left).doctype
        registry = gives(Registry, (gives(Owner, name, (kind,)),))
        answer = gives(registry.find, key)
        assert answer.value is kind, name
    empty = gives(Owner, "node", ())
    for count in (2, 3, 4):
        words = refusal("node", "must be an owner once")
        again(words, partial(Registry, (empty,) * count), partial(Registry, (empty,)))
    for key in ("a.node", "nodes.a", "anode.a"):
        kind = gives(define, key, 1, left).doctype
        owner = gives(Owner, "node", (kind,))
        words = refusal("node", f"must not own {key}")
        again(words, partial(Registry, (owner,)), partial(Registry, (empty,)))


def one_owner(*kinds: object) -> object:
    return gives(Owner, "sample", kinds)


def crossed_forms() -> None:
    """Every two DocTypes of the list: of one key, and of one class under two."""
    first, second = gives(lets_in.doctypes), gives(lets_in.doctypes)
    others = gives(lets_in.doctypes, "sample.other")
    assert len(first) == len(second) == len(others) > 9
    empty = partial(Registry, ())
    for (name, one), (other, two) in product(first.items(), second.items()):
        words = refusal("sample.node", "must be there once")
        owner = one_owner(one, two)
        heard = said(Registry, (owner,))
        assert heard == words, (name, other)
    for (name, one), (other, two) in product(first.items(), others.items()):
        owner = one_owner(one, two)
        if one.record is two.record:
            rule = "must have one key, not sample.node and sample.other"
            again(refusal("Node", rule), partial(Registry, (owner,)), empty)
        else:
            registry = gives(Registry, (owner,))
            answer = gives(getitem, registry, one.record)
            assert answer.doctype is one, (name, other)
            answer = gives(getitem, registry, two.record)
            assert answer.doctype is two, (name, other)
    pairs = []
    for name, kind in first.items():
        made = (one_owner(kind), one_owner(second[name]))
        registries = tuple(gives(Registry, (one,)) for one in made)
        registry = registries[0]
        answer = gives(getitem, registry, kind.record)
        assert answer.doctype is kind, name
        answer = gives(registry.find, "sample.node")
        assert answer.value is kind, name
        held = read(registry, "doctypes")
        assert len(held) == 1
        answer = gives(getitem, held, 0)
        assert answer is kind, name
        # A class of the same name that isn't there is told by that name alone.
        missing = lets_in.other_node() if name != "another class" else lets_in.node()
        words = refusal("Node", "must be in the registry")
        heard = said(getitem, registry, missing)
        assert heard == words, name
        pairs.append(registries)
    assert len(pairs) == len(first)
    told_apart(*pairs)


def crossed_keys() -> None:
    """Every key: found by itself alone, and owned by its own owner alone."""
    keys = (*lets_in.KEYS, *lets_in.LIKE_KEYS)
    kinds = {key: gives(lets_in.doctypes, key)["plain"] for key in keys}
    asked = 0
    for key in keys:
        name = key.partition(".")[0]
        owner = gives(Owner, name, (kinds[key],))
        registry = gives(Registry, (owner,))
        for other in keys:
            answer = gives(registry.find, other)
            if other == key:
                assert answer.value is kinds[key]
            else:
                assert type(answer) is Rejected, (key, other)
                found = [read(one, "key") for one in answer.errors]
                assert found == [other]
            asked += 1
        for wrong in (*lets_in.SOURCES, *lets_in.LIKE_SOURCES):
            if wrong != name:
                holder = gives(Owner, wrong, (kinds[key],))
                words = refusal(wrong, f"must not own {key}")
                heard = said(Registry, (holder,))
                assert heard == words
    assert asked == len(keys) ** 2


def crossed_values() -> None:
    """Every value of the list and every state, where a key or a class is asked for."""
    kind = gives(lets_in.doctypes)["plain"]
    registry = gives(Registry, (one_owner(kind),))
    states = gives(lets_in.states).values()
    values = [*lets_in.VALUES.values(), *(one for group in states for one in group)]
    assert len(values) > 50
    for value in values:
        answer = gives(registry.find, value)
        assert type(answer) is Rejected, value
        text = value if type(value) is str else ""
        found = [(type(one), read(one, "key")) for one in answer.errors]
        assert found == [(UnknownDocType, text)]
        for call in (partial(getitem, registry, value), partial(Owner, "a", value)):
            words = said(call)
            if call.func is Owner and type(value) is tuple and not value:
                assert words == "made"
            else:
                assert words.startswith("DefinitionError: "), (value, words)
        heard = said(Registry, value)
        assert heard == (
            "made"
            if type(value) is tuple and (not value)
            else refusal("owners", "must be a tuple of owners")
        ), value


def named_in_the_message() -> None:
    """What is no class is named as every refused value is (DP03)."""
    kind = gives(lets_in.doctypes)["plain"]
    registry = gives(Registry, (one_owner(kind),))
    states = gives(lets_in.states).values()
    values = [*lets_in.VALUES.values(), *(one for group in states for one in group)]
    values += ["sample.node", None, 1, 1.5]
    for value in values:
        if type(value) is str:
            shown = value
        elif value is None or type(value) is int:
            shown = str(value)
        else:
            shown = type(value).__name__
        words = refusal(shown, "must be in the registry")
        heard = said(getitem, registry, value)
        assert heard == words, value


def crossed_counts() -> None:
    """None to three owners, each with none to three DocTypes."""
    names = ("a", "ab", "ba")
    records = iter(gives(classes))
    kinds = {
        name: [
            gives(define, f"{name}.k{at}", 1, next(records)).doctype for at in range(3)
        ]
        for name in names
    }

    def registry(owners: int, count: int) -> object:
        chosen = [
            gives(Owner, name, tuple(kinds[name][:count])) for name in names[:owners]
        ]
        return gives(Registry, tuple(reversed(chosen)))

    made = []
    for owners, count in product(lets_in.HOW_MANY, lets_in.HOW_MANY):
        one = registry(owners, count)
        expected = [kind for name in names[:owners] for kind in kinds[name][:count]]
        answer = read(one, "doctypes")
        assert len(answer) == len(expected) == owners * count
        answer = read(one, "doctypes")
        assert all(map(operator.is_, answer, expected))
        for kind in expected:
            answer = gives(getitem, one, kind.record)
            assert answer.doctype is kind
        if count == 0 or owners:
            made.append((one, registry(owners, count)))
    # With no owner, the number of DocTypes of each changes nothing.
    assert len(made) == 1 + 3 * len(lets_in.HOW_MANY)
    told_apart(*made)


def other_classes() -> None:
    """Where the exact class is asked for, a class of the same name is another."""
    kind = gives(define, "sample.wide", 1, gives(classes)[0]).doctype
    owner = gives(Owner, "sample", (kind,))
    registry = gives(Registry, (owner,))
    words = refusal("sample", "must have a tuple of DocTypes")
    other = namesake(type(kind))
    for items in (namesake(tuple), (other,), (kind, other)):
        heard = said(Owner, "sample", items)
        assert heard == words
    rule = "must be ASCII letters, digits and _, starting with a letter"
    heard = said(Owner, namesake(str), ())
    assert heard == refusal("str", rule)
    words = refusal("owners", "must be a tuple of owners")
    for owners in (namesake(tuple), (namesake(Owner),), (owner, namesake(Owner))):
        heard = said(Registry, owners)
        assert heard == words
    answer = gives(registry.find, namesake(str))
    assert type(answer) is Rejected
    found = [(type(one), read(one, "key")) for one in answer.errors]
    assert found == [(UnknownDocType, "")]
    words = refusal("C0", "must be in the registry")
    heard = said(getitem, registry, namesake(gives(classes)[0]))
    assert heard == words
    for value, other in ((owner, Owner), (registry, Registry)):
        answer = gives(operator.eq, value, namesake(other))
        assert answer is False


def two_wrong() -> None:
    """Two parts wrong at once end in the words of one of them, and nothing else."""
    kinds = doctypes([layout()])
    record = gives(classes)[0]
    rule = "must be ASCII letters, digits and _, starting with a letter"
    bad_kinds = (None, record, [], (None,), (record,), ([],))
    for name, shown in (("", ""), ("a b", "a b"), (None, "None"), ([], "list")):
        for bad in bad_kinds:
            allowed = (
                f"DefinitionError: {shown}: {rule}",
                f"DefinitionError: {shown}: must have a tuple of DocTypes",
            )
            answer = said(partial(Owner, name, bad))
            assert answer in allowed, (name, bad)
    # An item that is no owner, beside owners that can't stand together.
    owners = built(layout()[:2], kinds)
    words_of = "DefinitionError: owners: must be a tuple of owners"
    for bad in (None, "x", record, []):
        for mixed in ((bad, *owners, owners[0]), (*owners, owners[0], bad)):
            allowed = (words_of, "DefinitionError: a0: must be an owner once")
            answer = said(partial(Registry, mixed))
            assert answer in allowed, mixed


def alike() -> None:
    """Keys and owners that begin alike, each way: there, or not there."""
    kinds = {
        key: gives(define, key, 1, gives(classes)[at]).doctype
        for at, key in enumerate(ALIKE)
    }
    for size in range(1, len(ALIKE) + 1):
        for there in combinations(ALIKE, size):
            # The names and the keys as they stand, and both backwards.
            for turn in (1, -1):
                spec = [
                    (name, tuple(key for key in there if key.split(".")[0] == name))
                    for name in ("CRM", "crm", "crmplus", "sample")[::turn]
                ]
                owners = tuple(
                    gives(Owner, name, tuple(kinds[key] for key in own[::turn]))
                    for name, own in spec
                )
                for owner, (_name, own) in zip(owners, spec, strict=True):
                    expected = [kinds[key] for key in sorted(own)]
                    answer = read(owner, "doctypes")
                    assert len(answer) == len(expected), there
                    answer = read(owner, "doctypes")
                    assert all(map(operator.is_, answer, expected)), there
                named = {key: kinds[key] for _name, own in spec for key in own}
                registry = made_as_said(spec, owners, named)
            held = {ALIKE.index(key): kinds[key] for key in there}
            asked(registry, held, named, (*ALIKE, *NEAR))
    for name, key in (("crm", "crmplus.point"), ("crmplus", "crm.point")):
        words_of = f"DefinitionError: {name}: must not own {key}"
        owner = gives(Owner, name, (kinds[key],))
        good = gives(Owner, key.split(".")[0], (kinds[key],))
        again(words_of, partial(Registry, (owner,)), partial(Registry, (good,)))


def cases() -> None:
    """Which refusal comes first, where keys and names differ in case only."""
    keys = ("CRM.point", "crm.Point", "crm.point", "crm.other")
    kinds = {
        key: gives(define, key, 1, gives(classes)[at]).doctype
        for at, key in enumerate(keys)
    }
    # Each composition has two faults; the lower by code point is named.
    for owners, words_of in (
        (
            (("crm", ("CRM.point",)), ("CRM", ("crm.other",))),
            "CRM: must not own crm.other",
        ),
        (
            (("crm", ("crm.point", "crm.Point", "crm.point", "crm.Point")),),
            "crm.Point: must be there once",
        ),
        (
            (("CRM", ("crm.point",)),),
            "CRM: must not own crm.point",
        ),
    ):
        made = tuple(
            gives(Owner, name, tuple(kinds[key] for key in own)) for name, own in owners
        )
        good = gives(Owner, "crm", (kinds["crm.point"],))
        refused = f"DefinitionError: {words_of}"
        again(refused, partial(Registry, made), partial(Registry, (good,)))


def parts() -> None:
    """Exactly one part different, for every part of each class, made apart."""
    keys = (*ALIKE, *NEAR, "")
    told_apart(*((gives(UnknownDocType, k), gives(UnknownDocType, k)) for k in keys))

    def owner(name: str, own: tuple[tuple[str, int], ...]) -> Owner:
        made = tuple(
            gives(
                define, key, revision, gives(classes)[0 if key.endswith(".seek") else 1]
            ).doctype
            for key, revision in own
        )
        return gives(Owner, name, made)

    both = (("crm.seek", 1), ("crm.seeker", 1))
    owners = [
        ("crm", ()),
        ("crm2", ()),
        ("crmplus", ()),
        ("crm", both[:1]),
        ("crm", both[1:]),
        ("crm", both),
        ("crm", (("crm.seek", 2),)),
        ("sample", both[:1]),
    ]
    told_apart(*((owner(*case), owner(*case)) for case in owners))
    compositions = [
        (),
        (("crm", ()),),
        (("crm2", ()),),
        (("crmplus", ()),),
        (("crm", both[:1]),),
        (("crm", both[:1]), ("crm2", ())),
        (("crm", both[:1]), ("crmplus", ())),
        (("crm", both),),
    ]

    def registry(composition: tuple) -> Registry:
        return gives(Registry, tuple(owner(*case) for case in composition))

    told_apart(*((registry(case), registry(case)) for case in compositions))
    # A field left out of the equality would make it count as changeable.
    for case in compositions:
        answer = gives(cannot_change, registry(case))
        assert answer is True, case


def test_the_world_of_registries() -> None:
    judging()
    looking_up()
    derived()
    owners_and_registries()
    two_wrong()
    extensions()
    named_alike()
    by_which_class()
    whatever_revision_or_extension()
    names_and_counts()
    other_classes()
    named_in_the_message()
    crossed_forms()
    crossed_keys()
    crossed_values()
    crossed_counts()
    alike()
    cases()
    parts()
