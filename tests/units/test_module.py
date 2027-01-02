"""What a module says of itself: ``docs/K19a-assembly.md``, rule 1a.

The names of the tests are those of the cases: A1 to A85 and L1 to L13 in
``docs/kernel-plan/evidence/K19a-cases.md``, A86 to A105 in ``K19a-promises.md``.
"""

from collections.abc import Callable
from functools import cache, partial
from itertools import permutations
from operator import eq

import pytest
from fixed import assert_fixed, gives, read, said, told_apart
from made_k19a import (
    Job,
    Li,
    Lower,
    Mark,
    Node,
    NodeSized,
    NodeUp,
    PlainPoint,
    Point,
    Pointing,
    Row,
    Several,
    State,
    Thing,
    Tr,
    Two,
    Upper,
    a_reference,
    assembled,
    bare,
    declared,
    extended,
    kept_name,
    kind,
    life,
    mark_kind,
    measure,
    module,
    need,
    no_life,
    node_kind,
    not_a_name,
    record_with,
    remade,
    rows_kinds,
    rows_structures,
    sample,
    told,
    way,
)

from dotmac_core.assembly import Assembly
from dotmac_core.declared import Declared, field
from dotmac_core.doctype import AnyDocType
from dotmac_core.integer_field import IntegerField
from dotmac_core.link import Link
from dotmac_core.module import CUSTOM, KERNEL, Module, Needs
from dotmac_core.nullable import Nullable
from dotmac_core.schema import Record
from dotmac_core.snapshot import Ref
from dotmac_core.structure import Owned, Tree
from dotmac_core.text_field import TextField

VERSIONS = "must be needed from a lowest to a highest version, 1 to 999999999"
VERSION = "must have a version from 1 to 999999999"
STORES = "must store something or not: True or False"
TOP = 999999999


# Records with links, each made from a description of its fields.


@cache
def linked(*links: tuple[str, str, str]) -> type[Record]:
    """A record with ``(field, target key, form)`` links, and a ``place``.

    The form is ``required``, ``null``, ``nullonly`` (null allowed, no default),
    ``ref`` (a reference as default) or ``nullref``. The class that is written is
    ``Record``; ``place`` is there for an order of rows.
    """
    specs = []
    for name, target, form in links:
        link: object = gives(Link, target, Ref[Record])
        written: object = Ref[Record]
        if form.startswith("null"):
            link = gives(Nullable, link)
            written = Ref[Record] | None
        given: dict[str, object] = {}
        if form == "null":
            given = {"default": None}
        if form.endswith("ref"):
            given = {"default": a_reference(kind(target, PlainPoint()))}
        specs.append((name, written, link, given))
    specs.append(("place", int, gives(IntegerField), {}))
    return record_with(*specs)


def with_links(key: str, *fields: tuple[str, str, str]) -> AnyDocType:
    """The DocType ``key`` whose record has exactly these links."""
    return kind(key, linked(*fields))


def owned_by(doctype: AnyDocType, link: str) -> object:
    record = read(doctype, "record")
    held = gives(vars, record)
    return gives(Owned, doctype, by=held[link], order=held["place"])


# Values that a module keeps, and in which order.


def keys_of(one: Module) -> tuple[str, ...]:
    return gives(lambda: tuple(part.key for part in one.doctypes))


def lives_of(one: Module) -> tuple[str, ...]:
    return gives(lambda: tuple(part.doctype.key for part in one.lives))


def test_a09_sample_with_rows_is_one_value_in_every_order() -> None:
    kinds, structures = rows_kinds(), rows_structures()
    wanted = [
        need("sample", 1, 1),
        need("separate", 1, 1),
        need("hr", 1, 1, optional=True),
    ]
    made = [
        module("sample", *doctypes, structures=parts)
        for doctypes in permutations(kinds)
        for parts in permutations(structures)
    ]
    alphas = [bare("alpha", *needs) for needs in permutations(wanted)]
    assert len(made) == 36
    assert len(alphas) == 6
    for many in (made, alphas):
        first = many[0]
        shown = gives(repr, first)
        hashed = gives(hash, first)
        for one in many[1:]:
            same = gives(eq, one, first)
            assert same
            again = gives(repr, one)
            assert again == shown
            number = gives(hash, one)
            assert number == hashed


def test_a90_each_tuple_is_kept_in_the_order_that_is_said() -> None:
    needs = (need("separate", 2), need("hr", 3, optional=True), need("sample"))
    for given in permutations(needs):
        one = bare("alpha", *given)
        names = tuple(part.module for part in one.needs)
        assert names == ("hr", "sample", "separate")
    kinds = tuple(kind(f"sample.{name}", Thing_of(name)) for name in ("b9", "a", "b10"))
    for given in permutations(kinds):
        one = module("sample", *given)
        keys = keys_of(one)
        assert keys == ("sample.a", "sample.b10", "sample.b9")
        described = lives_of(one)
        assert described == keys
    owned, back, tree = rows_structures()
    for given in permutations((owned, back, tree)):
        one = module("sample", *rows_kinds(), structures=given)
        assert len(one.structures) == 3
        first, second, third = one.structures
        assert first is owned
        assert second is back
        assert third is tree


@cache
def Thing_of(name: str) -> type[Record]:  # noqa: N802  # a class for each key
    def build() -> type[Record]:
        class Thing(Record):
            name: Declared[str] = field(TextField(max_length=9))

        return Thing

    del name
    return gives(build)


def test_a91_a_need_is_required_unless_it_says_otherwise() -> None:
    silent = gives(Needs, module="sample", lowest=1, highest=1)
    said_so = gives(Needs, module="sample", lowest=1, highest=1, optional=False)
    other = gives(Needs, module="sample", lowest=1, highest=1, optional=True)
    same = gives(lambda: (silent == said_so, silent == other))
    assert same == (True, False)
    assert silent.optional is False
    alpha = bare("alpha", silent)
    answered = said(Assembly, (alpha,), enabled=frozenset({"alpha"}))
    assert answered == told("sample", "must be installed, needed by alpha")


