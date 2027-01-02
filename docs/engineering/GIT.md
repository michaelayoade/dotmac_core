# Git management and CI/CD

[Roadmap](../../ROADMAP.md) · [Current authority](DECISIONS.md#current-authority) · [Acceptance](../kernel-plan/DELIVERY.md) · [Configuration evidence](../assurance/CONFIGURATION.md) · [Learning](KNOWLEDGE.md)

The [master principles DP29–DP39](../../ROADMAP.md#integration-and-delivery) govern delivery decisions. This guide records how Core applies and verifies them. Local acceptance, hosted enforcement, release and deployment each require evidence. The coordinator records the applicable decision in the existing work item.

## Authority and scope

DEC-014 covers Core's public repository, pushes and CI. Check the applicable licence and contribution decision at the candidate revision. Licensing does not authorise release or accepting outside contributions. Check every proposed public diff, commit, PR, log and artifact for credentials, personal or customer data, restricted texts and private infrastructure details. Keep sensitive evidence in its controlled system.

Domain and Standards keep their own local checks and history. Publication of those repositories, paid services, package publication, releases and deployments require separate authority. These instructions grant no new access.

## From assignment to merge

1. **Claim the change.** Use a short-lived `work/<id>` branch from a recorded base. Check existing branches, worktrees and file owners. Assign a single writer per resource and a separate reviewer. Use a dedicated worktree where writers could overlap. Keep commits focused, reversible and traceable to the work item.
2. **Prepare the PR.** Push the reviewed scope to its branch. Use the [PR template](../../.github/pull_request_template.md). Name changed contracts, affected consumers and exclusions. Do not rewrite a shared branch without its owners' agreement. Keep main free of direct pushes, force pushes and deletions.
3. **Review independently.** A reviewer who did not implement the change checks the exact candidate, counterexample, forbidden effects, tests and changed expectations. Record reviewer, revision, findings and disposition. The coordinator verifies that evidence before merge. The sole GitHub writer cannot approve their own PR. Independent technical review is recorded in the PR or linked evidence. GitHub enforces the PR and checks, not the identity of an independent reviewer in that evidence. Reassess required platform approvals when another eligible reviewer is available.
4. **Verify integration.** Resolve conversations and bring the branch up to date with main. Record the base, PR head, tested merge revision and hosted run. Reconcile changed inputs and repeat affected review after either head or base changes. A stale review or successful run on another revision cannot clear this candidate. Merge only when all required checks succeeded, independent review covers the candidate and applicable holds are clear. Prefer a merge commit to preserve the reviewed commits and ancestry.
5. **Verify after merge.** Record the resulting main revision, its run and any difference from the tested tree. If main fails, hold affected work, identify the cause and use a reviewed fix or revert through the same protections. Preserve history. Retire branches only after their owner releases them and the evidence is recoverable.

## Keep development moving

Use focused checks for the changed behaviour while editing. Start independent review and compatible checks in parallel. Keep branch work moving while hosted checks run. Only rely on a dependency once its required guarantees are verified.

Avoid launching equivalent long suites for a branch push and its PR. Compare the revision, integration base, artifacts, dependencies, interpreter, configuration and cases before reusing proof. A changed merge candidate requires its affected checks. Cancel obsolete runs only when safe. Preserve required checks and independent reproduction.

Measure time to first failure, CI queue and review wait, duplicate runs and correction effort through the existing weekly review. Prefer partitioning a slow suite with proof of complete coverage to repeating the same slow run. Use the existing handoff. No separate approval or meeting is needed for routine Git steps.

## Required checks and change control

Use locked inputs and repository-owned commands for every supported interpreter. Pin actions by full revision and grant minimum permissions. Keep untrusted changes away from privileged execution and credentials. Run focused checks during edits. Parallelise independent checks. Reuse evidence only with matching artifacts, inputs, dependencies, interpreters, configuration and cases. A cache hit cannot replace a required run.

Review changes to workflows, runners, thresholds, locks, fixtures and expected results under [S3 and S4](../assurance/README.md#local-requirements-and-evidence). Preserve typing, coverage, architecture, installed-consumer and fault detection guarantees. Never remove tests, weaken a gate or bypass a rule to obtain a pass. Missing, empty, skipped, cancelled, timed-out or failed mandatory work blocks integration. Inspect the job results and expected inventory even when the platform allows a merge. A green CI run cannot clear a reopened acceptance claim by itself.

Keep Docker and PostgreSQL tests on the dedicated server, with restricted access, isolated synthetic data and one mutation job at a time. Hosted pure-package checks cannot establish database guarantees.

## Core enforcement and transition

On 31 December 2026, [ruleset 30955077](https://github.com/michaelayoade/dotmac_core/rules/30955077) was activated for `refs/heads/main`. The read-back showed no bypass actors, required PRs and resolved threads, no forced updates or deletion, strict up-to-date checks and GitHub Actions as the source of `check (3.12)` and `check (3.13)`. One account could push. The required GitHub approval count was zero.

Both jobs in [run 52906980099](https://github.com/michaelayoade/dotmac_core/actions/runs/52906980099) exceeded the ten-minute limit on `2098d69`. The [sequential PR run](https://github.com/michaelayoade/dotmac_core/actions/runs/52908416710) then timed out on Python 3.13 at 60 minutes. The [first parallel measurement](https://github.com/michaelayoade/dotmac_core/actions/runs/52911334536) finished in under 16 minutes and left three fault cases unverified on each interpreter. That failure still required a repair.

The combined candidate uses the partitioned workflow from `c9a03d2`. Keep its ten-minute static jobs, ten fault shards per interpreter with their 25-minute safety stop, and both final required check names. The old 60-minute timeout applied to the sequential workflow. Recheck the workflow against the approved fixture after every integration, including clean Git merges. A branch measurement cannot clear a PR.

`tools/faults.py` runs the unit tests in five parts (D-113, DEC-059). A test file is in exactly one part; one part takes what no other has, and the run is no evidence if a file is in none or in two, or if a part is empty. Each part is first run without a fault, and its quick run may take four times that, at least 30 seconds and at most 120; its second, full run may always take 120 seconds.

For each planted fault the tool first runs the parts up to the first failure: the part with the module's own tests, then the others in the order in which `PARTS` lists them, from light to heavy by what GitHub measured. The order is fixed, so that a fault has the same one on every machine. Within a part the test files that import the faulty module go first, those with its name first, found by reading their imports. A fault is noticed at the first part whose assertion fails, and no part runs after it; it is unnoticed only if every part lets it pass, and a control is clean only then. A part that runs too long or is lost (its process ends, it is interrupted or its tests are gone) is never overruled by another part: the fault isn't noticed, unless the second run of that same part asserts, which its result then says. A fault that the quick run sees as neither still gets the second, full run, of that part alone if it was lost and else of all parts, except one that ran too long: it gets no further run and doesn't count as noticed.

Recheck effective rules, the source app, the candidate's checks and any bypass before claiming protection or changing the workflow. These read-only commands use the existing GitHub CLI identity.

```sh
gh api repos/michaelayoade/dotmac_core/rules/branches/main
gh api repos/michaelayoade/dotmac_core/rulesets/30955077
gh pr view --json baseRefOid,headRefOid,mergeStateStatus,statusCheckRollup
```

For a replacement workflow, keep the runner, tests and workflow together. Prove the new check on an up-to-date PR. A final `gate` must run even on failure, require successful Python matrices and account for every expected fault exactly once per version. Challenge missing, duplicate, malformed and wrong-version artifacts and failed, skipped or cancelled jobs. Check evidence independently before switching required names. Preserve compatible contexts during transition or replace requirements in one reviewed ruleset update after the new proof succeeds. Never disable protection between versions. Recheck all open PRs after a change.

[D-029](../kernel-plan/DEFECTS.md) holds the hosted proof for merges into `main`, recorded on 31 December 2026. Prove it again after a change of the ruleset or the required checks, and qualify the process of a release before the first one. Retain settings, evidence of a blocked candidate, successful integration and the exact main run. Verify destructive rejection cases in an isolated test context without risking main.

## Release, recovery and learning

For a separately authorised release, record source and dependency revisions, immutable build digests, inventory, licence review, provenance, approval, support ownership and recovery evidence. Promote the verified bytes. Never move a release tag or replace an artifact under an existing version. Deployment requires its own authority, monitoring and rollback criteria. Rehearse migration, reconciliation, backup and restore for durable state. Reverting code alone cannot demonstrate data recovery.

Use the [implementation feedback loop](README.md#learning-from-implementation-gaps) for broken checks, repeated failures and avoidable delays. Record the failed guarantee, correction and next comparable check. Review effectiveness and waiting time in the existing weekly brief.
