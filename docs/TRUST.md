# What the package protects against

Decided by the owner on 30 December 2026. Every unit is specified, tested and
reviewed against this page.

| | Example | Protection |
|---|---|---|
| 1. Invalid data | a text too long, an unknown name, `None` | always a typed answer, never an exception, and never a wrong value let through |
| 2. A wrong declaration | a default that the field refuses, a list as a choice | `DefinitionError` when it is declared, naming the setting |
| 3. A change by accident | `one.name = "b"`, `Example.name = ...`, `State.OPEN.value.append(1)` | impossible, or refused when it is declared |
| 4. Tampering with the inside | names with underscores of Python or of this package (`_value_`, `_member_map_`, `__values__`), `object.__setattr__`, a class that lies about itself, forged classes, `locals().update` | **none is promised** |

- **The line:** a program that uses only public names, and doesn't lie about what it
  is, belongs to 1 to 3. Everything else is 4.
- Writing entries into an opaque object of Python, such as the memo of
  `copy.deepcopy`, is category 4, even when the argument itself is public. Objects
  that decide about access keep their own protection.
- An object of the program that a value only points to, such as its own enumeration
  class, stays the program's. What it says there may change; which one it is, not.
- The state stored in a value is protected. Replacing an attribute or a slot on its
  class can change what existing values show, and remains the program's responsibility.
- Python can't stop 4. A program that does it can also change this package.
- A finding in 4 is no reason to refuse acceptance. Where protection against it
  comes for free, it may stay; code is never added for it.
- A finding in 1 to 3 is repaired before acceptance, however small.
- Access rights and tenants are not covered here: they get a page of their own.