def test_a101_two_values_that_differ_in_one_part_are_not_equal() -> None:
    def a_need(**change: object) -> object:
        given = {"module": "sample", "lowest": 2, "highest": 5, "optional": False}
        return gives(Needs, **{**given, **change})

    changes: tuple[dict[str, object], ...] = (
        {},
        {"module": "Sample"},
        {"lowest": 3},
        {"highest": 6},
        {"optional": True},
    )
    told_apart(*((a_need(**one), a_need(**one)) for one in changes))

    base = {"name": "x", "version": 2, "stores": False}

    def a_bare(**change: object) -> object:
        return gives(Module, **{**base, **change})

    wanted = (need("y"),)
    changes = ({}, {"name": "X"}, {"version": 3}, {"stores": True}, {"needs": wanted})
    told_apart(*((a_bare(**one), a_bare(**one)) for one in changes))

    node = kind("sample.node", NodeUp())
    plain = (node,)
    lifeless = (no_life(node),)
    tree = gives(Tree, node, by=NodeUp().up)

    def a_sample(**change: object) -> object:
        given: dict[str, object] = {
            "name": "sample",
            "version": 1,
            "stores": True,
            "doctypes": plain,
            "lives": lifeless,
        }
        return gives(Module, **{**given, **change})

    second = kind("sample.other", Thing())
    changes = (
        {},
        {"structures": (tree,)},
        {"doctypes": (node, second), "lives": (*lifeless, no_life(second))},
    )
    told_apart(*((a_sample(**one), a_sample(**one)) for one in changes))
    job = kind("sample.job", Job())
    changes = (
        {"lives": (life(job),)},
        {"lives": (life(job, "go"),)},
        {"lives": (no_life(job),)},
    )
    told_apart(
        *(
            (a_sample(doctypes=(job,), **one), a_sample(doctypes=(job,), **one))
            for one in changes
        )
    )


def test_a24_a_module_and_a_need_cannot_change() -> None:
    assert_fixed(need("sample"))
    assert_fixed(measure())
    held = [need("sample")]
    alpha = bare("alpha", *held)
    held.clear()
    assert len(alpha.needs) == 1


def test_the_two_names_of_the_core_are_said() -> None:
    assert CUSTOM == "custom"
    assert KERNEL == "kernel"


# Right declarations that tell a rule from its neighbour.


def test_a12_names_that_are_only_like_the_kept_ones_are_taken() -> None:
    names = (
        "Custom",
        "CUSTOM",
        "custom2",
        "Kernel",
        "kernels",
        "class",
        "version",
    )
    for name in names:
        assert bare(name).name == name


def test_a13_a_reference_as_default_is_right_with_a_required_need() -> None:
    record = linked(("near", "measure.point", "ref"))
    doctype = kind("sample.node", record)
    module("sample", doctype, needs=(need("measure", 1, 2),))


def test_a54_a_need_takes_two_whole_numbers_from_1() -> None:
    wrong: tuple[tuple[object, object], ...] = (
        (0, 1),
        (3, 2),
        (True, 1),
        ("1", 1),
        (1, 1000000000),
        (1, True),
        (1, "1"),
        (1, 1.0),
        (1, None),
    )
    for lowest, highest in wrong:
        answered = said(Needs, module="sample", lowest=lowest, highest=highest)
        assert answered == told("sample", VERSIONS), (lowest, highest)
    answered = said(Needs, module="sample", lowest=1, highest=1, optional=1)
    assert answered == told("sample", "must be optional or not: True or False")


def test_a92_a_need_may_end_at_999999999() -> None:
    one = need("sample", TOP, TOP)
    assert (one.lowest, one.highest) == (TOP, TOP)


def test_a55_what_a_module_says_has_the_asked_form() -> None:
    long = 10**5000
    for version in (0, True, "1", 1000000000, long):
        answered = declared("sample", version=version)
        assert answered == told("sample", VERSION)
    assert module("sample", version=TOP).version == TOP
    assert declared("sample", stores=0) == told("sample", STORES)
    for needs in ([], (sample(),)):
        answered = declared("sample", needs=needs)
        assert answered == told("sample", "must have a tuple of needs")
    answered = declared("sample", needs=(need("sample"),))
    assert answered == told("sample", "must not need itself")
    twice = (need("sample"), need("sample", optional=True))
    answered = declared("measure", needs=twice)
    assert answered == told("measure", "must need sample once")
    answered = said(Module, name="sample", version=1, stores=True, doctypes=[])
    assert answered == told("sample", "must have a tuple of DocTypes")
    for structures in ([], (node_kind(),)):
        answered = declared("sample", structures=structures)
        assert answered == told("sample", "must have a tuple of structures")


def test_a57_custom_and_kernel_are_names_of_no_module() -> None:
    for name in ("custom", "kernel"):
        assert declared(name) == kept_name(name)
        answered = said(Needs, module=name, lowest=1, highest=1)
        assert answered == kept_name(name)
    for name in ("Kernel", "kernels"):
        bare(name)
        need(name)


def test_a58_a_name_is_a_name() -> None:
    for text in ("custom ", " sample", "sampleé", "a b", ""):
        assert declared(text) == not_a_name(text)
        answered = said(Needs, module=text, lowest=1, highest=1)
        assert answered == not_a_name(text)


# A module brings and describes only its own.


def test_a43_to_a45_the_rules_of_the_registry_are_said_in_its_words() -> None:
    extra = kind("sample.extra", Thing())
    answered = declared("measure", extra)
    assert answered == told("measure", "must not own sample.extra")
    point = kind("measure.point", PlainPoint())
    again = remade("measure.point", PlainPoint())
    answered = declared("measure", point, again)
    assert answered == told("measure.point", "must be there once")
    spot = kind("measure.spot", PlainPoint())
    answered = declared("measure", point, spot)
    rule = "must have one key, not measure.point and measure.spot"
    assert answered == told("Point", rule)


def test_a47_none_arrives_extended() -> None:
    for sources in (("measure", "alpha"), ("alpha", "measure")):
        doctype = extended("sample.node", Node(), *sources)
        answered = declared("sample", doctype)
        rule = "must come without the fields of alpha, measure"
        assert answered == told("sample.node", rule)


def test_a94_not_even_with_fields_of_the_module_itself() -> None:
    doctype = extended("sample.node", Node(), "sample")
    answered = declared("sample", doctype)
    assert answered == told("sample.node", "must come without the fields of sample")


def test_a48_a_way_back_is_about_a_source_that_is_brought() -> None:
    back = way(node_kind(), "notes", mark_kind("alpha"), Mark("alpha").node)
    point = kind("measure.point", PlainPoint())
    answered = declared("measure", point, structures=(back,))
    rule = "must bring the alpha.mark that it describes"
    assert answered == told("measure", rule)


def test_a49_a_structure_is_about_a_doctype_that_is_brought() -> None:
    node = kind("sample.node", NodeUp())
    tree = gives(Tree, node, by=NodeUp().up)
    rule = "must bring the sample.node that it describes"
    point = kind("measure.point", PlainPoint())
    answered = declared("measure", point, structures=(tree,))
    assert answered == told("measure", rule)
    second = kind("sample.node", NodeUp(), 2)
    about_second = gives(Tree, second, by=NodeUp().up)
    answered = declared("sample", node, structures=(about_second,))
    assert answered == told("sample", rule)


def test_a93_an_equal_doctype_made_apart_is_the_one_that_is_brought() -> None:
    node = kind("sample.node", NodeUp())
    apart = remade("sample.node", NodeUp())
    assert apart is not node
    tree = gives(Tree, apart, by=NodeUp().up)
    back = way(node, "downs", apart, NodeUp().up)
    module("sample", node, structures=(tree, back), lives=(no_life(apart),))


