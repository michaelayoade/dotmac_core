"""The small world of K08a: owners of authors who don't know each other (DEC-023)."""

from itertools import combinations, product

from fixed import gives, said

from dotmac_core.declared import Declared, field
from dotmac_core.doctype import Defined, define
from dotmac_core.fields import Accepted, Rejected
from dotmac_core.registry import Owner, Registry, UnknownDocType
from dotmac_core.schema import Record
from dotmac_core.text_field import TextField

WORD = TextField(max_length=9)


class C0(Record):
    name: Declared[str] = field(WORD, default="secret")


class C1(Record):
    name: Declared[str] = field(WORD)


class C2(Record):
    name: Declared[str] = field(WORD)


class C3(Record):
    name: Declared[str] = field(WORD)


class C4(Record):
    name: Declared[str] = field(WORD)


class C5(Record):
    name: Declared[str] = field(WORD)


class C6(Record):
    name: Declared[str] = field(WORD)


class C7(Record):
    name: Declared[str] = field(WORD)


class C8(Record):
    name: Declared[str] = field(WORD)


class C9(Record):
    name: Declared[str] = field(WORD)


class C10(Record):
    name: Declared[str] = field(WORD)


class C11(Record):
    name: Declared[str] = field(WORD)


CLASSES = (C0, C1, C2, C3, C4, C5, C6, C7, C8, C9, C10, C11)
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
    """The paper's rule, plainly: the lowest name first, then the lowest key."""
    names = [name for name, _kinds in spec]
    keys_of_class: dict[int, str] = {}
    for name, kinds in sorted(spec):
        if names.count(name) > 1:
            return f"{name}: must be an owner once"
        keys = [key for key, _number, _revision in kinds]
        for key, number, _revision in sorted(kinds):
            if key.split(".")[0] != name:
                return f"{name}: must not own {key}"
            if keys.count(key) > 1:
                return f"{key}: must be there once"
            if number in keys_of_class:
                first = keys_of_class[number]
                return f"C{number}: must have one key, not {first} and {key}"
            keys_of_class[number] = key
    return None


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
    for name, at, to, key in product(FULL, range(3), range(3), ("a.q", "qq.q")):
        if at != to:
            kinds_of = list(replaced(name, at, (key, 9, 1)))
            kinds_of.append(BASE[name][to])
            made.append(layout(**{name: tuple(kinds_of)}))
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
        gives(Owner, name, tuple(kinds[one] for one in own)) for name, own in spec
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
                    answer = gives(define, key, revision, CLASSES[number])
                    made[one] = answer.doctype
    return made


def judging() -> None:
    specs = [layout(), [], [(name, ()) for name in EMPTY]]
    specs += faults() + two_faults()
    kinds = doctypes(specs)
    for number, spec in enumerate(specs):
        expected = words(spec)
        answer = "made" if expected is None else f"DefinitionError: {expected}"
        for turned in orders(spec):
            owners = built(turned, kinds)
            assert said(Registry, owners) == answer, (number, answer)


def asked(registry: Registry, held: dict[int, object], keys: dict[str, object]) -> None:
    """Every class and key, those that are there and those that aren't."""
    for number, record in enumerate(CLASSES):
        if number in held:
            found = gives(registry.__getitem__, record)
            assert type(found) is Defined, number
            assert found.doctype is held[number], number
        else:
            words_of = f"DefinitionError: C{number}: must be in the registry"
            assert said(registry.__getitem__, record) == words_of, number
    for key in (*keys, "aa.d", "a.a", "AA.a", "aa", "", None, 5, *keys):
        answer = gives(registry.find, key)
        if key in keys:
            assert type(answer) is Accepted, key
            assert answer.value is keys[key], key
        else:
            text = key if type(key) is str else ""
            assert answer == Rejected((UnknownDocType(text),)), key


def looking_up() -> None:
    """Two registries side by side, asked in turn and after a refusal."""
    one = layout()
    other = layout(
        aa=replaced("aa", 0, ("aa.a", 9, 1)),
        mm=replaced("mm", 1, ("mm.b", 4, 2)),
        zz=(),
    )
    kinds = doctypes([one, other])
    both = []
    for spec in (one, other):
        for turned in orders(spec):
            registry = gives(Registry, built(turned, kinds))
            names = [name for name, _own in sorted(spec)]
            assert [owner.name for owner in registry.owners] == names, turned
            listed = [kinds[kind] for _name, own in sorted(spec) for kind in own]
            shown = gives(repr, registry)
            assert "secret" not in shown, shown
            for part in (*names, *(kind.key for kind in listed)):
                assert part in shown, (part, shown)
            assert len(registry.doctypes) == len(listed), turned
            assert all(map(lambda a, b: a is b, registry.doctypes, listed)), turned
            held = {kind[1]: kinds[kind] for _name, own in spec for kind in own}
            keys = {kind[0]: kinds[kind] for _name, own in spec for kind in own}
            both.append((registry, held, keys))
    for first, second in ((0, 3), (3, 0), (1, 5), (4, 2)):
        for turn in (first, second, first):
            asked(*both[turn])


def owners_and_registries() -> None:
    """What may not be an owner, or a tuple of owners, in every position."""
    kinds = doctypes([layout()])
    good = tuple(kinds.values())[:2]
    rule = "must be ASCII letters, digits and _, starting with a letter"
    for name in ("", "a b", "_a", None, 3, "a.b"):
        assert said(Owner, name, good) == f"DefinitionError: {name}: {rule}", name
    wrong = "DefinitionError: aa: must have a tuple of DocTypes"
    for bad in (None, C0, "x", good[0].key):
        for at in range(3):
            mixed = (*good[:at], bad, *good[at:])
            assert said(Owner, "aa", mixed) == wrong, (bad, at)
    for bad in (list(good), None, good[0]):
        assert said(Owner, "aa", bad) == wrong, bad
    owners = built(layout()[:2], kinds)
    wrong = "DefinitionError: owners: must be a tuple of owners"
    for bad in (None, good[0], "x", C0):
        for at in range(3):
            mixed = (*owners[:at], bad, *owners[at:])
            assert said(Registry, mixed) == wrong, (bad, at)
    for bad in (list(owners), None, owners[0]):
        assert said(Registry, bad) == wrong, bad


def test_the_world_of_registries() -> None:
    judging()
    looking_up()
    owners_and_registries()
