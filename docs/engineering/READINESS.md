# Read-only readiness review

Use this view to prepare a coordinator decision under the [master roadmap](../../ROADMAP.md)
and [current authority](DECISIONS.md#current-authority). The [Kernel queue](../kernel-plan/WORK.md)
remains the ledger. This command writes no records and grants no assignment,
provisional work, integration, qualification or release.

```sh
python -B -m tools.readiness
python -B -m tools.readiness K17a
python -B -m tools.readiness --root ../core-register K19a
```

Run from the checkout containing `tools/readiness.py`. Without `--root`, it reads
that checkout's records. With `--root`, it reads that directory's current files,
including pending changes. The root need not be a particular branch. Confirm its
revision, status and active owners separately before making a decision.

The report uses `tools.assurance.check_sources` and `ancestors` to validate queue
structure, evidence headers, defect holds and the full dependency graph. Invalid,
missing or cyclic records fail with a nonzero status and no readiness report.
It does not run tests, inspect source imports, check Git revisions, verify a
reviewer's independence or establish that a design remains applicable.

Each row shows its recorded state and four lanes, design, contract-provisional,
integration and acceptance. None is automatically granted. Outstanding transitive
prerequisites include their current states. An Accepted row with an unresolved
ancestor is flagged for impact review. Occupied rows warn against a second worker.

The coordinator review shortlist contains only Open rows with an explicit
`design accepted` revision at the start of their state detail. Drafts, historical
acceptance links and unpinned claims do not qualify. Qualified or unrecognised
wording requires coordinator reconciliation. Include every explicitly accepted
amendment alongside the original pin. An unresolved amendment prevents
shortlisting. A later wording revision is not assumed
to be another accepted design. A shortlisted contract with missing prerequisites
needs coordinator review to scope independent provisional work after QA.
Generic upstream holds are conservative diagnostics for prior test-only
reacceptance under [formal acceptance first](../../ROADMAP.md#formal-acceptance-first).
They do not dispatch work or waive a prerequisite. The shortlist itself grants
no permission to start.

Before any start, obtain current evidence, check active ownership and record an
explicit assignment with its containment and verification conditions. Use the
[existing handoff](../kernel-plan/DELIVERY.md#evidence-template). No second ledger
or automatic queue update is introduced.