def old() -> AnyDocType:
    return extended("sample.node", Node(), "custom", "measure")


def near_record(*, null: bool) -> type[Record]:
    """A new class whose link ``near`` to ``sample.node`` says ``Ref[Node]``."""
    node = Node()
    link: object = gives(Link, "sample.node", Ref[node])
    written: object = Ref[node]
    given: dict[str, object] = {}
    if null:
        link, written = gives(Nullable, link), Ref[node] | None
        given = {"default": None}

    def build() -> type[Record]:
        class Mark(Record):
            near: Declared[written] = field(link, **given)

        return Mark

    return gives(build)


@cache
def near_mark(*, null: bool) -> AnyDocType:
    return kind("alpha.mark", near_record(null=null))


def near_of(doctype: AnyDocType) -> object:
    held = gives(vars, read(doctype, "record"))
    return held["near"]


OLD_RULE = "must come without the fields of custom, measure"


def test_a63_a_way_back_may_not_start_at_an_extended_doctype() -> None:
    mark = near_mark(null=False)
    back = way(old(), "marks", mark, near_of(mark))
    needs = (need("sample"),)
    answered = declared("alpha", mark, needs=needs, structures=(back,))
    assert answered == told("sample.node", OLD_RULE)


def test_a64_whether_sample_is_there_is_not_asked() -> None:
    mark = near_mark(null=True)
    back = way(old(), "marks", mark, near_of(mark))
    needs = (need("sample", optional=True),)
    answered = declared("alpha", mark, needs=needs, structures=(back,))
    assert answered == told("sample.node", OLD_RULE)


def test_a65_nor_from_a_doctype_of_the_module_itself() -> None:
    def build() -> type[Record]:
        class Own(Record):
            up: Declared[Ref[Record] | None] = field(
                Nullable(Link("sample.own", Ref[Record])), default=None
            )

        return Own

    record = gives(build)
    own = kind("sample.own", record)
    other_end = extended("sample.own", record, "custom")
    back = way(other_end, "downs", own, record.up)
    answered = declared("sample", own, structures=(back,))
    assert answered == told("sample.own", "must come without the fields of custom")


def test_a67_the_plain_doctype_is_taken() -> None:
    mark = near_mark(null=False)
    back = way(node_kind(), "marks", mark, near_of(mark))
    module("alpha", mark, needs=(need("sample"),), structures=(back,))


def test_a68_nothing_is_said_of_the_extended_form_of_a_brought_one() -> None:
    node = kind("sample.node", NodeUp())
    wide = extended("sample.node", NodeUp(), "custom")
    rule = "must bring the sample.node that it describes"
    tree = gives(Tree, wide, by=NodeUp().up)
    back = way(node, "downs", wide, NodeUp().up)
    for structures, lives in (
        ((), (no_life(wide),)),
        ((tree,), (no_life(node),)),
        ((back,), (no_life(node),)),
    ):
        answered = declared("sample", node, structures=structures, lives=lives)
        assert answered == told("sample", rule)


def test_a69_the_source_is_told_before_the_other_end() -> None:
    other = kind("alpha.other", near_mark(null=False).record)
    back = way(old(), "marks", other, near_of(other))
    mark = near_mark(null=False)
    needs = (need("sample"),)
    answered = declared("alpha", mark, needs=needs, structures=(back,))
    assert answered == told("alpha", "must bring the alpha.other that it describes")


# A reference is a ``Link``.


def lone(key: str, **fields: tuple[object, object]) -> AnyDocType:
    """``key`` whose record has ``name=(kind, written)``, without a default."""
    specs = [(name, written, of, {}) for name, (of, written) in fields.items()]
    return kind(key, record_with(*specs))


NOT_A_LINK = "must be a Link, since its values are references"


def home() -> tuple[object, object]:
    return Pointing(), Ref[Record]


def test_a70_a_kind_with_references_as_values_must_be_a_link() -> None:
    maybe = (gives(Nullable, Pointing()), Ref[Record] | None)
    for held in (home(), maybe):
        doctype = lone("beta.h", home=held)
        answered = declared("beta", doctype)
        assert answered == told("beta.h.home", NOT_A_LINK)


def test_a71_a_reference_deeper_in_a_value_is_the_named_limit() -> None:
    doctype = lone("beta.h", home=(Several(), tuple[Ref[Record], ...]))
    module("beta", doctype)


def quoting(target: str, quoted: str, *, top: str = "") -> type[Record]:
    """A record with a link ``up`` that names ``quoted`` in quotes.

    ``top`` writes it as a class of that name at the top of a Python file.
    """
    link = gives(Link, target, Ref[quoted])
    spec = ("up", Ref[quoted], link, {})
    if top:
        return record_with(spec, qualname=top)
    return record_with(spec)


def test_a72_quotes_that_mean_the_own_file_are_right() -> None:
    first = module("sample", kind("sample.tr", Tr()))
    made = assembled(first)
    links = gives(lambda: [(o.start.key, o.by, o.end.key) for o in made.graph.links])
    assert links == [("sample.tr", "up", "sample.tr")]
    plain = kind("sample.item", quoting("sample.leaf", "Leaf", top="Item"))

    number = ("at", int, gives(IntegerField), {})
    leaf = kind("sample.leaf", record_with(number, qualname="Leaf"))
    both = assembled(module("sample", plain, leaf))
    links = gives(lambda: [(o.start.key, o.by, o.end.key) for o in both.graph.links])
    assert links == [("sample.item", "up", "sample.leaf")]


@pytest.mark.parametrize("top", [False, True])
@pytest.mark.parametrize("wanted", ["always", "optional", "not"])
def test_a77_another_modules_doctype_is_not_written_in_quotes(
    *, top: bool, wanted: str
) -> None:
    record = quoting("measure.point", "Point", top="Fo" if top else "")
    doctype = kind("alpha.fo", record)
    needs = ()
    if wanted != "not":
        needs = (need("measure", optional=wanted == "optional"),)
    answered = declared("alpha", doctype, needs=needs)
    rule = "must be written without quotes, since measure.point belongs to measure"
    assert answered == told("alpha.fo.up", rule)


def test_a78_the_class_and_record_are_taken() -> None:
    point = Point()

    def build() -> type[Record]:
        class Fo(Record):
            up: Declared[Ref[point]] = field(Link("measure.point", Ref[point]))
            any: Declared[Ref[Record]] = field(Link("measure.point", Ref[Record]))

        return Fo

    doctype = kind("alpha.fo", gives(build))
    module("alpha", doctype, needs=(need("measure"),))


# It needs whom it points to.


def li(form: str = "required") -> AnyDocType:
    return with_links("beta.li", ("near", "measure.point", form))


def test_a73_a_link_to_another_module_needs_a_need() -> None:
    doctype = li()
    needing_measure = (need("alpha"),)
    for needs in ((), (need("measures"),), needing_measure):
        answered = declared("beta", doctype, needs=needs)
        rule = "must need measure to point there with beta.li.near"
        assert answered == told("beta", rule)


