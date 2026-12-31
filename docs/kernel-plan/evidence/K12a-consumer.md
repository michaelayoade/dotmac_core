# K12a · Trial by a newcomer

By a new Codex session, 31 December 2026, at `8f497d8`, wheel `544a259c…`: the installed package and the guides, not the source. Unchanged from here on. Its P2 is D-076; the trial is repeated for that point after the repair.

**Candidate 8f497d8 — 7 Python runs**, including 3 for API discovery. One additional heredoc attempt was blocked before Python started. I used piped standard input with bytecode writes disabled.

### Normal use

Passed first implementation attempt. Ada belonged to A and B. Both bindings retained the same original context and returned their respective tenant UUIDs.

Identical record IDs, versions and values produced equal references but unequal snapshots. My lookup keyed by `(tenant, ref)` returned Ada’s A record in A and `None` in B. Automatic record isolation is explicitly deferred in the guide.

### Delegation

Passed first attempt. Both subjects belonged to both companies.

- A, one microsecond before expiry — accepted.
- B, before expiry — `OTHER_PLACE`.
- A, exactly at expiry and one microsecond afterwards — `EXPIRED`, including rechecking the existing delegation.

### Deliberate misuse

All corrections below were executed successfully. Diagnostics are verbatim.

| Mistake | Diagnostic | Recoverable from guide? |
|---|---|---|
| Omitted place | `TypeError: PlaceGate.bind() missing 1 required positional argument: 'place'` | Yes, supply `InTenant(A)` |
| Explicit `None` | `Rejected(errors=(NotBound(reason=<PlaceReason.NO_PLACE: 1>),))` | Yes, specify company |
| Plain UUID | `DefinitionError: place: must be an InTenant or the Installation` | Yes, wrap UUID |
| Unbound context | `AttributeError: 'Context' object has no attribute 'place'` | Yes, bind first |
| Withdrawn membership | `Rejected(errors=(NotBound(reason=<PlaceReason.WITHDRAWN: 6>),))` | Yes, restore membership |
| Closed company | `Rejected(errors=(NotBound(reason=<PlaceReason.CLOSED: 4>),))` | Yes, reopen company |
| Fake gate | `DefinitionError: gate: must be a Gate` | Yes, supply genuine gate |

### Findings

**P2 — Misleading success.** `works_in` accepted an invented `SimpleNamespace` carrying an `InTenant` place, although `made` returned `False`. Checking `made` first fixed it. The guide describes the separate provenance check, but the successful result is easy to misuse.

**P3 — Diagnostics.** The unbound-context `AttributeError` misleadingly suggests a missing attribute instead of a missing binding.

**P3 — Discoverability.** I needed `dir()` and signatures to discover imports, `field`, and `define(...).doctype`. The supplied guides lack a complete runnable example.

No other guide contradiction observed.

Consumer trial: COMPLETED
