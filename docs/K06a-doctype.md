# K06a DocType

A record says which fields there are. A `DocType` says **which kind of thing** that
record is, under a name that stays the same when the Python class gets another name.

    NODE = define("sample.node", 1, Node).doctype     # DocType[Node]

    NODE.key          # "sample.node": the owner and its own name for it
    NODE.revision     # 1: which version of the fields this is
    NODE.record       # type[Node], for both type checkers
    NODE.schema       # the schema of Node

With fields from elsewhere, the assembly gives the extended schema:

    schema = schema_of(Node).extended("hr", more)
    full = define("sample.node", 1, Node, schema=schema).doctype
    record_from(full.record, given, full.schema)

## Made in two steps

`src/dotmac_core/doctype.py`, so `from dotmac_core.doctype import define`

    define(key, revision, record, *, schema=None) -> Defined[R]

    class Defined[R: Record]:    # final, frozen; holds only this
        doctype: DocType[R]

`define` judges by the rules below, and the kind is read from what it gives. The reason:
where the code around a call asks for `Record`, as `list[Record].extend` does, mypy reads a
record class that is given in that very call as `Record`, and a wrong record passes with it.
Behind `.doctype` that can't happen (D-041). The registry (K08a) gives the same `Defined`.

## A wrong program

| Rule | Otherwise `DefinitionError` |
|---|---|
| a kind is made by `define`, not by its class | `doctype: must be made by define` |
| a `Defined` takes a DocType only | `doctype: must be a DocType` |

- Exactly one positional argument and no keywords gives `DefinitionError` with setting
  `doctype`. Other calls give Python's `TypeError`; so do `dataclasses.replace(doctype,
  ...)` and `copy.replace` of Python 3.13. Both type checkers refuse every call that gives
  it something; an unpacked empty list of `Never` passes them and gives nothing. No call
  ever makes a kind.
- `replace` of a `Defined` is refused when it runs, by Python: without a change with
  `TypeError`, with another `doctype` with `ValueError` on 3.12 and `TypeError` on 3.13.
  Pyright doesn't look at what it is given.

| Rule | Otherwise `DefinitionError` |
|---|---|
| the key is `owner.name`, each ASCII letters, digits and `_`, starting with a letter | `node: must be an owner and a name`. An invalid text key is its own setting; `None` and a whole number are named as written, anything else by its class: a list gives `list`. So does a whole number that Python can't print: `int` |
| the revision is a whole number from 1 | `sample.node: must have a whole number from 1` |
| the record is a class made on `Record`, with fields | `sample.node: must have a record with fields` |
| the record has no field called `tenant` or `version`: only the application says those, beside a record, so a client can never send one as a value. A field of another source has its source in front, `hr.version`, and may | `sample.node.version: must not be a field of a record` |
| the schema is that of the record, or that one extended | `sample.node: must have the schema of Node, extended` |

- It never changes, and is equal to another one with the same four things. Schemas are
  the same as `record_from` takes them: same class, equal, and shown alike.
- `repr` shows the key and the revision, never the schema: it has the defaults.
- Making one with `define` reads nothing, asks no kind anything and registers nothing: two applications can each have their
  own. Finding one by its key comes with K08a.
- `NODE.checked(record)` gives the record back if it is one of this kind, by class and
  schema; otherwise `sample.node: must have a record of this DocType`.
- **It is exact about its record**, for both type checkers: a `DocType[Tag]` is no
  `DocType[Record]`. So `save(TAG, Node(...))` is refused in every function that takes a
  kind and a record. What holds kinds of different records, such as a registry, takes
  `AnyDocType`: key, revision, record and schema, to read only. `DocType` is built on it and
  is the only one; an object that merely looks like it, or is built on
  `AnyDocType`, is refused by both type checkers. `replace` is refused when it runs.
- The class of the record alone says which kind it is.
- **Read `.doctype`, don't pass a `Defined` on.** A function that takes a `Defined[R]` and a
  record can be given a wrong record in one call. Take a `DocType[R]`.
- **Limit:** a wide type that the author writes at the declaration itself,
  `made: Defined[Record] = define("sample.tag", 1, Tag)`, is accepted by both checkers;
  what is then done with `made.doctype` is judged by the core when it runs.
- The key and the revision are the program's own. They are never made from the name of a
  class or a module. A released revision never changes (the author's rule, unchecked).
  Changing the record's own definition requires a new revision. Extensions may differ at
  the same revision.

## Small world (DEC-023, D-094)

`tests/units/test_world_doctype.py`: every owner and name of ten parts, and four keys
without a point or with two, and four that are no text (108); twelve revisions, up to
10^30, with no, the own and an extended schema (36); `tenant` or `version` in each of four
places, both in either order, each with three schemas, and both names from another source
at two revisions; five things that are no record; twelve schemas; two authors' classes of
one name; 16 DocTypes of two keys, two revisions, two classes and two schemas, each with
each (256), and `checked` for each with twelve records, forward and back: three classes,
with and without an extension, each twice. Of what is made every part is looked at: key,
revision with its type, record by identity, each member with its source. The expected
answer is never made with a class or function of the program. A DocType has no call to the
host and keeps nothing, so nothing is changed between calls but the order of asking. Which
of two broken rules is told first isn't promised, so either is taken.

The expected members are written out from the field objects and defaults that the test
puts into its classes. Also: DocTypes that differ in exactly one part (key, revision,
class of another author, source, added field, its setting or default); `checked` with a
record of another source or author with as many members; each refused definition made
again after a good one; keys that begin alike. Zero, empty and `False` are said; classes
that only have the name of another, schemas that Python calls equal and names that differ
in case are each another one. The evidence counts each such kind of fault at every place.

## Outside

Identity and versions of one record (K06b), one description of everything (K06c), links
(K07), the registry (K08), rights (K13), the state (K15).

## Test impact

- New: `tests/units/test_doctype.py`, `tests/typing_doctype.py`,
  `tests/refused/doctype_wrong_use.py`.
- Existing tests keep their expectations. The rule of `record_from` moves to one shared
  function; its tests in `test_record.py` and `test_schema_extension.py` hold it.
- Gates: one module in `tools/architecture.py`, one file in `TYPED`. Nothing is weakened.
- Reopened for D-041: every test, typing example and wrong example of K06a, K06b and K06c
  makes a kind with `define(...).doctype`; their meanings stay. New tests for `define`,
  `Defined` and the refused constructor. No gate changes.

## Accepted when

The row K06a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