def test_a74_the_need_is_told_before_the_owner_of_rows() -> None:
    doctype = li()
    owned = (owned_by(doctype, "near"),)
    answered = declared("beta", doctype, structures=owned)
    rule = "must need measure to point there with beta.li.near"
    assert answered == told("beta", rule)
    optional = (need("measure", optional=True),)
    answered = declared("beta", doctype, needs=optional, structures=owned)
    rule = "must need measure, not optionally, since beta.li.near says who owns"
    assert answered == told("beta", f"{rule} each row")


def test_a75_the_kernel_cannot_be_needed_nor_pointed_to() -> None:
    doctype = with_links("alpha.kl", ("a", "kernel.switch", "required"))
    answered = declared("alpha", doctype)
    rule = "must need kernel to point there with alpha.kl.a"
    assert answered == told("alpha", rule)
    refused = said(Needs, module="kernel", lowest=1, highest=1)
    assert refused == kept_name("kernel")


def test_a76_with_the_need_the_link_is_taken_owned_or_not() -> None:
    doctype = li()
    needs = (need("measure"),)
    module("beta", doctype, needs=needs)
    module("beta", doctype, needs=needs, structures=(owned_by(doctype, "near"),))


def test_a95_a_name_that_begins_like_ones_own_is_another() -> None:
    first = with_links("a.li", ("near", "ab.point", "required"))
    answered = declared("a", first)
    assert answered == told("a", "must need ab to point there with a.li.near")
    second = with_links("ab.li", ("near", "a.point", "required"))
    answered = declared("ab", second)
    assert answered == told("ab", "must need a to point there with ab.li.near")


# A link that waits, and an owner of rows.


def sample_near(form: str) -> AnyDocType:
    record = linked(("near", "measure.point", form))
    return kind("sample.node", record)


def test_a51_a_link_to_an_optional_need_can_be_null() -> None:
    needs = (need("measure", 1, 2, optional=True),)
    answered = declared("sample", sample_near("required"), needs=needs)
    rule = "must be optional, since measure may be absent"
    assert answered == told("sample.node.near", rule)


def test_a52_and_has_no_reference_as_its_default() -> None:
    needs = (need("measure", 1, 2, optional=True),)
    answered = declared("sample", sample_near("nullref"), needs=needs)
    rule = "must not have a reference as its default, since measure may be absent"
    assert answered == told("sample.node.near", rule)


def test_a96_the_ten_forms_of_a_link_to_what_is_needed() -> None:
    forms = ("required", "ref", "nullonly", "null", "nullref")
    never_null = "must be optional, since measure may be absent"
    reference = "must not have a reference as its default, since measure may be absent"
    refused = {"required": never_null, "ref": never_null, "nullref": reference}
    for form in forms:
        for optional in (False, True):
            needs = (need("measure", 1, 2, optional=optional),)
            answered = declared("sample", sample_near(form), needs=needs)
            if optional and form in refused:
                assert answered == told("sample.node.near", refused[form]), form
            else:
                assert answered == "made", (form, optional)


def test_a53_who_owns_a_row_is_always_there() -> None:
    doctype = li()
    needs = (need("measure", 1, 2, optional=True),)
    owned = (owned_by(doctype, "near"),)
    answered = declared("beta", doctype, needs=needs, structures=owned)
    rule = "must need measure, not optionally, since beta.li.near says who owns"
    assert answered == told("beta", f"{rule} each row")


def test_a15a_rows_of_the_module_itself_need_no_need() -> None:
    module("sample", *rows_kinds(), structures=rows_structures())


def test_a16_a_misspelt_target_of_an_optional_need_is_not_seen_here() -> None:
    doctype = with_links("measure.point", ("x", "sample.nod", "null"))
    module("measure", doctype, needs=(need("sample", optional=True),))


def test_a79_and_a80_a_module_that_stores_nothing() -> None:
    query = lone("sample.query", text=(gives(TextField, max_length=9), str))
    one = module("sample", query, stores=False)
    made = assembled(one)
    keys = gives(lambda: [part.key for part in made.graph.registry.doctypes])
    assert keys == ["sample.query"]
    module("alpha", stores=False)


# Rules of one module, in their order, and two faults at once.

NAMED = need("sample")


def test_a62_in_one_module_the_earlier_rule_is_told() -> None:
    wrong_kind = lone("sample.node", home=home())
    extra = kind("sample.extra", Thing())
    wide = extended("sample.extra", Thing(), "hr")
    node = kind("sample.node", NodeUp())
    tree = gives(Tree, node, by=NodeUp().up)
    quoted = kind("sample.fo", quoting("measure.point", "Point"))
    pointed = with_links("sample.li", ("near", "measure.point", "required"))
    owned = owned_by(pointed, "near")
    both = with_links(
        "sample.li",
        ("near", "measure.point", "required"),
        ("x", "alpha.x", "required"),
    )
    pairs = (
        (
            said(Module, name="a b", version=0, stores=True),
            not_a_name("a b"),
        ),
        (declared("custom", version=0), kept_name("custom")),
        (declared("sample", version=0, stores=0), told("sample", VERSION)),
        (declared("sample", stores=0, needs=[]), told("sample", STORES)),
        (
            said(
                Module,
                name="sample",
                version=1,
                stores=True,
                needs=[],
                doctypes=[],
            ),
            told("sample", "must have a tuple of needs"),
        ),
        (
            said(
                Module,
                name="sample",
                version=1,
                stores=True,
                doctypes=[],
                structures=[],
            ),
            told("sample", "must have a tuple of DocTypes"),
        ),
        (
            declared("measure", wide),
            told("measure", "must not own sample.extra"),
        ),
        (
            declared("sample", wide, structures=[]),
            told("sample.extra", "must come without the fields of hr"),
        ),
        (
            said(
                Module,
                name="sample",
                version=1,
                stores=True,
                structures=[],
                lives=[],
            ),
            told("sample", "must have a tuple of structures"),
        ),
        (
            declared("sample", extra, structures=(tree,), lives=()),
            told("sample", "must bring the sample.node that it describes"),
        ),
        (
            declared("sample", wrong_kind, lives=()),
            told("sample.node", "must have a lifecycle, or NoLifecycle"),
        ),
        (
            declared("sample", quoted, wrong_kind),
            told("sample.node.home", NOT_A_LINK),
        ),
        (
            declared("sample", quoted),
            told(
                "sample.fo.up",
                "must be written without quotes, since measure.point belongs "
                "to measure",
            ),
        ),
        (
            declared("sample", pointed, structures=(owned,)),
            told("sample", "must need measure to point there with sample.li.near"),
        ),
        (
            declared(
                "sample",
                both,
                needs=(
                    need("measure", optional=True),
                    need("alpha", optional=True),
                ),
                structures=(owned_by(both, "near"),),
            ),
            told(
                "sample",
                "must need measure, not optionally, since sample.li.near says who "
                "owns each row",
            ),
        ),
    )
    for number, (answered, wanted) in enumerate(pairs):
        assert answered == wanted, number


