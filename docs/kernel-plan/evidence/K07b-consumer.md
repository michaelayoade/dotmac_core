# K07b · Trial by a newcomer

By a new Codex session, 31 December 2026, at `db38cc7` (source as `3661745`), wheel `9497b35c…`: only the installed package and the guides. Unchanged from "Verdict" on.

**What came of it, by the coordinator.** Its P1 is no fault of the code: a way back for an ordinary link beside an owner is a right declaration, so nothing can tell which was meant. The guide didn't say so; it does now, under "What a pass doesn't say", with the points of its P2 and P4. P3: the example is complete now, and was run as it stands, with mypy and Pyright strict. To be confirmed by the next independent reader.

## Verdict — Usable, with gaps

K07b works for declaring structures. I would want a runnable example and clearer warnings about successful checks before relying on it in an application.

### Runs and first attempts

10 Python 3.12.15 runs using piped stdin and `-B`, eight strict mypy runs with caching disabled. Read-only, installed package and guides only.

- **Imports:** First attempt failed with `ImportError: cannot import name 'Record' from 'dotmac_core'`. Discovered imports through public runtime attributes.
- **Workshop:** `Order`, numbered `Line` owned through `job`, nested `Folder`, reverse `lines`. First complete attempt passed both.
- **Publisher:** `Volume` owns ranked `Section` records, themselves nested through `inside`, with reverse `subsections`. First attempt passed both.
- **Misuse:** All 14 raised `DefinitionError`. Mypy caught five. Every correction passed both.

### Misuse and recovery

Y means the guide and message together sufficed. Every correction was executed.

| Mistake | Exact message | Recovery |
|---|---|---|
| Two owners | `bay.slip: must be owned once` | Y, retain one |
| Ownership circle | `bay.jig, bay.kit: must not own each other` | Y, remove one ownership |
| Link as order | `bay.line: order must be a required whole number of its own` | Y, use number |
| Duplicate reverse name | `bay.order.lines: must be there once` | Y, rename |
| Nullable owner | `bay.slip: by must be a required link of its own` | Y, use job |
| List | `structures: must be a tuple of structures` | Y, tuple |
| Record class | `doctype: must be a DocType` | Y, use LINE |
| Foreign parent | `bay.slip: by must be an optional link of its own to itself` | Y, self-link |
| Field collision | `bay.order.ticket: must not be a field too` | Y, rename |
| Second reverse | `bay.line.job: must have one way back` | Y, remove duplicate |
| Another record’s number | `bay.line: order must be a required whole number of its own` | Y, local number |
| Defaulted number | `bay.slip: order must be a required whole number of its own` | Y, remove default |
| Hyphenated name | `job-lines: must be ASCII letters, digits and _, starting with a letter` | Y, rename |
| Wrong source field | `bay.order.lines: by must be a link of bay.line to bay.order` | Y, use Line.job |

### Findings and guide clarity

- **P0 — None** observed.
- **P1 — Misleading success (3–11, 49–50, 73).** Ownership followed `job` to order 1 while reverse `slips` followed `prior` to order 2. Both checks passed. Explicitly warn that matching ownership and reverse links is the programmer’s responsibility. Using `job` twice fixed it.
- **P2 — False confidence (51–52, 57, 134–135, 164–165).** Clear exclusions. Mixed revisions, half-circles, duplicate numbers and circular folder data passed. `Ref[Order]` targeting `bay.folder` passed both checks, then rejected an actual order. Correcting the key worked.
- **P3 — Missing setup (7–17, 19–43).** Examples and signatures clear individually. Missing imports and complete declarations.
- **P4 — Wording (49, 61–81, 83–100, 113–136).** Rules, identity and typing limits clear. “Wrong order” overpromises. Ordering by minutes instead of sequence passed and reversed my intended ordering. Both were required integers.
