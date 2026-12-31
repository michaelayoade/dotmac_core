# Dotmac Core agent instructions

Follow the [engineering operating model](docs/engineering/README.md) and [roadmap](ROADMAP.md). Work within current programme and workspace permissions. Check scoped Knowledge and applicable canonical records before substantial work. Never expose credentials or restricted source text. Use the dedicated test server for Docker work.

- Use one coordinator and at most three active delegates across its work, including any nested tasks. Reserve independent review. Open the third slot only for distinct work. Run scheduled reports with one agent and no delegates.
- Read the owning [Kernel](docs/kernel-plan/WORK.md) or [domain](docs/domain-plan/WORK.md) queue, current branches and predecessor evidence. Preserve other writers' changes. One coordinator owns dispatch, integration and queue decisions. Pass the relevant instructions to delegates and older worktrees.
- At dispatch record scope, owner, reviewer, risk, exclusions, affected files and the next decision. Check the [five-assignment pilot](docs/engineering/PILOT.md) for each new Kernel assignment.
- Before implementing material changes, obtain and record an independent QA prediction, negative case and forbidden effects. Challenge changed expectations again. No builder self-review. Follow the [Kernel workflow](docs/kernel-plan/DELIVERY.md) or [domain acceptance guide](docs/domain-plan/ACCEPTANCE.md), including the applicable [quality and security checks](docs/assurance/README.md).
- Prove public usability through a fresh consumer. Preserve all technical gates. Findings that undermine a shared check reopen its dependent claims. Keep feedback focused and reuse unchanged evidence.
- Follow the [report instructions](docs/engineering/REPORTS.md) for read-only summaries. Agents advise and record technical results. Human approvals, releases and risk decisions remain separate. A report grants no authority.