def test_a62_the_other_end_of_a_way_back_comes_after_what_is_brought() -> None:
    node = kind("sample.node", NodeUp())
    wide = extended("sample.node", NodeUp(), "custom")
    mark = near_mark(null=False)
    back = way(old(), "marks", mark, near_of(mark))
    tree = gives(Tree, node, by=NodeUp().up)
    needs = (need("sample"),)
    answered = declared("alpha", mark, needs=needs, structures=(back, tree))
    assert answered == told("alpha", "must bring the sample.node that it describes")
    other_end = way(wide, "downs", node, NodeUp().up)
    answered = declared("sample", node, structures=(other_end,), lives=())
    assert answered == told("sample.node", "must come without the fields of custom")


def test_a82_a_reference_is_told_before_a_quote() -> None:
    def build() -> type[Record]:
        class Q(Record):
            a: Declared[Ref["Point"]] = field(Link("measure.point", Ref["Point"]))
            b: Declared[Ref[Record]] = field(Pointing())

        return Q

    doctype = kind("alpha.q", gives(build))
    answered = declared("alpha", doctype, needs=(need("measure"),))
    assert answered == told("alpha.q.b", NOT_A_LINK)


def test_a83_a_quote_is_told_before_the_need() -> None:
    doctype = kind("alpha.fo", quoting("measure.point", "Point"))
    answered = declared("alpha", doctype)
    rule = "must be written without quotes, since measure.point belongs to measure"
    assert answered == told("alpha.fo.up", rule)


def test_a84_a_reference_is_a_link_the_lowest_place_first() -> None:
    held = {"z": home(), "b": home()}
    b = lone("beta.b", **held)
    b_turned = lone("beta.b2", b=home(), z=home())
    a = lone("beta.a", c=home())
    for doctypes in permutations((a, b)):
        answered = declared("beta", *doctypes)
        assert answered == told("beta.a.c", NOT_A_LINK)
    for one, place in ((b, "beta.b.b"), (b_turned, "beta.b2.b")):
        answered = declared("beta", one)
        assert answered == told(place, NOT_A_LINK)


def pointing_out(first: str, second: str) -> tuple[AnyDocType, AnyDocType]:
    """``beta.a`` with ``z`` and ``y``, ``beta.b`` with ``q``, as A84 says."""
    links = (("z", "alpha.x", first), ("y", "measure.x", second))
    return (
        with_links("beta.a", *links),
        with_links("beta.b", ("q", "alpha.x", first)),
    )


def test_a84_the_need_to_point_the_lowest_module_first() -> None:
    a, b = pointing_out("required", "required")
    for doctypes in permutations((a, b)):
        answered = declared("beta", *doctypes)
        rule = "must need alpha to point there with beta.a.z"
        assert answered == told("beta", rule)
        answered = declared("beta", *doctypes, needs=(need("alpha"),))
        rule = "must need measure to point there with beta.a.y"
        assert answered == told("beta", rule)


def test_a84_owners_of_rows_the_lowest_module_first() -> None:
    a = with_links("beta.a", ("near", "measure.point", "required"))
    b = with_links("beta.b", ("z", "alpha.x", "required"))
    owned = (owned_by(a, "near"), owned_by(b, "z"))
    needs = (need("measure", optional=True), need("alpha", optional=True))
    for structures in permutations(owned):
        answered = declared("beta", a, b, needs=needs, structures=structures)
        rule = "must need alpha, not optionally, since beta.b.z says who owns"
        assert answered == told("beta", f"{rule} each row")


def test_a84_links_that_wait_the_lowest_module_first() -> None:
    a, b = pointing_out("required", "required")
    needs = (need("measure", optional=True), need("alpha", optional=True))
    for doctypes in permutations((a, b)):
        answered = declared("beta", *doctypes, needs=needs)
        rule = "must be optional, since alpha may be absent"
        assert answered == told("beta.a.z", rule)


def test_a84_the_other_end_of_a_way_back_the_lowest_key_first() -> None:
    def build() -> type[Record]:
        node = Node()

        class Mark(Record):
            far: Declared[Ref[PlainPoint()]] = field(
                Link("measure.point", Ref[PlainPoint()])
            )
            near: Declared[Ref[node]] = field(Link("sample.node", Ref[node]))

        return Mark

    record = gives(build)
    mark = kind("alpha.mark", record)
    point = extended("measure.point", PlainPoint(), "hr")
    ways = (
        way(old(), "marks", mark, record.near),
        way(point, "marks", mark, record.far),
    )
    needs = (need("sample"), need("measure"))
    for structures in permutations(ways):
        answered = declared("alpha", mark, needs=needs, structures=structures)
        rule = "must come without the fields of hr"
        assert answered == told("measure.point", rule)


def test_a85_quotes_the_lowest_place_first() -> None:
    a = kind("beta.a", quoting("sample.node", "Node"))
    b = kind("beta.b", quoting("measure.point", "Point"))
    for doctypes in permutations((a, b)):
        answered = declared("beta", *doctypes)
        rule = "must be written without quotes, since sample.node belongs to sample"
        assert answered == told("beta.a.up", rule)


def test_a99_needs_said_twice_the_lowest_first() -> None:
    needs = (
        need("z"),
        need("b"),
        need("z"),
        need("b", optional=True),
    )
    for given in permutations(needs):
        answered = declared("m", needs=given)
        assert answered == told("m", "must need b once")


def test_a99_extended_doctypes_the_lowest_first() -> None:
    z = extended("sample.z", Thing(), "hr")
    a = extended("sample.a", PlainPoint(), "hr", "custom")
    for doctypes in permutations((z, a)):
        answered = declared("sample", *doctypes)
        rule = "must come without the fields of custom, hr"
        assert answered == told("sample.a", rule)


def test_a99_lives_of_strangers_the_lowest_first() -> None:
    alpha = no_life(kind("alpha.x", Thing()))
    zeta = no_life(kind("zeta.x", PlainPoint()))
    for lives in permutations((alpha, zeta)):
        answered = declared("sample", lives=lives)
        rule = "must bring the alpha.x that it describes"
        assert answered == told("sample", rule)


def test_a99_two_lives_and_a_forgotten_one() -> None:
    a = kind("sample.a", Thing())
    b = kind("sample.b", PlainPoint())
    twice = (no_life(a), no_life(b), no_life(a), no_life(b))
    for lives in permutations(twice):
        answered = declared("sample", a, b, lives=lives)
        assert answered == told("sample.a", "must have one lifecycle")
    for lives in permutations((no_life(b), no_life(b))):
        answered = declared("sample", a, b, lives=lives)
        assert answered == told("sample.b", "must have one lifecycle")


