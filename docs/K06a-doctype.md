# K06a DocType

A record says which fields there are. A `DocType` says **which kind of thing** that
record is, under a name that stays the same when the Python class gets another name.

    NODE = DocType("sample.node", 1, Node)

    NODE.key          # "sample.node": the owner and its own name for it
    NODE.revision     # 1: which version of the fields this is
    NODE.record       # type[Node], for both type checkers
    NODE.schema       # the schema of Node

With fields from elsewhere, the assembly gives the extended schema:

    full = DocType("sample.node", 1, Node, schema=schema_of(Node).extended("hr", more))
    record_from(full.record, given, full.schema)

| Rule | Otherwise `DefinitionError` |
|---|---|
| the key is `owner.name`, each ASCII letters, digits and `_`, starting with a letter | `must be an owner and a name` |
| the revision is a whole number from 1 | `must have a whole number from 1` |
| the record is a class made on `Record`, with fields | `must have a record with fields` |
| the record has no field called `tenant` or `version`: only the application says those, beside a record, so a client can never send one as a value. A field of another source has its source in front, `hr.version`, and may | `must not be a field of a record` |
| the schema is that of the record, or that one extended | `must have the schema of Node, extended` |

- It never changes, and is equal to another one with the same four things. Schemas are
  the same as `record_from` takes them: same class, equal, and shown alike.
- `repr` shows the key and the revision, never the schema: it has the defaults.
- Making one reads nothing, asks no kind anything and registers nothing: two applications can each have their
  own. Finding one by its key comes with K08a.
- `NODE.checked(record)` gives the record back if it is one of this kind, by class and
  schema; otherwise `must have a record of this DocType`.
- **It is exact about its record**, for both type checkers: a `DocType[Tag]` is no
  `DocType[Record]`. So `save(TAG, Node(...))` is refused in every function that takes a
  kind and a record. What holds kinds of different records, such as a registry, takes
  `AnyDocType`: key, revision, record and schema, to read only. `DocType` is built on it and
  is the only one; an object that merely looks like it, or is built on
  `AnyDocType`, is refused by both type checkers. `replace` is refused when it runs.
- The class of the record alone says which kind it is, also when a DocType is made inside
  a call. **Limit:** mypy doesn't refuse brackets or a wide type that contradict it at the
  declaration itself, `DocType[Node]("sample.tag", 1, Tag)`; Pyright does. Mypy then takes
  it for what it is, a kind of `Tag`, or for the wide type that the author wrote.
- The key and the revision are the program's own. They are never made from the name of
  a class or a module.

## Outside

Identity and versions of one record (K06b), one description of everything (K06c), links
(K07), the registry (K08), rights (K13), the state (K15).

## Test impact

- New: `tests/units/test_doctype.py`, `tests/typing_doctype.py`,
  `tests/refused/doctype_wrong_use.py`.
- Existing tests keep their expectations. The rule of `record_from` moves to one shared
  function; its tests in `test_record.py` and `test_schema_extension.py` hold it.
- Gates: one module in `tools/architecture.py`, one file in `TYPED`. Nothing is weakened.
- No module depends on `DocType` yet.

## Accepted when

The row K06a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
