# K17a · Independent prediction before code

Author: Codex, a new session that had not seen the design (its own statement below). Asked 31 December 2026, 03:34 WAT, at `37c2eb6`; delivered 03:35. The design `3187eb6` existed already, no code did. Unchanged from here on; differences are settled in `docs/K17a-audit.md`.

## K17a — Independent QA predictions

Read-only. I saw no proposed design, other branch, worktree or Git object. I used only the specified material in this folder.

Sources below abbreviate the K17a row as **K**, architecture as **A**, and TRUST.md as **TR**. C and T numbers identify the access decisions and test scenarios respectively. † marks a prediction requiring agreement.

| ID | Plan sentence | Input | Predicted outcome | Forbidden effects | Plausible implementation passing easier tests |
|---|---|---|---|---|---|
| QA1 | K “Persistable actor attribution, target, revision, operation, correlation and safe changed fields” | Create node 7, v1, default true approved | Created, correct attribution, place, key, UUID, revision, version, correlation and approved value | Invented before values | Records only explicitly supplied fields |
| QA2 | A “Audit explains who changed what.” | v3→4, approved boolean flips, choice changes, other fields equal | Changed, both old and new approved values† | Unchanged fields reported | Copies entire after record |
| QA3 | A “Preserve audit independently.” | Delete v4, discard record | Deleted, target and last version retained† | Live record dependency, fabricated after snapshot | Requires after snapshot for every entry |
| QA4 | K “Missing attribution” | Missing context, unbound context, substitute subject ID | Typed refusal, no entry | Anonymous or system fallback | Checks only that an ID exists |
| QA5 | C32 “A, both”; C34 “A, same correlation” | Nested delegated service call, subsequently remove service and giver | Service kind and ID, giver ID, evidence ID, place and original correlation remain readable | Evidence itself, directory dependency | Stores only effective user or live actor |
| QA6 | C11 “bound to A, and the input names a record of B” | A and B both have node 7, B snapshot supplied under A | Refuse wherever provenance is available† | History attributed to A for B's record | Compares UUID alone |
| QA7 | C12 “operation of the installation in a tenant, or the reverse” | Installation context with tenant-only operation | Refuse at boundary knowing operation scope† | Installation treated as unrestricted tenant | Accepts any nonempty place |
| QA8 | K06b “Two records with equal values may have different IDs.” | Before 7, after 8, equal values | Typed refusal | Cross-record entry | Compares record values only |
| QA9 | T04 “Row version delta” of one on success | v3→3, 3→2, 3→5 | Reject each† | Misleading revision sequence | Checks only increasing version |
| QA10 | K06b “Wrong target type in a typed call” | Same UUID, different DocTypes with identical fields | Reject | Mixed target or transferred approval | Compares field names and UUID |
| QA11 | K “unapproved field contents” | Hidden note changes between two distinct secrets | Identify change without either value† | Secret retained anywhere in entry | Redacts only when displaying |
| QA12 | K “unapproved field contents” | Hidden note secret→null, null→secret | Same redaction both directions† | Revealing which side is null | Leaves null visible |
| QA13 | K “safe changed fields”; host constraint | Approve text, integer, UUID, custom boolean-like field | Refuse invalid declarations with `DefinitionError`† | Accepting arbitrary typed contents | Checks runtime value instead of declared field |
| QA14 | TR “always a typed answer, never an exception” | Accepted foreign value raises secret-bearing exception during comparison or printing | Safe typed refusal if comparison fails† | Escaped exception, chained secret, partial entry | Catches only validation errors |
| QA15 | K “raw secrets or unapproved field contents in history, exceptions or logs” | Distinct canaries in evidence, hidden values and foreign exception | Inspect success, refusal, nested `repr`, logs and errors. Only safe metadata and diagnostics† | Any canary, including exception arguments | Sanitises `str` alone |
| QA16 | C25 “shown as set, without ID”; `Link` “Nothing of the other side has to be there yet” | Approved reference to nonexistent UUID | Capture typed reference without lookup† | Claiming existence, dereferencing, bypassing later reader protection | Requires target lookup or stores target contents |
| QA17 | T07 “upgrade … with rights, replay outcomes, audit”; K “revision” | Same key upgraded to v2, v1 approval, mixed snapshots | Preserve v1 history, reject mixed revisions, require exact approval | Reinterpreting old values under v2 | Keys approvals by name alone |
| QA18 | C29 “A, both owners” | Dedicated owner change U→V by W | Preserve U and V separately from W† | Losing either owner or treating W as owner | Derives ownership from attribution |

## Questions the plan leaves open

- **Which snapshot combinations and versions are legal?** I recommend create at v1, change at exactly +1, delete at the last version, and refusal when both snapshots are absent. This makes the operation unambiguous.
- **What constitutes a change?** Compare accepted field values using existing field semantics, independently of supplied/defaulted presence. Retain both approved sides. Hidden changes retain qualified field names only, with null indistinguishable from other hidden contents.
- **Who proves provenance and ownership?** `Snapshot` contains neither tenant nor owner. Require trusted upstream provenance and explicit protected ownership information for C29. K17a cannot infer either from UUIDs.
- **How should foreign failures and diagnostics behave?** Refuse safely when comparison is impossible. Never print foreign values. Keep diagnostics to fixed reasons and safe identifiers, excluding evidence IDs from `repr`.
- **Does capture establish reference validity or reader entitlement?** No. Capture records the reference. Operations establish validity, and K17b applies C45, including today's visibility, C25 and `all` reach for deleted records.

These are pre-code predictions, not acceptance evidence.
