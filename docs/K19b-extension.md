# K19b Source ownership and assembly isolation

A module, or the customer by way of data, adds fields to a DocType of somebody else. Each such field carries the name of who added it, and nobody can add one in
the name of another. Only the application that has it sees it: the declaration, its class and every other application stay what they were. A module that adds
to what it doesn't say it needs, or points there with what it adds, is refused, and so is one that adds and says that it stores nothing.

**What this row leaves out, and who owns it.** Storing added values, their columns, and rows written before: **K09a**, **K09b**, **K09d**. Who may see or write an added field:
**K13a**, **K13b**. Taking it in a request: **K14b**, **K14c**. Switching a module, and its stored values afterwards: **K19c**, proved in **K19d**. Which kinds data may choose: **K05.1c**.
What the text of a module imports: **K19.1**, [a paper of its own](K19.1-imports.md). What a module's own links need: **K19a** (DEC-065). Whether links fit: **K08b**. A name for a way back: **K07b**. Versions, circles, and what is on: **K19a**. Entry, gate, place gate and other bindings of the host: **K16d**. Finding packages: the host's
[production plan](product-line/PRODUCTION.md). Keeping and changing a customer's field definitions: nobody yet (D-086). This is the list of the
[independent cases](kernel-plan/evidence/K19b-qa.md), and I agree with it. Those cases are a part of this specification. **To build from: [the cases written out](kernel-plan/evidence/K19b-cases.md).** [DEC-021](engineering/DECISIONS.md) settled the choices.

## Used from outside

```python
class Node(Record):  # in the package of sample
    name: Declared[str] = field(TextField(max_length=20))


NODE = define("sample.node", 1, Node).doctype
SAMPLE = Module(
    name="sample", version=1, stores=True, doctypes=(NODE,), lives=(NoLifecycle(NODE),)
)


class Size(Record):  # in the package of measure, which needn't import that of sample
    high: Declared[int | None] = field(Nullable(IntegerField()), default=None)
    near: Declared[Ref[Record] | None] = field(
        Nullable(Link("sample.node", Ref[Record])), default=None
    )


MEASURE = Module(
    name="measure",
    version=1,
    stores=True,
    needs=(Needs(module="sample", lowest=1, highest=1, optional=True),),
    adds=(Adds(to="sample.node", fields=schema_of(Size)),),
)

TEXT = Nullable(
    TextField(max_length=8)
)  # a customer's field; its kind comes from Kinds
SHADE = Schema("Shade", (Member("shade", TEXT, default=None),))

ONE = Assembly(  # in the program
    (SAMPLE, MEASURE),
    enabled=frozenset({"sample", "measure"}),
    custom=(Adds(to="sample.node", fields=SHADE),),
)
TWO = Assembly((SAMPLE,), enabled=frozenset({"sample"}), custom=())

NODES = ONE.graph.registry[Node].doctype  # DocType[Node]
ANSWER = record_from(Node, {"name": "a", "custom.shade": "red"}, NODES.schema)
if isinstance(ANSWER, Accepted):
    HIGH = part_of(ANSWER.value, "measure", Size).high  # int | None
    COLOUR = values_of(ANSWER.value).read("custom.shade", str)  # str | None
```

In `ONE` the fields are `name`, `custom.shade`, `measure.high`, `measure.near`; in `TWO` only `name`, and `custom.shade` is an `UnknownField`.
**That is the one road:** the DocType of the application, and `record_from` with its schema. `sample`'s own code takes it too, so it works with and without
extensions. `NODE.checked` and `Node(name="a")` know the plain schema, and the application's DocType refuses such a record.

## Signatures

`src/dotmac_core/extension.py`, a file of its own: it knows nothing of `Module`, so it can be built beside K19a.

    KERNEL: Final = "kernel"                  # moves here from module.py, which imports this file: one source (CP03)

    class Adds:                               # final, frozen, slots, kw_only
        to: str                               # the key of the DocType, so nothing has to be imported (CP05)
        fields: Schema                        # not in repr, as it would show defaults

Added to `src/dotmac_core/module.py`. **`Module` gets one more part, and `stores` counts what it adds too. Nothing else of K19a's parts changes.**

    class Module: ...
        stores: bool                          # whether it stores anything, what it adds too. It has to be said (CP07)
        adds: tuple[Adds, ...] = ()           # kept in the order of `to`

Added to `src/dotmac_core/assembly.py`. **The call of `Assembly` changes: `custom` has to be said.**

    class Waiting:                            # final, frozen, slots
        source: str
        to: str

    class Assembly: ...
        custom: tuple[Adds, ...]              # what the customer adds, in the order of `to`
        waiting: tuple[Waiting, ...]          # who is on, and adds to what is off or absent; by source, then `to`
        def __init__(self, installed: tuple[Module, ...], *, enabled: frozenset[str],
                     custom: tuple[Adds, ...]) -> None: ...

