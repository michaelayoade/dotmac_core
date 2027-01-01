# PL3 · Product line production plan

[Reference architecture](README.md) · [Configuration rules](VARIABILITY.md) · [Test selection](TESTS.md)

**Purpose.** Given one approved selection and the same immutable inputs, two independent builders must derive the same plan and tested artifact set. This design describes a proposed process. No build, migration or release command is introduced here.

## Required inputs

- A reviewed family catalogue and member selection, both versioned. Include the intended environment class and the effective date for policy resolution explicitly.
- An approved inventory of exact package versions, hashes, manifests, contract ranges, migration lineage and qualification evidence. Include the toolchain and platform lock. Use immutable references to approved policy versions and host bindings. Policy references identify customer-administrator-owned records or explicit synthetic administrator setup; the build and host cannot activate live business policy. Never put secrets in artifacts.
- An operation-to-test map and the baseline receipt for an upgrade. For a new installation declare an empty baseline. Record which production steps the current P4 or P5 milestone is allowed to exercise.

## One reproducible path

| Step | Responsible party | Output and refusal condition |
|---|---|---|
| 1 · Validate intent | Host tooling | Apply V1–V3. Emit the normalised feature selection or diagnostic. No installation or database writes. |
| 2 · Resolve inputs | Host tooling and asset owners | Apply V4. List the exact artifact for each selected capability, its transitive dependencies and the reason each is present. Fail on ambiguity, unapproved versions, unknown policy or missing provenance. |
| 3 · Check composition | Isolated builder | Load only the approved artifacts in a clean environment outside source checkouts. Submit declarations to K19a/b for V5. Compare graph, namespaces, bindings and requested rights to the selection. Refuse unexpected assets or wider access. |
| 4 · Plan the change | Assembly owner | Produce the install or transition order, mandatory checks, storage impact and recovery method. Apply V6 for existing installations. No side effects in planning. Destructive steps and changed grants need their own decisions. |
| 5 · Verify the candidate | Independent builder and reviewer | Build from the lock, install in isolation and execute the [family test plan](TESTS.md) for this milestone. For the durable proof use the dedicated PostgreSQL test server. Repeat using an independent clean build. Compare receipts. |
| 6 · Decide and retain | Coordinator | Record exactly which profiles, features and operations passed, the evidence, limitations and unresolved cases. A blocked or unrun required check leaves the claim unqualified. Release and deployment remain separate. |

### Expected result for the pilot

A and B share the same decision module, Kernel and CAL-01 artifacts. At P4.2, BACKWARD in A and OMIT in B are immutable declaration/test descriptors only, with no policy records or activation operation. At P4.3 and later, synthetic administrator setup activates those policies through the module's authorised operations. A omits the tag package on a fresh install. B installs the tag extension after its required owner. Only B has the extra field. At the persistent stage both use the same qualified database adapter. A separate FORWARD selection changes the stage-appropriate fixture setup without any change to the module. The host binds supported mechanisms and providers; it cannot choose or activate the customer's live business policy. No build accepts an unqualified artifact as a released dependency.

### Build receipt

Apply the [P1 checks](../assurance/README.md) due for this assembly. Link the applicable security review, component inventory, provenance, recovery and release decisions to the exact artifact digests in the execution record. Keep pending release decisions visible when testing a synthetic assembly.

Keep the deterministic plan separate from run-specific evidence. Compare canonical plans, artifact hashes and the resolved graph across builders. Sort unordered sets by stable ID and preserve meaningful order such as migration dependencies. Exclude timestamps of execution, temporary paths and job IDs from the reproducible portion. An intentionally changed input creates a new plan.

```text
Plan
  family and catalogue revision / member / selected feature IDs and values
  operation owners / policy IDs, versions and effective period / approved binding references
  artifact names, versions and hashes / resolver and toolchain lock / environment class
  resolved dependency graph / requested grants / schema contributions / migration order
  baseline and target / recovery plan / required case IDs / referenced acceptance evidence
Execution
  plan digest / job IDs / build hashes / observed graph and installed state
  selected, collected, passed, failed and unrun cases / independent comparison
  findings and dispositions / reviewer / verdict / date / scope and exclusions
```

## Change and recovery

For an upgrade, compare old and new receipts first. Trace changed assets to affected members and cases. Restore a representative synthetic backup, exercise the migration and replay checks, then prove readback and a new authorised write. Refuse activation if the baseline changed after planning. Use the authorised Kernel path for any live module switch. Preserve prior outcomes, retained data and pending events.

On preflight failure, leave the existing assembly untouched. If an applied migration cannot be reversed safely, stop further writes and follow the approved restore or forward-repair procedure. Verify access, data, replay and pending effects before resuming. A package downgrade alone is insufficient evidence of recovery.

For a real release, build the artifact once and promote its approved digest. Bind the authorised environment inventory separately at deployment. Do not rebuild a different binary per target or include live secrets in a receipt. Verify hosted controls and the actual minimum supported dependency versions as well as the selected version set. Keep release authorisation, tenant changes and cutover outside the build process.