def test_a99_two_extended_ends_of_one_key_the_sources_decide() -> None:
    mark = near_mark(null=False)
    other = kind("alpha.other", near_record(null=False))
    by_custom = extended("sample.node", Node(), "custom")
    by_hr = extended("sample.node", Node(), "hr")
    ways = (
        way(by_hr, "marks", mark, near_of(mark)),
        way(by_custom, "others", other, near_of(other)),
    )
    for structures in permutations(ways):
        answered = declared(
            "alpha", mark, other, needs=(need("sample"),), structures=structures
        )
        rule = "must come without the fields of custom"
        assert answered == told("sample.node", rule)


# The fault stands last, behind right things of its kind.


def test_a104_every_rule_asks_all_that_is_brought() -> None:  # noqa: PLR0915
    a = kind("sample.a", Thing())
    b = kind("sample.b", PlainPoint())
    good = with_links("sample.c", ("one", "sample.a", "required"))

    def plus(doctype: AnyDocType, **given: object) -> str:
        return declared("sample", a, b, doctype, **given)

    # a need
    needs = (need("alpha"), need("beta"), need("sample"))
    answered = declared("sample", needs=needs)
    assert answered == told("sample", "must not need itself")
    needs = (need("alpha"), need("beta"), need("beta"))
    answered = declared("sample", needs=needs)
    assert answered == told("sample", "must need beta once")
    answered = declared("sample", needs=(need("alpha"), need("beta"), sample()))
    assert answered == told("sample", "must have a tuple of needs")
    # a DocType of a stranger, and an extended one
    answered = plus(kind("zeta.x", NodeUp()))
    assert answered == told("sample", "must not own zeta.x")
    wide = extended("sample.z", Thing_of("z"), "hr")
    answered = plus(wide)
    assert answered == told("sample.z", "must come without the fields of hr")
    # a structure, and the other end of a way back
    node = kind("sample.node", NodeUp())
    tree = gives(Tree, node, by=NodeUp().up)
    stray_tree = kind("sample.tr", Tr())
    trees = (tree, gives(Tree, stray_tree, by=Tr().up))
    answered = declared("sample", node, structures=trees)
    rule = "must bring the sample.tr that it describes"
    assert answered == told("sample", rule)
    mark = near_mark(null=False)
    back = way(old(), "marks", mark, near_of(mark))
    nodes = kind("sample.node", Node())
    good_way = way(nodes, "own", mark, near_of(mark))
    answered = declared(
        "alpha", mark, needs=(need("sample"),), structures=(good_way, back)
    )
    assert answered == told("sample.node", OLD_RULE)
    # a life that isn't brought, one that is forgotten
    lives = (no_life(a), no_life(b), no_life(kind("sample.z", Thing_of("z"))))
    answered = declared("sample", a, b, lives=lives)
    rule = "must bring the sample.z that it describes"
    assert answered == told("sample", rule)
    answered = declared("sample", a, b, good, lives=(no_life(a), no_life(b)))
    assert answered == told("sample.c", "must have a lifecycle, or NoLifecycle")
    # a reference, a name in quotes, a link without its need
    last = lone("sample.z", one=(gives(IntegerField), int), two=home())
    answered = plus(last)
    assert answered == told("sample.z.two", NOT_A_LINK)
    quoted = kind("sample.z", quoting("measure.point", "Point"))
    answered = declared("sample", a, b, good, quoted)
    rule = "must be written without quotes, since measure.point belongs to measure"
    assert answered == told("sample.z.up", rule)
    unneeded = with_links(
        "sample.z",
        ("one", "sample.a", "required"),
        ("two", "measure.point", "required"),
    )
    answered = declared("sample", a, b, good, unneeded)
    rule = "must need measure to point there with sample.z.two"
    assert answered == told("sample", rule)
    # an owner of rows, a link that can't wait
    rows = with_links(
        "sample.z",
        ("one", "sample.a", "required"),
        ("two", "measure.point", "required"),
    )
    needs = (need("measure", optional=True),)
    structures = (owned_by(good, "one"), owned_by(rows, "two"))
    answered = declared("sample", a, b, good, rows, needs=needs, structures=structures)
    rule = "must need measure, not optionally, since sample.z.two says who owns"
    assert answered == told("sample", f"{rule} each row")
    waits = with_links(
        "sample.z",
        ("one", "measure.point", "null"),
        ("two", "measure.point", "required"),
    )
    answered = declared("sample", a, b, good, waits, needs=needs)
    rule = "must be optional, since measure may be absent"
    assert answered == told("sample.z.two", rule)


# A refusal when declared is the same the third time.


def refused_declarations() -> list[tuple[Callable[[], str], str]]:
    """One of each rule of a ``Needs`` and of a ``Module``, and its words."""
    node = node_kind()
    extra = kind("sample.extra", Thing())
    wide = extended("sample.node", Node(), "hr")
    point = kind("sample.point", Thing())
    up = kind("sample.node", NodeUp())
    mark = near_mark(null=False)
    stray = way(node, "notes", mark_kind("alpha"), Mark("alpha").node)
    back = way(old(), "marks", mark, near_of(mark))
    held = lone("beta.h", home=home())
    quoted = kind("alpha.fo", quoting("measure.point", "Point"))
    pointed = li()
    owned = (owned_by(pointed, "near"),)
    maybe = (need("measure", optional=True),)
    job = kind("sample.job", Job())
    return [
        (partial(said, Needs, module="a b", lowest=1, highest=1), not_a_name("a b")),
        (
            partial(said, Needs, module="custom", lowest=1, highest=1),
            kept_name("custom"),
        ),
        (
            partial(said, Needs, module="sample", lowest=0, highest=1),
            told("sample", VERSIONS),
        ),
        (
            partial(said, Needs, module="sample", lowest=1, highest=1, optional=1),
            told("sample", "must be optional or not: True or False"),
        ),
        (partial(declared, "a b"), not_a_name("a b")),
        (partial(declared, "kernel"), kept_name("kernel")),
        (partial(declared, "sample", version=0), told("sample", VERSION)),
        (partial(declared, "sample", stores=0), told("sample", STORES)),
        (
            partial(declared, "sample", needs=[]),
            told("sample", "must have a tuple of needs"),
        ),
        (
            partial(declared, "sample", needs=(need("sample"),)),
            told("sample", "must not need itself"),
        ),
        (
            partial(declared, "m", needs=(need("b"), need("b"))),
            told("m", "must need b once"),
        ),
        (
            partial(said, Module, name="sample", version=1, stores=True, doctypes=[]),
            told("sample", "must have a tuple of DocTypes"),
        ),
        (
            partial(declared, "measure", extra),
            told("measure", "must not own sample.extra"),
        ),
        (
            partial(declared, "sample", node, node),
            told("sample.node", "must be there once"),
        ),
        (
            partial(declared, "sample", extra, point),
            told("Thing", "must have one key, not sample.extra and sample.point"),
        ),
        (
            partial(declared, "sample", wide),
            told("sample.node", "must come without the fields of hr"),
        ),
        (
            partial(declared, "sample", structures=[]),
            told("sample", "must have a tuple of structures"),
        ),
        (
            partial(declared, "measure", structures=(stray,)),
            told("measure", "must bring the alpha.mark that it describes"),
        ),
        (
            partial(
                declared, "alpha", mark, needs=(need("sample"),), structures=(back,)
            ),
            told("sample.node", OLD_RULE),
        ),
        (
            partial(declared, "sample", up, lives=[]),
            told("sample", "must have a tuple of lifecycles"),
        ),
        (
            partial(declared, "alpha", lives=(no_life(job),)),
            told("alpha", "must bring the sample.job that it describes"),
        ),
        (
            partial(declared, "sample", job, lives=(no_life(job), no_life(job))),
            told("sample.job", "must have one lifecycle"),
        ),
        (
            partial(declared, "sample", job, lives=()),
            told("sample.job", "must have a lifecycle, or NoLifecycle"),
        ),
        (partial(declared, "beta", held), told("beta.h.home", NOT_A_LINK)),
        (
            partial(declared, "alpha", quoted),
            told(
                "alpha.fo.up",
                "must be written without quotes, since measure.point belongs "
                "to measure",
            ),
        ),
        (
            partial(declared, "beta", pointed),
            told("beta", "must need measure to point there with beta.li.near"),
        ),
        (
            partial(declared, "beta", pointed, needs=maybe, structures=owned),
            told(
                "beta",
                "must need measure, not optionally, since beta.li.near says who "
                "owns each row",
            ),
        ),
        (
            partial(declared, "sample", sample_near("required"), needs=maybe),
            told("sample.node.near", "must be optional, since measure may be absent"),
        ),
        (
            partial(declared, "sample", sample_near("nullref"), needs=maybe),
            told(
                "sample.node.near",
                "must not have a reference as its default, since measure may be absent",
            ),
        ),
    ]