- **One class for both.** An `Adds` has no place for a source. In a `Module` it is the name of that module, in `custom` it is `custom`. So nobody can say that a field is somebody else's (CP03).
- **Why `custom` has no default:** whoever switches a module makes a new `Assembly` of the old one. If he forgets `custom=old.custom`, all fields of the customer would be gone without a word (CP07).
- Two `Adds` are equal if `to` is the same **and** the fields are by `is_same`, since `1` isn't `True` (D-010). The `hash` is that of `to`. `replace` of an `Adds` or a `Module` judges again.
- The fields of a module are those of a record, by `schema_of`, so `part_of` gives them back typed. Those of a customer are a `Schema` made of `Member`s.
- **A new DocType** with the same key, revision and record and the extended schema goes in the registry. Nothing is kept outside a value: no cache, and no list by key.
- **The order** is that of K19a: the DocType's own fields, then by the name of the source; inside one source as its author wrote them.

**What the type checkers see.** Both, strict, for 3.12 and 3.13: `NODES` is a `DocType[Node]`, and the last two lines of the example have the types beside them, without a cast or `Any`. Both refuse:

| Refused by both | mypy | Pyright |
|---|---|---|
| `fields` or `custom` left out; `Adds` by position; `Adds(..., source="measure")`; `Node(high=1)` | `call-arg` | `reportCallIssue` |
| a DocType as `to`; a record or a declaration as `fields`; a `Schema`, a list or a dictionary where a tuple of `Adds` belongs | `arg-type` | `reportArgumentType` |
| a change of `custom` or `waiting`; reading `Node(name="a").high` | `misc`; `attr-defined` | `reportAttributeAccessIssue` |

They don't see a wrong key, nor that a value given by its key is of the wrong kind: that is judged when it runs.

## The rules, in their order

One fault is told, as in K19a: one rule after the other over all modules, the lowest first, whatever order was given. The numbers go on in K19a's table; 5 was free.

