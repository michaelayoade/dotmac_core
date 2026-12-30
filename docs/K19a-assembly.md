# K19a Modules and assembly

A module says in one piece what it brings and what it needs. An application says which
modules it has, and which of them are on. Both are values: nothing registers itself.

    SAMPLE = Module(name="sample", version=1, doctypes=(NODE, ITEM), structures=(OWNED, TREE),
                    migrations="sample")
    MEASURE = Module(name="measure", version=1, doctypes=(POINT,), migrations="measure",
                     needs=(Needs(module="sample", versions=(1,)),))

    APP = Assembly((SAMPLE, MEASURE), enabled=frozenset({"sample"}))

    APP.presence("sample")      # Presence.ENABLED
    APP.presence("measure")     # Presence.INSTALLED: its DocTypes aren't in the registry
    APP.presence("other")       # Presence.ABSENT
    APP.registry.of(Node)       # DocType[Node]

## Signatures

`src/dotmac_core/module.py`

    class Needs:                         # final, frozen, slots, kw_only
        module: str
        versions: tuple[int, ...]        # those that it was made for
        optional: bool = False

    class Module:                        # final, frozen, slots, kw_only
        name: str                        # the owner in the keys of its DocTypes
        version: int                     # goes up when others have to change with it
        needs: tuple[Needs, ...] = ()
        doctypes: tuple[DocType[Record], ...] = ()
        structures: tuple[Structure, ...] = ()
        migrations: str = ""             # the name of its history of tables; "" for none

`src/dotmac_core/assembly.py`

    class Presence(Enum): ABSENT, INSTALLED, ENABLED

    class Assembly:                      # final, frozen, slots
        installed: tuple[Module, ...]    # kept in the order of their names
        enabled: frozenset[str]
        order: tuple[Module, ...]        # derived: each after what it needs, then by name
        graph: Graph                     # derived: of the enabled modules only
        @property
        def registry(self) -> Registry: ...
        def presence(self, module: str) -> Presence: ...

| Rule, for a module | Otherwise `DefinitionError` |
|---|---|
| names are names (K04); a version is a whole number from 1 | K04's message; `sample: must have a version from 1` |
| what it holds are tuples of the right things; a need has a version | `sample: must have a tuple of needs`, and so on |
| it needs a module once | `measure: must need sample once` |
| its DocTypes have its name as owner | `measure: must not own sample.node` |
| its DocTypes have their own fields only: no member has a source | `sample: must give sample.node without added fields` |
| its structures are about its own DocTypes | `measure: must not describe sample.item` |

| Rule, for an application | Otherwise `DefinitionError` |
|---|---|
| a name is there once: **an owner of keys is one module** | `sample: must be installed once` |
| what is enabled is installed | `other: must be installed to be enabled` |
| a required need (not `optional`) is installed; and enabled, if the one that needs it is | `measure: must have sample installed`, `... enabled` |
| what is needed, required or optional, has a version that it was made for as soon as it is installed, on or off | `measure: must have sample in version 1, not 2` |
| needs between installed modules don't go round, optional ones included | `a, b, c: must not need each other` |
| a history has one module | `history: must have one module, not measure and sample` |
| the links find their targets | those of K08b |

- **Everybody is named:** each message names all modules that take part, in alphabetical
  order, and the order in which modules are given changes neither message nor result.
- An optional need may be absent or off, and changes nothing else then. `may_be_absent`
  of the graph is every optional need that isn't enabled.
- Fields for a DocType go through `Adds` and `Custom` (K19b) and nothing else. A module that
  gives a DocType with an extended schema would pass by its rules.
- Installed but off keeps its place in `installed` and `order`, with its history: what
  it stored is still there. Its DocTypes are in neither registry nor graph.
- An empty application is a right one. Two applications can share modules in one
  program, with other ones enabled.
- `version` isn't the version of a wheel, but of what others may rely on.

## Depends on

K08b, K08a, K07b.

## For the type checkers

Tried with both, strict: these signatures, several DocTypes and structures in one
module, and `APP.registry.of(Node)` as a `DocType[Node]`.

## Outside

- Fields for another module's DocType, and links to modules that aren't needed (K19b).
- Finding modules by itself, reading a manifest from a file, and loading by name: the
  application imports what it wants and passes it on.
- Switching while the program runs (K19c). Running migrations (K09b).
- **Rights:** what a module asks for becomes a part of `Module`, and what is granted a part
  that the application gives, both with K13a. Being installed grants nothing.
- **Tenants:** an assembly is the same for all of them.

## Tests

`tests/units/test_module.py`, `test_assembly.py`, `tests/typing_assembly.py`,
`tests/refused/assembly_wrong.py`

| Must succeed | |
|---|---|
| A1 | empty; one module; two that need each other one way; a chain of three |
| A2 | every order of three modules: equal assemblies |
| A3 | the three presences; an installed module that is off is in `order`, not in `registry` |
| A4 | an optional need: absent, off, on; the link to it inactive, inactive, active |
| A5 | a module without DocTypes; two without a history |
| A6 | two applications of the same modules, one with less enabled |
| A7 | `assert_fixed` for all |

| Must refuse | |
|---|---|
| R1 | a missing required need: not installed, and installed but off |
| R2 | another version, for a required and an optional need, that module on and off |
| R3 | circles of one, two and three, one with an optional need; the same message in every order |
| R4 | one name twice, one history twice, enabling what isn't installed |
| R5 | a DocType, and a structure, of somebody else; a DocType of its own with a schema extended by `measure`, and by its own name |
| R6 | version 0, `True`, `"1"`; no versions in a need; lists instead of tuples; `enabled` as a set |
| R7 | after a refusal an earlier application still answers as before |
| R8 | both type checkers: names as needs, a record as DocType, a tuple as `enabled` |

## Accepted when

The row K19a of [the queue](kernel-plan/WORK.md) holds, the tests failed first, Gate B of
[DELIVERY.md](kernel-plan/DELIVERY.md) passes, and an independent review agrees.