def test_a28_a_refused_declaration_is_the_same_the_third_time() -> None:
    cases = refused_declarations()
    assert len(cases) == 29
    for number, (bad, words) in enumerate(cases):
        twice = (bad(), bad())
        assert twice == (words, words), number
        module("sample", node_kind())
        third = bad()
        assert third == words, number


# What was decided after the tests were first written.


def test_a106_in_a_need_the_name_comes_before_the_range() -> None:
    answered = said(Needs, module="custom", lowest=3, highest=2)
    assert answered == kept_name("custom")
    answered = said(Needs, module="a b", lowest=3, highest=2)
    assert answered == not_a_name("a b")
    answered = said(Needs, module="sample", lowest=3, highest=2, optional=1)
    assert answered == told("sample", VERSIONS)


def test_a107_itself_is_told_before_once() -> None:
    needs = (need("sample"), need("sample"), need("alpha"), need("alpha"))
    for given in permutations(needs):
        answered = declared("alpha", needs=given)
        assert answered == told("alpha", "must not need itself")


def one_value(first: Module, second: Module) -> None:
    same = gives(eq, first, second)
    assert same
    numbers = (gives(hash, first), gives(hash, second))
    assert numbers[0] == numbers[1]
    shown = (gives(repr, first), gives(repr, second))
    assert shown[0] == shown[1]


def test_a108_two_ways_back_the_other_ends_revision_decides_last() -> None:
    source = kind("sample.li", Li())
    ways = [
        way(kind("sample.node", Node(), revision), "lis", source, Li().node)
        for revision in (10, 9)
    ]
    first, second = (
        module("sample", source, structures=given) for given in permutations(ways)
    )
    one_value(first, second)
    revisions = gives(lambda: [part.doctype.revision for part in first.structures])
    assert revisions == [9, 10]


def test_a109_two_owners_that_differ_in_the_order_field() -> None:
    of_node = Node()
    link = gives(Link, "sample.node", Ref[of_node])
    number = gives(IntegerField)
    record = record_with(
        ("node", Ref[of_node], link, {}),
        ("rank", int, number, {}),
        ("place", int, number, {}),
    )
    rows = kind("sample.li", record)
    held = gives(vars, record)
    owners = [
        gives(Owned, rows, by=held["node"], order=held[name])
        for name in ("rank", "place")
    ]
    first, second = (
        module("sample", node_kind(), rows, structures=given)
        for given in permutations(owners)
    )
    one_value(first, second)
    orders = gives(lambda: [part.order for part in first.structures])
    assert orders == ["place", "rank"]


# Lifecycles.


@cache
def job_kinds() -> tuple[AnyDocType, AnyDocType]:
    return kind("sample.job", Job()), node_kind()


def test_l01_one_life_for_each_doctype() -> None:
    job, node = job_kinds()
    lives = (life(job), no_life(node))
    for given in permutations(lives):
        one = module("sample", job, node, lives=given)
        keys = lives_of(one)
        assert keys == ("sample.job", "sample.node")


def test_l02_their_order_does_not_count() -> None:
    job, node = job_kinds()
    first = module("sample", job, node, lives=(life(job), no_life(node)))
    second = module("sample", job, node, lives=(no_life(node), life(job)))
    same = gives(lambda: first == second)
    assert same
    numbers = gives(lambda: (hash(first), hash(second)))
    assert numbers[0] == numbers[1]


def test_l03_without_doctypes_none_is_said() -> None:
    assert module("x", lives=()).lives == ()


@pytest.mark.parametrize("one", [life, no_life], ids=["L4", "L5"])
def test_l04_and_l05_two_authors_never_say_it_of_one_doctype(one: object) -> None:
    job, _ = job_kinds()
    answered = declared("alpha", needs=(need("sample"),), lives=(one(job),))
    rule = "must bring the sample.job that it describes"
    assert answered == told("alpha", rule)


def test_l06_and_l07_a_life_of_an_older_revision() -> None:
    _, node = job_kinds()
    second = kind("sample.job", Job(), 2)
    first = kind("sample.job", Job())
    rule = "must bring the sample.job that it describes"
    for lives in (
        (life(first), no_life(node)),
        (life(first), life(second), no_life(node)),
    ):
        answered = declared("sample", second, node, lives=lives)
        assert answered == told("sample", rule)


def test_l08_and_l09_one_for_each() -> None:
    job, node = job_kinds()
    for lives in (
        (life(job), no_life(job)),
        (life(job), life(job)),
        (life(job), life(job, "go")),
    ):
        answered = declared("sample", job, node, lives=(*lives, no_life(node)))
        assert answered == told("sample.job", "must have one lifecycle")


def test_l10_none_is_forgotten() -> None:
    job, node = job_kinds()
    answered = declared("sample", job, node, lives=(life(job),))
    assert answered == told("sample.node", "must have a lifecycle, or NoLifecycle")
    for doctypes in permutations((job, node)):
        answered = declared("sample", *doctypes, lives=())
        rule = "must have a lifecycle, or NoLifecycle"
        assert answered == told("sample.job", rule)