| | Rule | Otherwise `DefinitionError` |
|---|---|---|
| 1a | **one declaration, when it is made.** `Adds`: `to` is a key | K06a's: `node: must be an owner and a name` |
| | its owner isn't `kernel`, for a module and for the customer alike (DEC-065). **Nor does a link in the fields point to one,** told last of this declaration: it would wait today, and begin to work when K19c brings the type, without anybody having changed anything. K19c may loosen both together | `kernel.switch: must not be added to, since it is the Kernel's own`; `sample.node: must be given links that don't point to kernel, unlike near` |
| | the fields are a `Schema` | `sample.node: must be given fields as a Schema` |
| | none has a source; then, none was taken out of an application ([below](#nothing-of-one-application-reaches-another)) | `sample.node: must be given fields without a source, not measure`; `sample.node: must be given fields of its own, not those of an application: shade` |
| | **each may be left out:** it has a default; then, no link in it is written in quotes, which K08b never takes in an added field | `sample.node: must be given fields with a default, unlike high, near`; `sample.node: must be given links without quotes, unlike near` |
| | `Module`, after its structures (the whole order is below): a tuple of `Adds`, each DocType once | `measure: must have a tuple of Adds`; `measure: must add to sample.node once` |
| | none is its own: such a field belongs in the record | `sample: must not add to its own sample.node` |
| | **who adds, stores:** a module with a non-empty `adds` says `stores=True` ([DEC-052](engineering/DECISIONS.md)); every DocType that it adds to is named, in the order of the keys | `measure: must store something, since it adds to sample.node` |
| | **it needs whom it adds to** | `alpha: must need sample to add to sample.node` |
| | **a reference is a `Link`** in what it adds too, by K08b's `link_at`; the lowest place first, own ones (K19a) among them | `sample.node.beta.near: must be a Link, since its values are references` |
| | **it needs whom it points to** with what it adds too; the lowest module first, then the lowest link, own ones (K19a) among them | `beta: must need measure to point there with sample.node.beta.near` |
| | **a link to an optional need,** own (K19a) or added, can be null and has no reference as its default, by K08b's `check_waits`; same order | `sample.node.beta.near: must be optional, since measure may be absent`; `sample.node.beta.near: must not have a reference as its default, since measure may be absent` |
| | **a way back of its own isn't also a field that it adds** to that DocType, by `Reverse.key` | `sample.node.alpha.notes: must not be a field too` |
| 1b | `custom` is a tuple of `Adds`, each DocType once | `custom: must have a tuple of Adds`; `custom: must add to sample.node once` |
| | **each reference in it** is a `Link` | `sample.node.custom.near: must be a Link, since its values are references` |
| | **each link in it** can be null and has no reference as its default, whatever is on, off or absent | `sample.node.custom.near: must be optional, since measure may be absent`, and as above |
| 5 | what is added to is there, if its module is installed, on or off | `sample.nod: must be there, since fields are added by alpha, beta, custom` |
| 6, 7 | all that is installed, and then what is enabled, fits together **with its fields added** | those of K08a, K07b and K08b |

- **The order in a `Module`:** name, version, `stores`, needs, DocTypes, structures (a tuple, about its own, the other end plain), lifecycles, `adds` (a tuple, each DocType once, not its own), that it stores, the need to add, references, quotes (K19a), the need to point, the owner of rows (K19a), the link to an optional need, the way back. DocTypes are a tuple; then K08a judges **key by key,** the lowest first, each for its own, there once, and its class once; then none is extended. So `measure.a` given twice is told before `sample.x`. So `measure` that brings `sample.extra` with a link to itself hears `measure: must not own sample.extra` and nothing about a need.
- **All of these are told to the author,** in his own tests, and not to whoever installs the module ([DEC-021](engineering/DECISIONS.md), 10 as corrected; the reason of DEC-020). Nothing but the module is asked: not whose DocType a link stands in, not the needs
  of its needs, and not whether the other is on, off or absent. To point to itself needs no need.
- **`custom` has no needs to say.** Each link in its fields counts as an optional need, in 1b, 6 and 7. So no customer field can stop a module from being switched off.
- **7 still finds no fault of modules** (K19a): an added link, a customer's too, can wait as well. `Module` and `custom` call the same `check_waits`.
- **`stores` counts what it adds** ([DEC-052](engineering/DECISIONS.md)). The values of an added field stand in the namespace of the module that adds it. How is K09b's, and is tried before its design; the rule holds whatever comes out. So `stores=False` with `adds` is refused when the module is declared, and its author hears it. 0.3 stores nothing and asks for no database: here it is only said. It is asked now because taking a rule away later breaks nobody, and adding it later would (CP03, CP07). `custom` has no `stores`: who keeps a customer's values is open (D-086).
- **5** looks at the keys of all that is installed, so 7 can't fail by it. For a module that is absent nobody can know whether the name is right; `waiting` shows it, as `inactive` shows a link.
- **Off and absent stay apart** (CP07): fields of a module that is off are in no DocType, and still in `installed`, where K09a reads whose column it is. Of what is absent nothing is there.

## Nothing of one application reaches another

A DocType that an application extended holds the customer's fields and their defaults (DEC-043, 5; CP05, CP08). Two reviews and I found nine roads by which a module could carry it into another application. A guard for each has no end (CP04, DP07). **The cause is one:** an extension exists only after an assembly was made, and a module is a declaration from before. So the question isn't where it is hidden, but what it is.

**The rule: what an application extended is no constant.** A declaration is made of constants: K05.1a already refuses a setting, a default, a value or a choice that holds, however deep, anything that can change. Which fields a DocType has in an application depends on the application, so for a declaration it isn't fixed.
`Assembly` puts a private mark on each added field, by `of_application(schema)` in `schema.py`. **It is one object for all applications,** and K05.1a takes it for no constant: it says "of an application", not of which. A `Member` that is declared has none; what moves a member, `extended`, `part` and copies, takes it along (`_under` in `schema.py`). Nothing walks through a module, and nothing new is asked at a declaration. What a module hands over outside its kinds is looked at directly, and that list is closed, since each is a class of the core: a DocType, the other end of a `Reverse`, and the fields of an `Adds`.

| Road | 1. Mark, and a walk through all that a module hands over | 2. Another class for what is extended | **3. The mark is no constant** | 4. Only the direct places |
|---|---|---|---|---|
| a DocType that is brought | closed | closed | closed | closed |
| the other end of a `Reverse`, its module there or absent | closed | closed | closed | closed |
| a field with a source in an `Adds` | closed | closed | closed | closed |
| a setting of a kind: DocType, schema, member, registry, graph, structure, description, the application itself | closed | only if the class is no constant either | closed | open |
| a default | closed | the same | closed | open |
| a value of an enumeration | one more branch | the same | closed | open |
| the same through another enumeration, also in a `ChoiceField` | one more branch | the same | closed | open |
| a field of a linked class, whose kind holds it; that module absent | one more branch, into classes | the same | closed, when that class is declared | open |
| a field copied by `Schema.part` | closed by the mark | another class for `Member` too | closed | open |
| **Code** | some 45 lines, and a branch for each new thing that can hold something | `DocType`, `Member` and all that take them | some 25 lines in `schema.py`, two in `record.py` | none |
| **Promises of 0.1 and 0.2** | none changes | `registry[Node].doctype` is no `DocType[Node]` any more; `checked`, `Ref` and `Graph` change | none changes: only an `Assembly` marks, and that comes with 0.3. What somebody extends by hand stays a constant | none changes |

**Recommended: 3.** It uses a judgement that is there already, and it is complete for a reason and not by a list: whatever a `Module` holds is a name, a number, or a class of the core made of fields, and every field's kind, default and choices were judged as constants. 1 has to follow each new container; 4 doesn't keep DEC-043, 5.

**Who sees the mark.** `hash` and `repr` don't. `==` does since [DEC-053](engineering/DECISIONS.md), for it reads everything a field carries:

- Two equal applications are equal, and a record of one is taken by the other (B3, B11), since the mark is the same object.
- **A DocType that somebody extended by hand, with the same fields, is another one** than the application's: not equal, and each refuses the other's record (B24). That is right: the one road is the DocType of the application. Take `alpha`, which makes its records with a schema that it extended by hand with its own fields. It is refused in its own first test, with `sample` alone beside it. If `==` left the mark out, that would pass, and fail only once `beta` adds a field too: whoever installs both would hear what only `alpha` can repair (CP05). By hand against by hand stays as in 0.1.
- **`part_of` has to leave it out.** It asks whether `Size` declared this part, and `Size` belongs to no application. So it marks both sides before it compares. Without that, `part_of(answer, "measure", Size)` is refused for every record of an application: found in this trial, and B7 notices it.
- Written with `pickle` and read again, such a DocType isn't equal to itself, since its mark is another object. Storing that way isn't offered (K01.1).

The author hears it in K05.1a's words, `pick: must be a field that can't change`, when he declares the field. **The price:** no kind, default or choice can hold an application's DocType. Who needs one gives its key.

**What stays open,** and no test may claim it. The second and third were found by the reading of `f2cfbed`, on today's code. They get no guard: each would be one more road watched and not the cause (CP04, DP07).

| | Why |
|---|---|
| what hangs on a class, such as a `ClassVar` on a kind, what is put on a choice after its class was made, or a variable of the program | it is the program's own ([TRUST.md](TRUST.md)), and nobody reaches it through an application |
| **the values of a record,** `values_of(record)`, as a setting of a kind: they carry names such as `custom.shade`, and what stood there | on purpose: values are plain, unchangeable data, and no field is in them. Who reads a record may pass on what he read |
| **the written type of a kind,** `Box[<the application's schema>]`, which `member.written_type` gives back | K05.1a asks a written type which class it is and doesn't look between its brackets, where anything may stand (K05.1b). No rule is read from it, and no added field comes into another application by it |
| a new field made from parts: `Member(one.name, one.field, default=one.default)`, or `replace` of a member, which is the same | on purpose. It is a new declaration, under the name of who makes it, and its parts were constants before any application was there |
| a declaration that is used twice, such as `custom=old.custom` or one `Adds` for two applications; a plain value read from a record | on purpose: that is how an application is made again (B11, B23), and a text says of nobody that it is his |

## Two strangers

Every place where a module can name, demand or claim something, with two authors who don't know each other, each right by himself:

| Place | What happens |
|---|---|
| the name of an added field | whole names: `alpha.notes`, `beta.notes`, and `notes` when `sample` gets one later |
| the same record for the fields | two parts; `part_of` asks by source |
| adding to the same DocType, or the same one that is absent | both, or both wait. A key is all they say, so no revision and no class can differ |
| their own copies of an absent DocType, to describe it, that differ in revision or class | **can't stand together,** the known limit of DEC-010, decided in [DEC-020](engineering/DECISIONS.md). Who imports the DocType from its owner never meets it, and `Adds` needs no copy |
| **a demand on whoever makes the record** | none is possible: every added field has a default |
| a lifecycle for a DocType of somebody else | none can be given (K19a) |
| a field, and a way back of somebody else | don't meet. Only `beta` could meet itself, and is told in 1a |
| a need, or a link | each asked by itself |
| the place of a field | `aaa` stands before `alpha`, which moves by one. No name changes, and values are found by key: note for K09a |
| the names `custom` and `kernel` | no module can have them, told to its author; to a DocType of `kernel` nobody can add or point, told when the `Adds` is made, or by the `Module` for an own link (K19a) |
| two needs of one module in ranges that don't meet | **can't stand together once that module is installed** (K19a, 3b), or if one of them requires it. The message names each that the installed version doesn't suit: one, or both. While it is absent and both need it optionally, both are right (A60 to A60c) |
| two modules with one name | **can't stand together** (DEC-021), as with packages. `Alpha` and `alpha` are two, and K09b keeps their namespaces apart (K19a) |
| one record class under two keys | **can't stand together** (DEC-010) |
| a link that stops the deleting of what it points to | so for every link, added or not: K14d |

## The cases

| Case | Answer |
|---|---|
| X1, X2, X3 | a new DocType for each application, and no cache; `checked` compares the schema (K06a) |
| X4 | K19a, 1a: `sample.node: must come without the fields of alpha` |
| X5 | B80. An `Assembly` gets its parts after rule 7; what is handed in is never changed |
| **X6** | 1a, a default for every added field, a customer's too. So `record_from(Node, {"name": "a"}, schema)` is accepted in every application that has `sample`, and what others added is there with `given` false. For what a customer wants filled in there is a rule of an operation (CP01) |
| X7 | B81. Whole names; 1a for `beta` alone (B49) |
| X8 | `part_of` by source |
| **X9** | right while `measure` is absent or off: both are in `waiting`. Once it is on, both are in, in the order of their names, whatever its revision. An `Adds` says a key, so what K08b leaves open about an absent DocType isn't touched |
| X10 | K19a, 1a, also in a `Needs` |
| X11, X12 | the order; a need moves nothing, another source may move a place |
| X13 | an `Adds` has no source, a `Member` with one is refused in 1a, an extended DocType by K19a |
| **X14** | data has nowhere to say `measure`: its fields come in by `custom`. A `Member` that says it is refused when the `Adds` is made, so before anybody asks whether `measure` is on, off or absent, and in the same words. `measure.point` can never hold a customer's value |
| X15, X16 | 1a and 1b |
| **X17** | `sample.node` without a need of `sample`: 1a, `alpha: must need sample to add to sample.node`, so whatever the state of `sample`. `sampel.node`: 1a, `alpha: must need sampel to add to sampel.node`. `sample.nod`: 5, `sample.nod: must be there, since fields are added by alpha`, with all who add to it. A customer's `sampel.node` is in `waiting`, since he has no needs to compare with |
| X18 | `Kinds.build` answers `UnknownKind`, and without a kind there is no `Member` to hand over |
| **X19** | K19a, 1a: `beta: must need measure to point there with beta.li.near`. `beta` can't be made, so there is no application to ask about in any of the 24, one message in all, and K08b isn't asked. The message names all three |
| **X20** | 1a asks the module that adds, not the owner of the DocType. (a) `beta: must need measure to point there with sample.node.beta.near`, whatever `sample` needs; (b) right |
| X21 | K19a, 1a, by `beta`'s own needs only: `beta: must need measure to point there with beta.li.near` |
| X22 | right: itself, and `sample`, which it needs already to add to it |
| **X23** | the extension happens before both judgements, so an added link is judged like an own one: in `links`; in `inactive`; in `inactive`. With a reference as its default, or never null, **it is answered earlier** (DEC-021, 12): 1a when `beta` is declared, or 1b for a customer, in all three states alike. With a required need both are right |
| X24 | B82. K07b takes own links only; `pointing_to(POINT)` shows `beta.near`. If a name ever comes, its module is the source of the link (DEC-021) |
| X25 | [K19.1](K19.1-imports.md) |
| **X26** | the graph has what is on; `installed` has the `adds` of what is off, and nothing of what is absent. What is on and adds to something off or absent is in `waiting`. So three states can be read side by side, and none looks like another |
| **X27** | 1a. Two of the four declarations of T01 are refused, those without a default, also with null allowed. The message names the DocType and every such field |
| X28 | a missing need is refused in 1a, before there is a state. The rest is judged for all that is installed: 5, `sample.nod: must be there, since fields are added by alpha`; 6, `sample.node.alpha.near: must have its target measure.pont` |
| X29 | `point` beside `measure.point`; 5; K19a, 3b |
| X30 | not equal, though revision and hash are; `installed` has the version of each module |
| **X31** | B83. The structures are handed on as `sample` wrote them, about the plain `NODE`. K08b compares key, revision and record, and they are the same in the extended one. `sample` needn't know who extends it |
| X32, X33 | the one road, and the table of the type checkers |
| X34 | K05's `measure: is not a part declared by Size`. The program asks `presence` first |
| X35 | nothing searches. To be proved by `tools/outside.py` |
| X36 | the exact class is asked first. A kind is asked when a field is declared, and by no `Adds`, `Module` or `Assembly`: a field that goes into a schema keeps what was judged (K08b's change of `schema.py`) |
| X37 | the order of the table: in a `Module` the list above, each with its neighbour; in an application `custom` with its links before 2, 4 before 5, 5 before 6. Within one rule the lowest, whatever the order of `adds` and `needs` |

No difference in outcome with the cases.

## Depends on

K19a (`Module`, `Needs`, `Assembly`, `CUSTOM`), K08b (`Graph`, `check_waits`, `link_at`), K08a (`Owner`, `Registry`), K07b (`whole_name`), K07a (`link_of`), K06b (which made `check_key` public), K06a (`define`),
K05 (`is_same`, `check_name`, `part_of`), K04 (`Schema`, `Member`), K05.1a (`cannot_change`), from the imports of the prototype.
K19a is the one immediate edge, and leads to all others. **Equal to the queue:** `After` says K19a. `Kinds` is used by who makes a customer's field, not here. No right, table or operation is in a signature.

The next rows can rely on: every field in the registry has its source in its key; an added one has a default; a link that a module adds has a need, and one to what may be off or absent can be null. **Who adds says that it stores,** so K09b finds in `installed` a namespace for each field that a module adds, also of what is off. **Notes for K09a:** the revision of a DocType doesn't say
which added fields it has (X30), and the place of a field can move (X12). So a codec goes by the whole name and the version of the module that adds. `custom` has no version: there the fields themselves are compared, by `is_same`.

## Size, and what isn't there

Some 230 lines more than K19a alone in the first prototype, K19.1's among them, and the mark. Left out as not needed (DP07): a revision of an addition, a class of its own for a customer's fields, a source to
be compared, needs of a customer, a name for the way back of an added link, a typed call for records with added fields, the Python package in `Module`, and a list of all faults.

## Tried, and only reasoned

All of it in throwaway prototypes, 3.12.15 and 3.13.16; the tests of the repository weren't run. It is evidence for the paper, not for the row.

- **On today's code,** `f53e5c4`, whose `src` is that of `f421bcb`, with the mark put into its `schema.py`: B1 to B11 with B10a to B10h, B16, B23, B24, B42, B45, B46, B50's wrong lists, B56 to B59, B80 to B83, B84 and B85, and what stays open. Both versions gave the same answers, and strict mypy accepts both changed files. Of B3 only the new process wasn't.
- **What had changed** since the trial before (`41d9f73` on `d133dca`): `==` sees the mark; `part_of` needs its two lines; an attribute that a choice gets in `__init__` is looked at now, so that road is closed; B82's second message has other words.
- **Before that,** with K08b's own code: every other answer in [the cases written out](kernel-plan/evidence/K19b-cases.md), but for what type checkers say.
- **The first prototype** (`e93e577`): X1 to X23, X25 to X34, X36, X37, with faults in every order of modules, of `adds`, `needs` and `custom`; X6 in 162 applications, X19 in its 24, two threads for X1, 52 wrong objects for X36; and 6,079 states of on and off of four modules with random needs, links and customer's fields: what 6 took, 7 never refused.
- **Wrong designs, to see that the cases notice them:** a compulsory field let in fails X6 and X27, a cache by DocType fails X1 to X3, added links judged by the owner of the DocType fail X20, needs left to the graph fail X17, an absent target refused fails X9, `custom` always last fails X1. Only own links asked, or not the default, or not `custom`, fail X23; ways back not asked, or without their DocType, fail X7; needs before owning fails X37; the mark without `part_of`'s two lines fails B7.
- **Only reasoned:** X35, B34, B35, and the second line of B24, whose first line was tried. Of the four rules compared above, 1 was tried in an earlier form, 2 and 4 weren't.

## What may come in

By DEC-026 (6), before the first test: the rules above against the shared list, `tests/units/lets_in.py`. K19a's table holds for what `Module` had before. It settled open cells and is no longer crossed in the tests (DEC-030, 1), as in K19a.
What this one left open is [decided in the evidence](kernel-plan/evidence/K19b-table.md).

| From the list | `Adds`, in a `Module` or as `custom` | An `Assembly` |
|---|---|---|
| two sources, one name: `name` of its own, from `hr`, from `custom` | the very same `Adds` may stand in both: whose it is, is said by where it stands | three fields, `name`, `custom.name`, `hr.name`, in every order of modules. The order "`hr` then `custom`" of `schemas()` never comes out |
| one extension in two assemblies | one `Adds`, one `Module`, used twice and never changed | two DocTypes, equal, not the same object: a record of one is taken by the other. With another `custom`, or none: not equal, and each refuses the other's record. The one made first, and the declaration, stay as they were |
| `HOW_MANY` | `Adds`: none to three; two or three to one DocType: `hr: must add to sample.node once`. Fields: one to three; a `Schema` of none doesn't exist (K04) | sources of one DocType: none to three, and the customer; DocTypes of one source alike |
| `FIELD_NAMES`, `ADDED_ONLY`, `LIKE_NAMES` | each, `tenant` and `version` too: with their source they are no part of what stands beside a record | side by side, each under its key |
| `LIKE_SOURCES` | – | `HR`, `custom`, `hr`, `hrplus`, `xhr`, in this order; `part_of` for `hr` gives those of `hr` only |
| `KEYS`, `LIKE_KEYS`, as `to` | each. `Crm.point` needs `Crm`, and `crm` doesn't do | `crm.points` where only `crm.point` is there: 5 |
| `doctypes()` | can't come: a key is said, no DocType | the plain one, each revision and the other class are extended alike. An extended one: K19a, 1a |
| `schemas()`, as `fields` | those with a source: `must be given fields without a source, not custom, hr` | – |
| `VALUES`, `states()`, as defaults | each is a default, also null, `False`, `0`, `""` and a state that counts as false. Two `Adds` are equal only if `is_same` says so; one with a state that can't be hashed has a hash, that of `to` | taken; two applications that differ only in it aren't equal |
| `KINDS`, `allowed_kinds()` | each kind; a customer's comes from `Kinds` as a field in a `Member` | nothing is asked of it |
| a reference that is no `Link` | refused by the `Module`, or in 1b for a customer, whatever is on, off or absent | can't come |
| `links()` | with a class or `Record`: taken. **In quotes: `sample.node: must be given links without quotes, unlike near`** | the first two: active, or inactive |
| `refs()`, `IDS`, as defaults of a link | with a required need only; for `custom` never | – |
| a module on, off, absent | the same answer in all three | pointed to by an added link: in `links`, in `inactive`, in `inactive`. Added to: the fields are there, then twice in `waiting`, which stands by source, then by `to` |
| `MOVES`, actors, contexts, places, memberships | can't come: who may see or write a field is K13a's | can't come: `custom` is for the whole application, never for one tenant |

**The list lacks, for this row:**

| Example | Rule |
|---|---|
| an `Adds` made twice, equal; one with a link that is null or not, without a default, with null, with a reference | equality of `Adds`; the link to an optional need |

## Tests

`tests/units/test_extension.py`, additions to `tests/typing_assembly.py`, `tests/refused/extension_wrong.py`: [the cases written out](kernel-plan/evidence/K19b-cases.md) under their own numbers, with exact messages, and each pair of neighbouring rules. X35 in `tests/outside`.
K19a's tests say `custom=()` from then on, in their one helper. `tests/units/row_k19b.py` is the table of signatures for `extension`, and `row_k19a.py` gets the new parts (DEC-033).
"The lowest first" gets a case with two faults in each rule that says it: B84, B85.
Every module of a test that adds says `stores=True`. The list below is tested line by line (DEC-034), and nothing of a later release is imported (DEC-038). What a user is promised of a refusal: [K19a](K19a-assembly.md#tests).

## What it must never do

| | Never | Shown by |
|---|---|---|
| 1 | **a field that one application adds is a field of another,** in a schema, a record, an answer or a hash used as a key, made before, after or in between; also by a DocType, schema or member in what a module hands over. Not claimed: what [stays open](#nothing-of-one-application-reaches-another) | B1, B3 to B6, B9, B11, B24; B10 to B10g |
| 1a | the mark keeps an application's own record from being read, or equal applications apart | B3, B7, B11 |
| 2 | adding changes the record class, its schema, the declared DocType, the `Adds` or the `Module` | B2, B11 |
| 3 | a record of one application passes for that of another with other fields | B5 |
| 4 | **a source gives itself out as another:** by an argument, a `Member`, an extended schema or DocType, data, or a like name | B10, B15, B30 to B33 |
| 5 | **a need that isn't said passes:** to add, or to point with an added link (own ones: K19a); whatever is on, and whoever else has the need | B43, B45, B56 to B58 |
| 6 | the message about a missing need depends on whether the other is on, off or absent | B43, B45: no application is asked |
| 7 | a stranger's field keeps a module from making its own record | B18, B36 |
| 8 | a field disappears without a word: `custom` forgotten, a misspelt key, a module that is off | B19, B20, B23, B52, B53 |
| 9 | one source that adds twice is merged, or the last one wins | B40, B50 |
| 10 | the order given, or a need, moves a field | B13 |
| 11 | a customer's field stops a module from being switched off | B21, B51 |
| 12 | a field of what is off is taken in data | B4, B23 |
| 13 | who installs hears what only the author can repair | B36 to B49, B56, B59: each is told by the declaration alone |
| 13a | a field is added to a DocType of the Kernel, or a link points to one, and waits there until a Kernel brings it | B34, B35; own links: A75 |
| 14 | a default or the fields of an `Adds` stand in a `repr` | `"secret"` as a default of `alpha` and of a customer |
| 15 | a kind, its hash too, is asked by an `Adds`, a `Module` or an `Assembly` | a kind that counts |
| 16 | a module adds fields and says that it stores nothing, and hears of it only when somebody gives it a database | B46, B59 |

## What no code checks

As in [K19a](K19a-assembly.md#what-no-code-checks), where the rest of the list is. No test may claim one of these.

| It has to be so | Who keeps it |
|---|---|
| `custom=old.custom` is passed on when a module is switched. Only that `custom` is said is checked; `()` is taken, and the customer's fields are out | who switches: the host, later K19c |
| records are made with the application's schema. `Node(name="a")` is right everywhere, and only `checked` notices | who makes the record; K14c and K16a for a request |
| somebody's field is read by its key as text, `read("beta.notes", str)`, only with a need | the module's author |
| what [stays open](#nothing-of-one-application-reaches-another), and the program's own variables | who writes the module, and the host that takes it ([TRUST.md](TRUST.md)) |

## A reference that is no `Link`

A kind from outside may have `Ref` as its values (K05.1a). Such a field holds a reference, but `link_of` gives nothing: no link in the graph, and no need that is missed. I found it while writing the cases, and it is D-117. **Decided by [DEC-043](engineering/DECISIONS.md), 1:** it has to be a `Link`. K08b says so, by one function, `link_at`, and a `Member`
keeps the type that its kind said when it was declared, so nobody asks a kind.

| The field | Who refuses it, and when |
|---|---|
| own, null allowed or not | the `Module` that brings it, when it is declared; without modules the graph |
| added by a module | that `Module`. A graph sees it only once the DocType is there, and until then it stood in `waiting` |
| added by a customer | the `Assembly`, in 1b, also while the DocType is off or absent |

It says no target, so it can't wait for anything, and no need would make it right. A real link, null allowed or not, is judged as before. **What isn't seen:** a reference deeper inside a value, such as a tuple of them, and one that is written as text. Making the record alone stays allowed.

## What changed since the design was accepted

Accepted at `e0516c4`, and again at `f4f5a3f`. **Two statements were turned round after that:** `stores=False` with `adds` was allowed, and is refused now; `==` didn't see the mark, and does. No other rule or message of the accepted text changed.

| Change | By |
|---|---|
| a link in quotes is refused when the `Adds` is made | DEC-026 (6), in the [evidence](kernel-plan/evidence/K19b-table.md), after `e0516c4` |
| `Adds` stands in `extension.py`, not in `module.py`, and `CUSTOM` is K19a's. `KERNEL` moves from there to `extension.py` | one owner for each file (CP03), and building side by side |
| K08b is there, with code; where each helper comes from | `work/k08b`, `work/k07b-now` |
| no crossing; signatures, claims, the list "never"; tests of 0.3 stand on 0.1 to 0.3 | DEC-030, DEC-033, DEC-034, DEC-038 |
| lifecycles aren't this row's | DEC-043, 2: [K19a](K19a-assembly.md#lifecycles) |
| a reference is a `Link`; what an application extended is no constant. Both are stricter | DEC-043, 1 and 5 |
| `check_imports` is the row K19.1, with a paper of its own; the need of an own link is K19a's | DEC-043, 3; DEC-051; DEC-065 |
| what is said of the mark, and `part_of`; two roads more that stay open; what no code checks; the rows of 0.1 that are proved again | DEC-053; the [reading](kernel-plan/evidence/K19-reading.md) of `f2cfbed` |
| nobody adds or points to a DocType of `kernel` | DEC-065; the reading of `c5deb5f` |
| who adds says `stores=True` | DEC-052 |
| corrected: `to` counts in the equality of `Adds`; when two ranges clash, and who is named; B16's version | the review |

## Impact, and what can be built side by side

| | Files | Owner |
|---|---|---|
| New | `extension.py`, its tests, `row_k19b.py` | the builder of K19b |
| Changed | `module.py`, `assembly.py`, `typing_assembly.py`, K19a's tests and table | K19a's until it is accepted, then the builder of K19b. K19a's evidence is run again on the result |
| Shared | `tools/architecture.py`, `tools/assurance.py`, `tools/check.py`, `tests/units/test_rows.py` | the coordinator joins them |
| For 0.3 as a whole | `docs/releases/0.3.md`, `release/`, the list of modules in `tools/release.py`, the consumer | whom the coordinator names |
| Changed | `schema.py`, some 25 lines: the mark, `of_application`, and a comparison without it; `record.py`, two: `part_of` uses that | the builder of K19b |
| Not touched | every other accepted module | – |

**Both changed files belong to the qualified 0.1** ([DEC-060](engineering/DECISIONS.md), DP17). Its commit `38c6dd5` and its wheel stay what they are; the new ones come with 0.3. So before K19b is accepted:

- **The rows whose evidence they touch:** K04 (`schema.py`: `Member`, `extended`, `part`), K05 (`record.py`: `part_of`), K05.1a (what is a constant), K05.1c (fields of several sources), K06a (`checked`, and when two DocTypes are equal). No line of K06b, K06c, K07b or K08b changes.
- **Run again:** all tests, and the known and the generated faults of `schema.py` and `record.py`, each to be noticed by the tests that noticed it before. No expectation changes; one that has to is a fault of this design.
- **What 0.1 promises stays,** for only `Assembly` marks: no name, message, fault or order changes; what is extended by hand stays a constant, equal to its twin, and `part_of` gives it back; no kind is asked once more. The consumer of 0.1 runs against the wheel of 0.3, unchanged.

**Waits** for K19a to be accepted, and joins `main` as [K19a](K19a-assembly.md#impact) does.

**Partly side by side.** Beside K19a can go: `extension.py` with B30 to B39, since it asks nothing of `Module`; and the consumer's two modules. K19.1 comes after K19a, and can go beside K19b. `adds`, `custom`, `waiting` and rule 5 come after K19a is accepted, since they change its two files. One builder for both rows is the simplest; K19.1 can have another.

## What Core 0.3's consumer has to show

Somebody who saw neither source nor tests gets the one built wheel, the start page and the papers, and writes three packages that import only promised names: two modules by two authors, where the second adds fields to and points to the first without importing it, and a host. In one process the host makes two applications of the same first module: one
with the second module, one with a customer's field from data. It shows, in turns, that each takes its own fields and answers `UnknownField` for the other's; that the smallest record of the first module is right in both; that a record of one is refused by the other; that the second module is told apart as absent, installed and enabled; that the order handed over changes nothing; and
that a missing module, an unfit version, a circle, a need that isn't said and a source that isn't one's own are each refused, by type and `setting`, while both applications go on working. Strict mypy and Pyright accept it without `Any` or cast. It runs on Python 3.12 and 3.13, and wheel and installed files are the same before and after. Each of its two modules runs [K19.1](K19.1-imports.md)'s check on its own files. It claims nothing of rights, storage, switching a running application, or [different approved settings](K19a-assembly.md) for the two.

## Nothing left to decide

**Not here:** a name for a way back on another author's type by its key alone (DEC-043, 6), and one for an added link: `pointing_to` shows both, B82.

## Accepted when

The row K19b of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of [DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