def test_l11_a_tuple_of_the_two_classes() -> None:
    for lives in ([], (node_kind(),)):
        answered = declared("sample", node_kind(), lives=lives)
        assert answered == told("sample", "must have a tuple of lifecycles")


def test_l12_a_life_of_an_extended_doctype() -> None:
    job, node = job_kinds()
    wide = extended("sample.job", Job(), "hr")
    answered = declared("sample", job, node, lives=(life(wide), no_life(node)))
    assert answered == told("sample", "must bring the sample.job that it describes")


def test_the_life_that_is_kept_answers() -> None:
    job, node = job_kinds()
    one = module("sample", job, node, lives=(life(job), no_life(node)))
    kept = one.lives[0]
    after = gives(kept.after, "ready", State.NEW)
    assert after.value is State.READY


# What the blind measure and the review found no case for.


def test_blind_01_a_link_that_can_be_null_needs_its_need_too() -> None:
    doctype = with_links("beta.li", ("near", "measure.point", "null"))
    answered = declared("beta", doctype)
    rule = "must need measure to point there with beta.li.near"
    assert answered == told("beta", rule)


def test_blind_02_the_range_of_an_optional_need_is_judged() -> None:
    answered = said(Needs, module="sample", lowest=3, highest=2, optional=True)
    assert answered == told("sample", VERSIONS)


def test_blind_04_no_lifecycle_of_another_revision_is_not_of_what_is_brought() -> None:
    first = kind("sample.node", Node())
    second = kind("sample.node", Node(), 2)
    answered = declared("sample", first, lives=(no_life(second),))
    rule = "must bring the sample.node that it describes"
    assert answered == told("sample", rule)


def test_blind_06_a_kept_name_is_not_needed_optionally_either() -> None:
    answered = said(Needs, module="custom", lowest=1, highest=1, optional=True)
    assert answered == kept_name("custom")


def test_blind_07_a_link_that_can_be_null_is_not_written_in_quotes_either() -> None:
    link = gives(Nullable, gives(Link, "sample.node", Ref["Node"]))
    spec = ("up", Ref["Node"] | None, link, {"default": None})
    doctype = kind("alpha.fo", record_with(spec))
    answered = declared("alpha", doctype, needs=(need("sample"),))
    rule = "must be written without quotes, since sample.node belongs to sample"
    assert answered == told("alpha.fo.up", rule)


def test_blind_13_structures_are_kept_by_link_then_kind_then_name() -> None:
    record = Two()
    two = kind("sample.two", record)
    wanted = (
        way(two, "yes", two, record.a_up),
        way(two, "zed", two, record.a_up),
        gives(Tree, two, by=record.a_up),
        way(two, "abc", two, record.b_up),
    )
    for given in permutations(wanted):
        made = module("sample", two, structures=given)
        kept = gives(getattr, made, "structures")
        right = gives(eq, kept, wanted)
        assert right, kept


def kept_of(doctypes: tuple[AnyDocType, ...], wanted: tuple[object, ...]) -> None:
    """A module keeps these structures in this order, however they are given."""
    for given in permutations(wanted):
        made = module("sample", *doctypes, structures=given)
        kept = gives(getattr, made, "structures")
        right = gives(eq, kept, wanted)
        assert right, kept


# One part of the sort key decides; every later part would order the other way.


def test_last_01_the_key_of_a_way_back_is_that_of_its_source() -> None:
    y, z = kind("sample.y", Thing()), kind("sample.z", PlainPoint())
    a, b = kind("sample.a", Lower()), kind("sample.b", Upper())
    wanted = (way(z, "zed", a, Lower().b_link), way(y, "abc", b, Upper().a_link))
    kept_of((a, b, y, z), wanted)


def test_last_01_the_key_of_owned_rows_is_not_that_of_their_owner() -> None:
    y, z = kind("sample.y", Thing()), kind("sample.z", PlainPoint())
    a, b = kind("sample.a", Lower()), kind("sample.b", Upper())
    wanted = (
        gives(Owned, a, by=Lower().b_link, order=Lower().b_place),
        gives(Owned, b, by=Upper().a_link, order=Upper().a_place),
    )
    kept_of((a, b, y, z), wanted)


def test_last_01_then_the_link_decides() -> None:
    two = kind("sample.two", Two())
    wanted = (
        gives(Tree, two, by=Two().a_up),
        way(two, "a", two, Two().b_up),
    )
    kept_of((two,), wanted)


def test_last_01_then_the_kind_decides() -> None:
    two = kind("sample.two", Two())
    wanted = (way(two, "zed", two, Two().a_up), gives(Tree, two, by=Two().a_up))
    kept_of((two,), wanted)
    node, row = kind("sample.node", Node()), kind("sample.row", Row())
    wanted = (
        gives(Owned, row, by=Row().node, order=Row().b_place),
        way(node, "a", row, Row().node),
    )
    kept_of((node, row), wanted)


def test_last_01_then_the_name_decides() -> None:
    first, second = kind("sample.two", Two()), kind("sample.two", Two(), 2)
    wanted = (
        way(second, "abc", first, Two().a_up),
        way(first, "zed", first, Two().a_up),
    )
    kept_of((first,), wanted)
    node, row = kind("sample.node", Node()), kind("sample.row", Row())
    wanted = (
        gives(Owned, row, by=Row().node, order=Row().a_place),
        gives(Owned, row, by=Row().node, order=Row().b_place),
    )
    kept_of((node, row), wanted)


def test_last_01_and_the_revision_of_the_other_end_last_as_a_number() -> None:
    brought = kind("sample.two", Two())
    wanted = tuple(
        way(kind("sample.two", Two(), number), "abc", brought, Two().a_up)
        for number in (2, 10)
    )
    kept_of((brought,), wanted)


def test_last_04_two_links_in_quotes_are_told_by_the_lowest_place() -> None:
    link = gives(Nullable, gives(Link, "sample.node", Ref["Node"]))
    specs = [
        (name, Ref["Node"] | None, link, {"default": None}) for name in ("z_up", "a_up")
    ]
    doctype = kind("alpha.fo", record_with(*specs))
    answered = declared("alpha", doctype, needs=(need("sample"),))
    rule = "must be written without quotes, since sample.node belongs to sample"
    assert answered == told("alpha.fo.a_up", rule)


def test_last_04_another_class_under_one_key_and_revision_is_not_brought() -> None:
    node = kind("sample.node", Node())
    other = kind("sample.node", NodeSized())
    answered = declared("sample", node, lives=(no_life(other),))
    rule = "must bring the sample.node that it describes"
    assert answered == told("sample", rule)
    li = kind("sample.li", Li())
    other = kind("sample.li", Mark("alpha"))
    back = way(node, "lis", other, Mark("alpha").node)
    answered = declared("sample", node, li, structures=(back,))
    assert answered == told("sample", "must bring the sample.li that it describes")
