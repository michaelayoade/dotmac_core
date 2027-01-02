# Dotmac master roadmap

**1 January 2027 · Start here for programme decisions.** The goal is to assemble a working application from independently qualified parts. A new capability must be able to use the public Kernel and domain contracts without changing either foundation. A second assembly must be able to use that same capability with different approved settings without affecting the first.

**Current direction.** Target the smallest complete independently usable set under [Deliver usable sets](#deliver-usable-sets), in the order of DEC-036. Core 0.1 and 0.2 are qualified internally. The access rows K11a and K11b and the first composition row K19a have joined, each with a full run of its own. Next are K19b and K19.1, which complete 0.3. **[Work authorised now](#work-authorised-now) says what may start and what waits;** the temporary recovery of DEC-028 has ended. P5 awaits the owner's choice of product, users and journey. Reserved decisions and dedicated test arrangements remain in force.

[Decision principles](#coordinator-decision-principles) · [Decision register](docs/engineering/DECISIONS.md) · [Kernel queue](docs/kernel-plan/WORK.md) · [Domain queue](docs/domain-plan/WORK.md#the-next-four) · [Domain coverage](docs/domain-plan/COVERAGE.md) · [Capability proof](docs/capability-plan/README.md) · [Defect register](docs/kernel-plan/DEFECTS.md)

## One destination, five programmes

| Programme | Owns | Evidence needed to move on |
|---|---|---|
| P1 · Standards, engineering and continuous learning | Source authority, permitted use, traceability, check integrity, independent review and reusable knowledge | Each claim has an applicable source or authorised choice, an owner, reproducible checks and review evidence. Continuous across all programmes. |
| P2 · Kernel | Generic typed records, relationships, access, transactions and composition | K19b proves assembly in memory. K19e qualifies the complete headless Kernel against independently built synthetic modules and PostgreSQL. |
| P3 · Domain libraries | Pure typed operations and their explicit policy options, independent of either Kernel | A separate qualification decision for each installed library, or a reviewed decision that no library is warranted. |
| P4 · Reusable capabilities | One module owns each business fact and operation. It combines policy, records, authority and effects. | The same installed module works in two isolated assemblies and survives denial, retry, failure, upgrade and restore. |
| P5 · Applications and interfaces | A selected journey, module selection, configuration, presentation and external delivery | The journey works headlessly first. Every shipped entry point preserves the operation's decisions and effects. Release and cutover require separate evidence. |

```text
P1 governs each decision and verification step
         ┌─ P2  Kernel + separate PostgreSQL adapter ─┐
         │                                            ├─ P4 capability ─ P5 assembly ─ optional callers
         └─ P3  independently installed libraries ────┘
```

P2 and P3 have no import or delivery dependency on each other. P4 consumes their public interfaces. P5 calls P4. A domain rule never moves into the Kernel just because several products need it. PostgreSQL, SQLAlchemy and Alembic belong in the adapter. Keep web frameworks out of installation, migrations, operation, upgrades and recovery.

## Product line engineering across P1–P5

Use the [product line reference architecture](docs/product-line/README.md) to turn qualified assets into repeatable assemblies. First describe the common outcome and the supported differences. Two applications can share a platform without belonging to one product family. This design runs alongside the existing queues. Kernel work never depends on a proposed product.

| When | Decision | Evidence |
|---|---|---|
| P1 and P3 | [Catalogue capabilities and features](docs/product-line/FEATURES.md). Give each business fact one owner and trace choices to approved contracts. | A shared outcome, a material variation, its scope and a counterexample. No old product supplies a business rule. |
| K19 design | [Model variability](docs/product-line/VARIABILITY.md). Decide what is mandatory, optional, alternative, required or excluded. | Explicit valid selections and rejection cases. Host tooling translates intent. K19 remains the authority for generic assembly. |
| P4 | [Plan production](docs/product-line/PRODUCTION.md) from versioned inputs. | An independent builder can resolve the same artifacts and reproduce the plan. Exercise each step only when its P4 prerequisites hold. |
| Before P5 | [Verify the family](docs/product-line/TESTS.md). Separate common evidence from configuration, interaction and journey tests. | Six proposed CAL-01 fixture configurations, deliberate refusals and isolation checks. Passing a fixture cannot qualify a product. |
| P5 | Confirm the real product family, users, journeys, choices and constraints. | Each supported release profile has its own receipt and integrated results. Changes trace to affected members and tests. |

The design uses public SPLE guidance. No ISO conformity claim, compiler implementation, application assignment or deployment follows from it.

## Module design and thin adapters

Use **SPLE for product and asset composition**, and **Ports and Adapters for capability/module internals**. Follow the [module design and acceptance framework](docs/engineering/MODULE-DESIGN.md) at dispatch and review, and the [production lifecycle contract](docs/product-line/LIFECYCLE.md) for host and operator transitions. Define typed operations, outcomes/faults, invariants, customer settings, consumed contracts and effects before adapters. A module owns its business decisions; web, API, mobile, CLI, worker and import adapters translate input/context, call the same operation and map the result. Mobile/API wire contracts have explicit supported client/server versions and compatibility evidence; clients never establish identity, tenant or authority. Offline sync and conflict handling are optional scoped capabilities, not implied by a mobile client.

The capability owns ports for genuine external or replaceable effects; concrete adapters implement them and the host composition root binds them. Dependencies point inward. Pure domain code and Kernel import no delivery or vendor packages. Keep optional third-party integrations separately installable and public contracts Dotmac-owned under the library decision gates. Incoming/delivery handlers carry no duplicate business rules or direct writes; module logic remains with its owner. Database adapters write only declared changes and durable intent/outbox entries within the operation’s transaction. Remote provider adapters perform external I/O only after commit, through the declared worker/publication contract with stable event/idempotency identity, bounded retry and reconciliation of uncertain outcomes. Preserve the operation’s error and recovery semantics ([T04/T06](docs/kernel-plan/TESTS.md)). Do not introduce a port for every function.

At the applicable stage, require headless public-consumer proof, capability and negative cases, adapter mapping/fault preservation, assembly/configuration isolation, and import/dependency-direction evidence. Reuse matching qualified evidence and test changed boundaries while preserving integrated qualification. Apply these rules to new work and material changes within current authority; the checklist alone neither reopens accepted work nor expands the queues.

## Interface assets and browser proof

Applies when existing UI is assessed or extracted, and to each authorised P5 caller. [DEC-071](docs/engineering/DECISIONS.md) records it. It opens no screen work, product or caller by itself.

**Reuse the presentation and the interaction pattern; each capability keeps its meaning and its authority.** What is extracted are primitives and patterns: buttons, forms, tables, notices, empty and error states, navigation. No generic component holds a product's rules (CP03, CP04).

| Who | Supplies |
|---|---|
| Shared component | Appearance, keyboard behaviour, disabled and loading states, accessibility. It knows no record, right, amount or domain lifecycle state, such as approved or overdue. It may render a presentation state that the screen passes to it: loading, disabled, empty, failed, refused or selected. "No right" reaches it as disabled or refused, with the words to show. |
| Capability or screen | The label, the action, and what the operation said is allowed or refused. |
| Operation behind it | The decision. It authorises and performs, whatever the page showed. |

A shared "Approve" button doesn't decide what approval means and grants no right. Challenge each extraction with two capabilities that use it for different things: if the component has to change or to know which one it serves, a rule has leaked into it. Each extracted unit has a clear contract and its own browser checks; products compose it where it fits.

**The order is fixed within each component.** Take an existing component, show it in the gallery, test its real browser states, then connect it to the application flow through the public operation. Each step is finished before the next one of that component starts; a step that waits only for a person is recorded as open and doesn't stop other work (DP33). Independent components go through these steps side by side when their contracts and owners are separate and no two of them change the same files (DP14, DP30, DP33).

| Practice | Rule | What counts as proof |
|---|---|---|
| Design process | Follow the [five steps](#design-with-the-people-who-use-it) below. | The record of each step. Evaluation by real people counts only when it took place. |
| Component gallery | A small gallery shows each extracted component in each of its states, with synthetic data only: empty, filled, refused, no right, loading, failed, long text and narrow screen where they apply. Extend an existing gallery before making another (DP06). | A reviewer can open each state in a browser without the application, a database or an account. |
| Browser behaviour | Test what only a browser shows: forms, navigation, partial updates, page scripts, keyboard use and responsive layouts. Reuse the existing browser scripts and gallery; build no parallel browser framework. Where nothing exists to reuse, use [Playwright](https://playwright.dev/python/docs/intro?fw-lang=python) from the test runner that is already there. Start in one engine, then cover Chromium, Firefox and WebKit for what a product supports. Keep the tests of HTTP answers and HTML; neither replaces the other. This is for web screens. Where a native mobile interface is chosen, its own assignment names the simulators and real devices, the system versions and the platform's accessibility checks; a browser run proves nothing about it. | An assertion in a real browser on the exact candidate. In the CI job that owns these checks a working browser is itself a required check: without one the job fails. Anywhere else a skipped run is reported as **unverified**, never as passed (DP34). |
| Accessibility | The target is [WCAG 2.2](https://www.w3.org/TR/WCAG22/) level AA. Run automated checks, for example with axe-core, on each gallery state. Keep a review by a person with the keyboard and with assistive technology. | Both. A tool alone can't decide whether a page is accessible ([W3C](https://www.w3.org/WAI/test-evaluate/)). |
| Visual comparison | Compare [screenshots](https://playwright.dev/docs/test-snapshots) only where a visual fault would matter. Pin browser, fonts and rendering environment. | A reviewed difference. A new reference picture is a changed expectation and gets an independent look. |

#### Design with the people who use it

This method is ours. It is informed by [ISO 9241-210](https://www.iso.org/standard/9241-210?browse=ics) on human-centred design, whose 2019 edition ISO lists as current. Agents follow the steps here and don't need the standard. **Claim no conformity with it or with a clause of it,** unless somebody with authorised access has checked the requirements concerned and that check is recorded.

| Step | Do | Record in the assignment |
|---|---|---|
| 1. Users, context and task | Name the intended users, where and with what device they work, what they know, what gets in their way, and the one task in their words. | Each statement as observed, told by a user, or assumed. An assumption names how it can be checked. |
| 2. Success | Set the criteria before the prototype: the task is completed, errors and recovery, help needed, time where it matters, and accessibility (WCAG 2.2 AA, keyboard, assistive technology). | A measurable target for each, who proposed it and who decided it, by the roles below. A target isn't moved after the result is known (DP13). |
| 3. Prototype | Make the smallest thing that can answer the open question: a sketch, a gallery state or a screen with synthetic data. Reuse existing components and patterns first. | What it is meant to find out, and what it leaves out. |
| 4. Evaluate | Hold it against every criterion of step 2: automated checks, the browser, an independent reviewer, and real people when they are available. | For each criterion met, not met or open, and by whom or what. **Where no real person took part, write: "user evaluation: open".** An agent playing a user gives hypotheses and is named as such. |
| 5. Iterate | Repair what the evaluation found, the cause first, and evaluate the affected criteria again. Stop when they are met or the owner accepts a named gap. An accepted gap stays named as not met: it waives no mandatory guarantee and never counts as WCAG AA. | What changed and why, the new result, and what stays open. |

**Who decides the targets of step 2.** The designer of the assignment proposes them. QA checks, before the prototype, that each can be measured and would show a failure. For a shared component the coordinator decides, as [executive delegate](docs/engineering/README.md#executive-delegate). For a product's journey the owner decides, or the person whom the owner names as that product's product and design lead; until one is named it is the owner. The choice of product, users and journey, and accepting a target that wasn't met, stay with the owner. No target goes below a mandatory guarantee or below WCAG 2.2 AA.

**Who decides what the evaluation shows.** The same person who decides the targets decides whether the claim "people can use this" is met or stays open. They need the record of a session with intended users: who took part by kind, which task, and the result against each target. Without that record it stays open, and no role can close it. The independent reviewer checks that the claim says no more than the record.

Scale the record to the risk (DP18): a few lines for one button, more for a journey with money, rights or people who can't ask for help. Open user evaluation doesn't hold a component whose own contract is proven. It does hold the claim that people can use it, and it stands in the release decision at P5.4. The same goes for the review by a person with the keyboard and assistive technology: without it, write "WCAG 2.2 AA: open", whatever the automated checks say. An agent can't be that person.

#### Asset catalogue

**Common components are ready before a journey needs them.** Existing applications and the shared package are inventoried, what is genuinely reusable is extracted into one tested catalogue, and the journey map then shows which qualified assets it uses and which gaps remain. The map is no reason to wait with common components.

- **Ahead of demand:** common foundations and patterns: design foundation, forms, browse and search, record display, actions, feedback and recovery, navigation regions.
- **Reuse and qualify only:** the generic presentation of specialised assets that already exist, such as charts, maps, report and document previews and calendars. Provider, business and geographic behaviour stays with its capability. A widget or chart type that nobody has isn't invented in advance.

| Asset family | Usual home |
|---|---|
| Design foundation: tokens, type, colour, spacing, icons, themes, brand, responsive layout | Shared package |
| Application shell and navigation | Web facet and product composition |
| Forms and data entry, attachments, repeatable rows | Shared controls; meaning and validation with the capability |
| Browse and search: lists, tables, filters, paging, saved views, bulk selection | Shared patterns; screens with the capability |
| Record and relationship display | Shared presentation; meanings and data with the capability |
| Actions and workflow: buttons, menus, confirmations, dialogs, steps | Shared interaction; available actions and decisions with the capability |
| Feedback and recovery: loading, empty, denied, error, changed, partial, retry, background job | Shared states; the outcome comes from the capability |
| Dashboards and analytics, with an accessible form of the data | Shared primitives; each product composes its own |
| Reports and documents | Presentation shared; meaning and output with the capability |
| Maps and geospatial | Shared frame; provider and geographic behaviour with the capability |
| Scheduling and planning | Shared patterns where useful; rules with the capability |
| Collaboration and communication | Generic presentation; meaning and delivery with the capability or the integrator |
| Administration and setup | Capability and host screens from shared controls; see [app administration and integrator](#app-administration-and-integrator) |

A family is a checklist for the inventory, not an order to fill it. Each catalogued asset records: its contract, states and variants, owner and destination, source and version, gallery entry, browser evidence, readiness, and the journeys that use it, if any. For each, also: accessibility, responsive behaviour, language and format, privacy, performance, and whether user evaluation is open. A component only renders the action or the outcome that it receives.

#### Journey-to-screen map

**Every UI journey has one map, made after steps 1 and 2 and before its first screen is built.** It continues P5.1's map of steps to capabilities and shows how the task becomes pages, actions and reusable pieces. A component extracted by itself needs no map; the journey that uses it does. One row per step:

| Journey step | Page or screen | Operation | Visible states | Components | Browser checks |
|---|---|---|---|---|---|
| What the person wants to get done here | The screen, and why this step needs one: new, or the same as the step before | The public operation that reads or decides, or a named gap | Allowed, refused, failed and recovered, each with what the person sees and can do next | Each one marked shared, capability-owned or product composition, with its readiness | The check that proves the row, or "unverified" |

Below the table stands the order of the screens and their number. **The number follows from the task;** it's no target in itself. A screen without a step goes, and so does a step without an operation or a named gap.

**Readiness of each component,** so that it's known before building whether the needed parts are there:

| Readiness | It means | The map names |
|---|---|---|
| Qualified and reusable | Its contract, gallery states, browser checks and automated accessibility checks passed on the version this journey installs | The evidence for each, with version and date, and the accessibility claim: **WCAG 2.2 AA: shown**, with the record of the review by a person, or **WCAG 2.2 AA: open** |
| Exists, needs assessment | It's there, but its contract or evidence is missing, older than the version, or unverified | Who assesses it, and what would settle it |
| Needs extraction or adaptation | It works in one place, or knows something that belongs to a capability | The source, what has to change, owner and next step |
| New gap | Nothing usable exists | Owner, next step, and which steps of the journey wait for it |

A component is never qualified because it's in use. "WCAG 2.2 AA: open" doesn't keep a component from being reused; it goes along with it into every screen and journey that uses it, and stands in the release decision. The readiness is renewed when a component or its version changes.

**A missing component blocks what needs it.** Naming the gap in the map doesn't lift that:

- **Prototype:** allowed with synthetic data, to answer an open question or to try the parts that don't need the missing component. It's marked as a prototype, and it's neither the screen nor proof of it.
- **Build:** a screen is built once every component it requires is qualified. Other screens and components go on meanwhile (DP33). Leaving the component out is allowed only when the task truly doesn't need it; then the map changes first, and the step, its operation and its outcomes are still whole.
- **Accept:** a screen is accepted with all its required components, and a journey with all its screens. Nothing is accepted "except for" a missing part.

**The whole journey runs in a browser once its screens are composed:** from arriving to knowing that it counted, and through at least one refusal, one failure and one recovery, on the composed product with its installed versions. Checks of single components and screens don't replace it, and it doesn't replace them.

The same record answers these points, each with a check or "not applicable, because …":

- **Navigation and continuity:** back and forward, a deep link opened fresh or without the right, cancel, unsaved work, an old page, and sending twice.
- **Language and format:** dates, numbers and currencies come formatted for the chosen language and place, never by the component; long translated labels fit; right-to-left works where a product supports it. Which ones it supports is set at P5.
- **Speed:** a measurable target where waiting or a large list matters: what is measured, with how many rows, on which device and connection, and the limit. Without such a need, say so.
- **Source and destination:** for each asset taken from an existing application, where it comes from (file and commit), where it goes (shared package, capability UI, product composition, or it stays), what comes along and what is left behind.

Permission and refusal come from the capability. The browser test shows that the page passes them on: a hidden control that is called anyway is still refused, and a refusal never looks like success. Assess existing browser tests and galleries as assets first. Playwright and axe-core are tools of development, never part of Core or of an installed package; they pass the [two library gates](#existing-asset-and-evidence-assessment), with pinned versions, checked licences and an update owner.

## Caller composability

An API, a command line, a mobile or web application, a worker, an import, an export and an AI assistant are callers of the same operations. They follow [module design and thin adapters](#module-design-and-thin-adapters); web screens also follow [interface assets and browser proof](#interface-assets-and-browser-proof). [DEC-072](docs/engineering/DECISIONS.md) records this section. It opens no product or caller by itself.

**Every caller: one operation, one outcome.** For the same identity, input and starting state, each shipped entry point gives the same business outcome, refusal code, stored facts, audit entry and events. One shared table of cases proves it: written once for the operation, run through every caller that ships, with at least one allowed, one refused, one stale, one repeated and one failed case. What a caller adds is only its own: how it reads the input, shows the result, fails and recovers. It decides nothing and writes nothing by itself (CP03, CP04).

| Profile | Contract | Reusable assets | Evidence of its own |
|---|---|---|---|
| **API** | Request and response with types; one error form with a stable code; authentication and tenant context; paging and sorting; idempotency key for each write that may be repeated; version, compatibility and deprecation | Error mapping, paging, authentication context, idempotency, rate limits, contract document and its check | Unknown and missing fields, wrong types, size limits, a lost answer then the same key, expired identity, a cursor after a change; an old supported client against the new server; the published document equals what runs |
| **Command line** | Commands, options and defaults; output for people and a stable form for machines; exit codes by kind of outcome; what may safely be run again; configuration and its order; where secrets come from | Output and exit code mapping, configuration reading, secret input, confirmation, progress | Output to a file or pipe, interrupted halfway, run twice, missing configuration, no terminal for a question; no secret in arguments, output, log or history; every exit code is reached |
| **Mobile** | Supported systems and devices; server versions it works with; session and its end; which data stays on the device and how it's protected; update, minimum version and retirement | Navigation, forms, lists, actions, feedback and recovery; secure storage, session, version check | On named simulators and real devices: lost connection while sending, killed and resumed, clock and language changed, lost device and sign-out, old version refused with words, upgrade with local data; the platform's own accessibility checks and a review by a person |
| **Import** | File types, columns and their version; the operation each row calls; whole file or row by row, stated beforehand; who may import what; preview; how a row is recognised when the file comes again | Reading and limits, column mapping, preview, error report per row, progress and resume | The preview equals the result; the same file twice; a broken, huge or wrongly encoded file; a stop halfway and resuming; one refused row among good ones; a row that refers to another tenant or to nothing; rights taken away during the run |
| **Export** | What is exported under which right; fields, formats, language and time zone; the moment the data is of; size limits; how long the file is kept | Writing formats, safe cells, generation status, download under the same right, expiry | Only what this person may see, hidden fields and counts included; a cell that would run as a formula; a very large set; data changing during the run; download after the right is gone; the file opens and reads back equal |
| **AI** | Which operations it may use, each with its typed input; on whose behalf it acts, and with no more rights; what needs a person's confirmation; what data may reach which provider; limits on cost and repetition; what is kept | Tool descriptions made from the operation's contract, confirmation, redaction, limits, trace of each call | Text in a record or document that gives it orders; an operation it has no right to; a made-up record or value; the same call twice; provider away or slow; a confirmation that differs from what is then done; the application works with AI off |

**What governs each caller:**

| Caller | Governed by |
|---|---|
| Web | This section's shared rule and [interface assets and browser proof](#interface-assets-and-browser-proof) |
| API, command line, mobile, import, export, AI | This section: the shared rule and the profile above |
| Worker and schedule | The shared rule here. Claiming, retry, drain, readiness and monitoring: [production lifecycle](docs/product-line/LIFECYCLE.md). Delivery after commit and repeated events: [module design](docs/engineering/MODULE-DESIGN.md) and the [capability contract](docs/capability-plan/CONTRACT.md). No profile of its own |
| Incoming webhook | The API profile, with the sender's proof of identity and the event's own ID as idempotency key. Its journey is in [app administration and integrator](#journeys-and-acceptance-evidence-1) |
| A new kind of caller | None until its profile is written here |

A profile applies when its caller is in scope. It orders nobody to build that caller.

Rules for all of them:

- **Names and codes are shared, words are not.** An outcome has one code everywhere. Each caller chooses its words, its status number and its exit code from one table.
- **Compatibility is stated and tested.** Each contract has a version, says what may change within it, and how long an old one is supported. A removed or narrowed part is a new version, announced first.
- **The work offline is optional** and has its own scope, conflict rules and evidence. Without it, a mobile application says that it's offline and sends nothing later by itself.
- **Automation has no more rights than a person:** it carries its own identity and is refused the same way.
- **Readiness, source, owner and destination** are recorded as in the [asset catalogue](#asset-catalogue). For these callers "qualified and reusable" means: the contract is written, the shared case table passes, and the evidence of its profile passed on the named version. Mobile also shows its accessibility claim as shown or open.
- **The generic part is shared, the meaning stays with its capability.** Which package a shared part belongs to is decided at its extraction; a part for one caller never makes the others install it.

**Common assets are qualified ahead of a journey,** as in the [asset catalogue](#asset-catalogue): the generic pieces that exist and that more than one consumer needs, such as the error form, paging, exit codes, secure storage or a preview. Each one has an owner, its source and version, a written contract, the proof of its profile, a readiness and the consumers it serves. **Nothing is made on speculation:** a piece without two consumers, existing or assigned, is recorded in the inventory and stays where it is until a second one needs it. A piece that stands on an unfinished operation waits with it; one that needs no operation doesn't.

**What may start now** (lines 3 to 5 of [work authorised now](#work-authorised-now)): the inventory of existing pieces, the contracts above, and qualifying the common assets that need no unfinished operation. **What waits:** an adapter that needs an operation which isn't public and qualified yet waits for that contract (P4, P5.3). It builds no rule, query or write of its own meanwhile.

## Identity, accounts and sessions

How a person gets into an application, stays in, and gets out again. It stands beside [app administration and integrator](#app-administration-and-integrator) and builds on the [access contract](docs/K11.0-access.md), which leaves passwords, sign-in pages, tokens and second factors to the host. [DEC-074](docs/engineering/DECISIONS.md) records this section. It opens no product, screen or provider by itself.

### Who owns what

| Part | Owner | Boundary |
|---|---|---|
| **Proof of identity:** password, passkey, second factor, recovery | The host, or the identity provider it chose | It proves who somebody is. It grants no right and no tenant |
| **Account:** invited, active, disabled, and which identities belong to it | The application, through authorised operations on the Kernel's subjects and identities | An unknown person isn't made on the way in. Accounts are never joined because an e-mail address is the same |
| **Session:** issue, renewal, end, list of devices | The application, whatever provider proved the identity | It says who is calling and until when. Rights aren't stored in it |
| **Tenant membership, grants, delegation** | The Kernel's access path (K12a, K13a–c) | Judged at each operation, never at sign-in alone |
| **Profile, contact data, preferences** | Identity or contact data; each capability for its own preferences | An address isn't proof of identity, and it counts as verified only after its own check |
| **Connection to an identity provider, and sending codes and invitations** | The integrator: connection, credential reference, check, delivery | The host's verifier judges the evidence; the integrator never does |

Kernel stays free of passwords, tokens, cookies and pages.

### Ending access: five different things

None of them happens silently as a side effect of another.

| Action | What ends | What stays |
|---|---|---|
| **Log out** | This session of this application | Other devices, other applications, the session at the identity provider |
| **Sign out everywhere** | All sessions of this person in this application, this one and remembered devices included. "End all others" is a second choice with its own name. An ability of its own, which says what it covers | The account and its rights; other applications, unless it says otherwise |
| **Remove access:** a grant or membership | That right or tenant, at the next operation, in open sessions and for waiting work | The session, and access elsewhere |
| **Withdraw an identity** from an account | The sessions that came from that identity. With the last one, delegated work stops too | The account, and sessions from its other identities. Keys that were made for a service stay, and are shown, so that somebody decides about them |
| **Disable an account** | Every session of it in this application, and its waiting and delegated work, and every key that acts as this person | Its records and history. If the identity itself is disabled at the provider, the provider's sessions are ended too, and the action is complete only when the provider has confirmed that |

### Journeys and acceptance evidence

Each gets its [map](#journey-to-screen-map) before its first screen and works without a screen first. Where a second caller ships, the [shared case table](#caller-composability) covers it.

| Journey | It's accepted when | It waits for |
|---|---|---|
| **Invite and activate** | An invitation works once, for a limited time, and gives no more than the inviter may give. **A link alone doesn't show who holds it:** accepting also needs something only the person meant has, such as a code sent to the invited address, or given by the administrator in person when there's no mail connection. Without it a forwarded link is refused, like a used, expired or withdrawn one. Two acceptances at once make one account | K13c; open need N2, N3 |
| **Profile and verified contact** | A new address counts only after its own check, and the old one is told. Until then the old one stays in use. Changing an address changes no identity, right or account | K14c |
| **Sign in** | Wrong name, wrong password and disabled account look the same from outside. Repeated attempts are slowed without letting a stranger lock somebody out. A session gets a new identifier at sign-in. An answer from the provider that is forged, old, repeated or meant for another application is refused | K11a; a verifier; K12c with stored access data |
| **Recover an account** | The answer never shows whether an account exists. The way back works once and briefly, doesn't skip the second factor, tells the person, and ends the old sessions. Losing everything goes through an authorised person with a reason and an audit entry | K13c; K12d for the last administrator; open need N3, N4 |
| **Second factor:** enrol, use, recover, remove | Enrolment counts only after one successful use. A used code doesn't work again. Recovery codes are shown once. Removal or replacement needs fresh proof and is reported to the person. Whoever helps somebody else can't sign in as them by it | K13c for helping others |
| **Policy for the second factor** | The customer's administrator sets who must use one and for which actions, above a minimum that no setting can lower. Which minimum and which factors is settled in the design, after the two sources below. Whoever has none yet is led to enrolment and gets nothing else meanwhile | K13c; the setting's own operation; open need N1 |
| **Session and its end** | It ends after idle time and after a maximum. Renewal replaces the old one, and use of a replaced one ends the chain. Expiry in the middle of a form loses no text and sends nothing twice. Each row of the table above is shown with two devices and two tenants | K11a, K11b for idle time, maximum, renewal and the form; K12a, K12c, K13c and K16b for the rest |
| **Devices and sessions** | The person sees their own sessions, recognises this one, and ends one or all others. An administrator with the right may end them, and it's audited. A device that was offline is refused, and clears its protected data at its next contact | K13c; open need N4 |
| **Disable and remove access** | Work in progress, waiting work and delegations are refused from that moment. The last administrator can't be disabled. A provider that doesn't answer leaves the action visibly incomplete, and it's repeated, never shown as done | K13c, K16b, K18b, K18c; an adapter |

For all of them: no password, code, token or recovery secret in a log, address, audit entry, export or error; every security change is audited with who, for whom and what; and the screens work by keyboard, with a password manager and with a screen reader.

**Needs that no Kernel row offers yet,** found by the inventory. They were examined before the access rows join `main` ([DEC-075](docs/engineering/DECISIONS.md)): none changes K11a or K11b, each goes to a later row, and none is a reason to work around the Kernel:

| Need | For | Goes to |
|---|---|---|
| **N1** An operation can ask how strongly and how recently somebody proved who they are | Fresh proof before a sensitive act; the second factor for certain actions | K16a; asked again by K14a, K16b, K16c |
| **N2** An administrator who isn't super administrator can invite a new person, within their own rights, and can't attach an identity to an existing one that way | Invite | K13c, after a review for access rights |
| **N3** Somebody who holds only a link and its code acts for exactly that one account | Activate, recover | K16a and K13c, after the same review |
| **N4** A person ends their own sessions, one or all, and a sign-in at the same moment doesn't slip through | Devices, recovery | K13c, after the same review |

Before the design, check the current text of NIST SP 800-63B and the OWASP ASVS, and record which requirements apply. They inform it; the roadmap claims no conformity with them. The design of this area gets the review for access rights before any code.

### Other surfaces of the application

Inventoried beside these, each with its own owner. They reuse the shell and shared components. They don't become one common settings module:

| Surface | Owner |
|---|---|
| First steps of a new organisation or person | Product composition; each step is an operation of its capability |
| Personal preferences: language, time zone, display, density | Contact or profile data. They change how something is shown, never a decision |
| Notifications and activity | The capability says what happened and to whom it matters; the integrator delivers outside; one shared list shows only what this person may see now |
| Notification choices | The person, within what the capability marks as compulsory |
| Help and support | Product composition, with words per product |

**What may start now** (lines 3 to 5 of [work authorised now](#work-authorised-now)): the inventory of existing pieces, the journey maps and contracts, and the generic screen parts through the [asset catalogue](#asset-catalogue). **What waits:** everything that needs an operation named in the last column.

## App administration and integrator

Three composable areas that every product needs, each with its own boundary. They follow [module design](#module-design-and-thin-adapters), [caller composability](#caller-composability) and [interface assets and browser proof](#interface-assets-and-browser-proof). [DEC-073](docs/engineering/DECISIONS.md) records this section. It opens no product, screen or connector by itself.

| Area | Shared responsibility | Boundary |
|---|---|---|
| **App administration** | Application shell, organisation and workspace context, module catalogue and selection, users ([their accounts and sessions](#identity-accounts-and-sessions)), grants, shared settings, audit, setup journeys | Host and Kernel contracts supply which modules are available and who has authority. A screen can't grant a right or activate a module by itself |
| **Configuration** | Clear screens and a contract for each kind of setting | Three kinds, kept apart (below). Capability operations own business settings. There is no catch-all "Settings" module |
| **Integrator** | Part of every application: the one way it connects with external systems, outgoing and incoming. Connections to providers: credentials by protected reference, connection check, webhook setup, channel configuration, delivery status, retry and reconciliation | Each provider adapter stays optional. The capability owns the business meaning, when to send and what the message says. The integrator supplies and manages the external channel. No other module connects with a third party or provider by itself. Host infrastructure is something else ([below](#provider-connection-or-host-infrastructure)) |

### Three kinds of configuration

| Kind | Examples | Owner, and who changes it | Rule |
|---|---|---|---|
| **Technical host configuration** | Installed modules and versions, storage, addresses, limits of the installation | The host; its operator, through the [production lifecycle](docs/product-line/LIFECYCLE.md) | An administration screen may show it. It never changes it |
| **Provider connection** | Which provider, account, sender, webhook, the reference to its credential | The integrator; an administrator with the right for it | The value of a credential is entered or replaced, never shown again, and appears in no log, audit entry, export or receipt |
| **Business policy** | Rates, deadlines, limits, who must approve, whether a notice is sent | The capability; the customer's administrator, through its operations ([settings](docs/domain-plan/SETTINGS.md)) | Scoped, dated and versioned (CP01, CP08) |

A shared settings screen may bring these together for the person. Each part is still read and written by its owner's operation, and says who owns it. A setting without a named owner isn't added.

### One engine, composed into every application

"The integrator" in this roadmap means the shared engine as it's composed into an application. There are three parts ([DEC-077](docs/engineering/DECISIONS.md)):

| Part | It is | It has | It never has |
|---|---|---|---|
| **Engine** | One reusable module with one version line, built once. Every application installs the same one | Connections and their revisions, credential references, channel contracts, incoming and outgoing messages, repeats, retry, health, reconciliation, audit | A provider's name or format; a business rule; a second copy in an application |
| **The application's part** | Composition and nothing more: it picks the adapters, binds capabilities to channels and gives the engine its storage and worker | Its own connections, credentials, messages and history, which no other application sees | Code of its own for retry, storage or checking a sender |
| **Provider adapter** | A package of its own for each provider, optional and separately released | How the provider signs in, its format, its calls, its errors | The database, a capability, another adapter, or Kernel's insides |

There is no central integrator that applications share. Calls to outside run in the application's worker, never while a person waits for a page. One provider account belongs to one application. Running the engine as a separate process is a choice at deployment, with the same engine and the same contract.

**Qualifying an adapter isn't wiring a journey.** An adapter translates between the connector contract and its provider. It needs no Kernel operation, so it doesn't wait for one. The order:

1. The connector contract, written and reviewed. Then the made-up provider with the test set that every adapter has to pass.
2. From there side by side: **the engine,** step by step as its Kernel rows are qualified; and **each adapter with a known consumer,** against the contract, the test set and its provider's own test environment.
   The engine keeps deliveries as records that move from state to state, so its first step takes K14a, K14b and K15b beside K18c. K16b's paper answers whether a module's own operation can do with less.
3. Only the **composition** of an adapter into an application's operations, and the acceptance of a journey, wait for the engine and the Kernel rows of that journey.

| First lanes | Adapters | Shown against |
|---|---|---|
| **Network** | RADIUS (FreeRADIUS); routers (MikroTik RouterOS); radio controller (UISP) | A server, a router and a controller of our own, set up for the test, with made-up subscribers and devices |
| **Payment** | Paystack; Remita | The provider's test environment: requests, verification, callbacks, duplicates, timeouts and answers that leave it uncertain |
| **Messages** | Nextcloud Talk; WhatsApp; Facebook and Instagram | A Nextcloud of our own; the provider's test app, number and page, with our own testers as recipients |

What to provision or charge, who approves it, how it's booked and who owns the record stay with the capability; an adapter reports what the provider said, and never turns "no answer" into "failed". The existing adapters, engine and test setups of the earlier platform are assessed as assets first (DP06); applications that run stay untouched. An adapter without a known consumer waits for one. An adapter that hasn't run against its provider's test environment says "provider: unverified".

### Provider connection or host infrastructure

| | Provider connection | Host infrastructure |
|---|---|---|
| **What it is** | A third party with an account, an interface and a will of its own: mail or message service, bank, payment service, identity provider, device platform, another application | What the installation itself runs on and keeps its own data in: database, queue, file storage, cache, clock, logs and monitoring, the secret store |
| **Owner** | The integrator, with one adapter per provider | The host. Its adapters keep their [existing boundary](docs/engineering/MODULE-DESIGN.md) and are bound at assembly |
| **Who manages it** | An administrator with the right for it, per tenant where the product allows | The operator, for the installation |

Who runs it doesn't decide: rented file storage that only holds the application's own files is infrastructure. The same service is a provider connection when files are exchanged there with somebody else. In doubt, ask: does another party act on it or learn something from it as part of the business? Then it goes through the integrator.

### Where each part of sending belongs

| Part | Belongs to |
|---|---|
| An e-mail address or phone number as somebody's identity or contact detail, and consent to use it | Identity or contact data |
| Trigger, recipient, template and content, such as an invoice or a service notice | The capability that owns the task |
| Sending through a provider, attempts, delivery status, bounces | The integrator |
| What an outcome means, such as "invoice sent" or "customer warned" | The capability, from the status that the integrator reports |

The capability asks for a channel through a small contract of its own and knows no provider. The integrator knows no invoice, ticket or notice. Nothing is sent before the business change is committed.

### Journeys and acceptance evidence

Each journey gets its [map](#journey-to-screen-map) before its first screen, and works without a screen first.

| Journey | It's accepted when | It waits for |
|---|---|---|
| **Install or enable a module** | Absent, installed and enabled are shown as three different things. Installing is the operator's step; enabling and disabling go through the authorised operation, by whoever holds the right to it. A missing requirement is refused with its name, and nothing is half enabled. After disabling, its operations are gone for every caller, while records and pending work survive and return | K19a–c |
| **Configure and verify a connection** | A connection is a draft until its check passes. The check has no business effect and says what it did prove: reachable, signed in, allowed to send. A wrong credential, a wrong account and an unreachable provider give different answers. A test message goes only to an address the administrator names. A connection can't be switched on without a passed check | K16d, K14a, K14b, K15b, K18c; an adapter |
| **Grant and revoke access** | The person sees what the grant allows before giving it. Nobody gives more than they hold, or gives themselves more. Revoking works at the next operation, for every caller, in open sessions and for work that is waiting. The last administrator can't be removed | K13c; K12d for recovery |
| **Handle a failed delivery** | Pending, sent, failed and **unknown** are kept apart. Retry is bounded and uses the same identity. Unknown is settled with the provider before anything is sent again. Someone with the right sees what failed, why, and what can be done; the business record was never lost or changed by it | K14a, K14b, K15b, K18c; an adapter |
| **Receive an inbound event or webhook** | The sender is verified on the unchanged message before anything is read from it. If that can only happen later, the message waits apart and unread, limited in number, size and age, and its time is judged at its arrival. **What the provider can't prove is made up for:** without a signed time, the event's ID is kept and the state is asked from the provider when it matters; without a signature over the message, it's only a hint to go and ask. Forged, altered, too old and too large ones are refused, and the refusal tells a stranger nothing. **The tenant comes from the connection it arrived on, never from the message.** It's stored before it's acknowledged. The same event twice, also at once or after a restart, has one effect; an older event after a newer one undoes nothing. It's then handed to the owning capability's operation, as a service with its own small rights, and that operation decides. An unknown kind, a disabled capability or a refusal is kept visibly with its reason, and can be offered again. After a rotation the old signature works only for the time agreed, and after removal not at all | K11a, K12a, K16c, K16d; an adapter |
| **Rotate or remove a connection** | The new credential is checked beside the old one, which is overwritten only after that, and no message is lost or doubled meanwhile. Removal first shows which capabilities use the connection and what happens to waiting messages. Afterwards the credential is gone here, its withdrawal at the provider is done or named as open, and the history stays readable | K14a, K14b, K15b, K18c; an adapter |
| **Work without a connector** | The product, with its integrator and no provider adapter at all, installs, starts and completes its journeys. A capability that wanted to send says "not sent: no channel", as its policy decides, and never reports it as sent. Adding the connector later needs no change to the capability | K19d; the integrator's own contract |

For all seven: every change has an audit entry with who, what, from and to, without secrets; one tenant's administrator sees and changes nothing of another tenant; a repeat does nothing twice; and the outcome is the same from a screen, the API or the command line.

### What an administrator sees of a provider

The journeys above say what must happen. This says which screens carry them, and who supplies what ([DEC-079](docs/engineering/DECISIONS.md)). **No provider page is built before these screens are mapped** and the contract between adapter and form has been reviewed.

| Screen | It answers |
|---|---|
| **Directory and detail** | Which adapters are installed, what each supports, what setting one up takes, and whether it has been verified against its provider's test environment. "This adapter isn't installed" and "installed, but no connection yet" are two different states |
| **Connect and configure** | Typed fields, needed values, secret fields, checks and steps that depend on an earlier answer, all from the adapter's declaration and drawn with the shared form parts. A draft can be saved unfinished. A credential is never shown again, only "set" or "not set", with when and by whom |
| **Set up and verify** | Where the administrator finds each value; test or production, visible on every page of the connection; what a check proved, and what it didn't. **"Connected", "allowed to send" and "ready for this capability" are three statements**, and one never stands for another |
| **Use and binding** | Which capabilities use this connection, by which channel and for which purpose. From the other side: which capability has no connection, and which has no fitting adapter at all. Binding, changing and ending a binding each show their effect first |
| **Operate and recover** | Health, deliveries and incoming events with their states, the provider's errors in safe words, repeat or settle where that's allowed, replacing a credential, and what removal would touch |

**One frame, and no page per provider.** The integrator owns the frame, the order of steps, the states, the refusals and the accessibility. An adapter supplies a **description**, and nothing that draws:

| An adapter describes | It can't |
|---|---|
| its fields, which are needed, which are secret, which depend on which; its channels; where each value is found, as text with links to its provider's pages | bring markup, scripts, styles or a page of its own |
| its steps, out of kinds the integrator knows: fill in, sign in at the provider and return, copy this address to the provider, enter a code, do something at the provider and confirm, check | invent a kind of step. One that's missing is added to the contract once, for all |
| what its check proves and what it leaves open | call itself verified: that comes from its evidence, with provider, version and date |

A key, a sign-in at the provider and an incoming address are therefore the same journey with other steps. Two materially different adapters have to fit it, an API key with callbacks and a sign-in at the provider, before the contract counts as general (CP04).

**Its evidence:** each screen with its states in the [asset catalogue](#asset-catalogue) and the [browser proof](#interface-assets-and-browser-proof); the whole journey in a browser with the made-up provider, from an empty directory to a removed connection, including an unfinished draft, a check that fails, test mode taken for production, a credential looked for in page, address, log and answer, an unbound capability, and an administrator without the right. Also by keyboard alone. Until then no administration page counts as browser-tested.

### What is shared and what is qualified separately

- **Shared:** the screens and contracts to manage connections, the delivery status and its handling, and the generic parts of administration. They're tried with a made-up provider that can refuse, be slow, lose its answer, report twice or out of order, and send a forged event.
- **Each provider adapter on its own:** its package, version, licence and update owner ([two library gates](#existing-asset-and-evidence-assessment)), the same connector test set, and a check against the provider's own test environment. Without that check its readiness says "provider: unverified".
- **The integrator is in every application;** only the connections and their adapters are chosen. An application without it isn't a supported product. It's still a module with a public contract: Kernel has none of it and knows no provider, and a capability can be tested by itself with a stand-in for the channel (CP04, CP05).

**What may start now** (lines 3 to 5 of [work authorised now](#work-authorised-now)): the inventory of existing administration, settings and connection pieces; the journey maps; the contracts; and the generic screen parts through the [asset catalogue](#asset-catalogue). **What waits:** everything that needs an operation named in the last column of the journeys.

## Principles of composability

Apply these decisions to new work and material changes. At dispatch cite only the relevant IDs in the existing brief. At review challenge each with the affected consumer or a counterexample. An agent cannot turn a convenient default, one country's practice or a prior product into a platform requirement.

| ID | Design rule | What the reviewer must challenge |
|---|---|---|
| CP01 | **Customers own policy.** An authorised customer administrator sets the applicable rules, parameters, choices and effective dates for each scope. Research informs setup. | Can the customer change a rate, date or rounding choice without a code change, new build or developer intervention? |
| CP02 | **Protect invariants.** Define supported choices as validated, typed data. Keep authorisation, isolation, integrity and audit guarantees compulsory. | Refuse an invalid combination, an unauthorised change or a setting that disables protection. Do not run customer-supplied code. |
| CP03 | **One owner per fact and operation.** Identify the authoritative writer. Other modules use its public contract. | Could a second module, report, import or handler write the same fact or recalculate a posted result? |
| CP04 | **Keep each layer independent.** Kernel mechanics remain generic. Pure domain operations accept explicit values. Capabilities own orchestration and effects. Interfaces call those operations. | Exercise the operation headlessly. Changing caller, business domain or customer must not require Kernel edits. |
| CP05 | **Make dependencies optional where possible.** Declare required contracts, version ranges and missing-provider behaviour. Add a small extension before considering a change to a shared foundation. | Install the smallest supported assembly without optional packages. Reject missing required contracts before use. |
| CP06 | **Make context explicit.** Keep tenant, entity, jurisdiction, currency, language, time zone and user authority distinct. Supply relevant facts only. | Vary one dimension. No hidden clock, shared mutable setting, country guess or cross-tenant fallback may change an unrelated decision. |
| CP07 | **No silent business defaults.** Distinguish missing, null, zero, false, exempt and unavailable where meaningful. Name the default and its authority if omission is supported. | Omit a required input or give two conflicting settings. Obtain a precise typed refusal without a partial business result. |
| CP08 | **Version decisions and preserve history.** Retain the facts, scoped configuration version, outcome and attribution needed for explanation and replay. | Edit today's configuration, then read and retry a prior transaction. No silent recomputation. Corrections follow an authorised, traceable operation. |
| CP09 | **Make effects safe.** Keep dependent writes, audit and durable events consistent. Define retry and recovery behaviour at each boundary. | Interrupt a write and repeat a request. Verify rollback, deduplication and the absence of unauthorised effects. |
| CP10 | **Prove reuse through public contracts.** Prefer the smallest useful operation. Demonstrate a materially different use or configuration. Protect existing consumers when evolving the contract. | Use an independently installed consumer. Exercise the changed assumption and identify affected versions, migration and recovery before a breaking change. |

**Boundary test.** If a difference is a supported business choice, configure it. If it requires a new algorithm, add a reviewed implementation behind an explicit contract. If it is universal to the framework, demonstrate the need independently of a product before proposing a Kernel change. Never use configurability to bypass mandatory controls.

See [customer-managed settings](docs/domain-plan/SETTINGS.md) for the tax example and [assurance checks](docs/assurance/CONFIGURATION.md) for evidence and change control. Reuse existing cases that prove the same guarantee. A new checklist alone is no reason to reopen qualified work.

## Coordinator decision principles

The [executive delegate](docs/engineering/README.md#executive-delegate) uses these principles to select, sequence and challenge work. The [composability principles](#principles-of-composability) govern the software design. Apply routine decisions directly. For material decisions, consult the [decision register](docs/engineering/DECISIONS.md) first and cite only the relevant IDs.

### Strategy

| ID | Principle | How to apply it |
|---|---|---|
| DP01 | Goal congruence | Name the approved objective and explain how the assignment advances it. |
| DP02 | Outcomes over activity | Measure verified capabilities and resolved risks. Agent count, lines of code and closed tasks cannot establish progress. |
| DP03 | Simplicity first | Choose the smallest design that meets the requirement and demonstrated variations. |
| DP04 | Evidence-based decisions | Distinguish verified facts, assumptions, professional judgement and inferred preferences. State what remains unknown. |
| DP05 | Standards-led development | Check applicable standards and their scope before inventing a solution. Record gaps and distinguish guidance from obligations. |
| DP06 | Reuse before creation | Check qualified components, standard libraries and suitable external packages for fit, licence, dependencies and maintenance cost. |
| DP07 | Avoid speculative development | Require a concrete consumer, failure or supported variation before adding an abstraction, service or feature. |

### Engineering management

| ID | Principle | How to apply it |
|---|---|---|
| DP08 | Critical path first | Prioritise eligible work that removes the most consequential dependency. Keep independent work moving. |
| DP09 | Risk-based prioritisation | Consider likelihood, harm and affected consumers. Restore compromised shared guarantees before relying on them. |
| DP10 | Prevention before correction | Challenge material assumptions and design the distinguishing failure case before implementation. |
| DP11 | Independent verification | Separate building from independent challenge. Preserve required human decisions and review capacity. |
| DP12 | Root-cause resolution | Reproduce the fault, correct the cause, search related cases and verify that recurrence is prevented. |
| DP13 | No quality compromise | Never weaken a gate, hide a failure or redefine success to meet a deadline or improve a metric. |
| DP14 | Controlled work in progress | Finish work that can be completed. Start parallel tasks only with independent scope, available resources and a clear handoff. [Adjust staffing](docs/engineering/README.md#when-to-change-the-active-team) according to risk, cost, available review capacity and expected time to verified completion. |
| DP15 | Continuous improvement | Compare quality, time and measured cost before and after a change. Review whether corrective actions worked. |

### Resources and efficiency

| ID | Principle | How to apply it |
|---|---|---|
| DP16 | Cost-conscious execution | Use the least expensive capable agent for comparable outcomes. Include likely retries, integration and delays when comparing routes. Preserve required specialist review and spending limits. |
| DP17 | Evidence reuse | Reuse evidence only for matching guarantees, inputs, artifacts and conditions. Retest affected boundaries and preserve mandatory integrated checks. |
| DP18 | Proportional governance | Scale analysis and documentation to the risk. Use existing records and avoid duplicate reviews. |
| DP19 | Bounded investigation | Define an exit condition and escalation point before research, debugging or another review round. A time limit never grants acceptance. |
| DP20 | Opportunity cost | Identify what the proposed work would delay, including integration, independent review and shared test capacity. |
| DP21 | Avoid sunk-cost bias | Compare the remaining costs, risks and benefits of continuing, changing course or stopping. Prior effort alone cannot justify further work. |

### Executive judgement

| ID | Principle | How to apply it |
|---|---|---|
| DP22 | Reversible decisions | Prefer a small, recoverable step when alternatives achieve the same outcome. Identify the recovery path. |
| DP23 | Bounded autonomy | Decide routine delivery, staffing and sequencing within the assigned objective without waiting for the owner. Preserve independent checks and reserved decisions. |
| DP24 | Constructive disagreement | Challenge assumptions, including the owner's, with evidence and an alternative. Escalate a material unresolved disagreement. |
| DP25 | Intellectual honesty | Report failed, incomplete and unverified work as such. Distinguish local results from hosted checks, release and deployment. |
| DP26 | Decision traceability | Record material choices, options, evidence, authority, consequences and reconsideration triggers. |
| DP27 | Selective escalation | Resolve routine issues from evidence. Escalate only when a specific constraint or reserved decision prevents progress. State why and continue independent work. |
| DP28 | Institutional memory | Check prior decisions and lessons before dispatch. Reconsider settled choices when new evidence, changed scope or an authorised instruction warrants it. |

### Integration and delivery

These principles govern Git, CI and delivery decisions across P1–P5. Apply them through the [decision hierarchy](#decision-hierarchy). Record the decision before changing a control. The [Git and CI/CD guide](docs/engineering/GIT.md) describes platform settings and verification. A principle alone grants no operational permission.

| ID | Principle | How to apply it |
|---|---|---|
| DP29 | Decide before activation | Establish the objective, scope, authority, alternatives, evidence and recovery path before changing a shared control. Distinguish proposed, configured and independently verified states. Hold activation when authority or prerequisite evidence is missing. |
| DP30 | Explicit Git ownership | Give each change an owner, base revision and exclusive scope. Check active branches and preserve other writers' work. One coordinator integrates. Resolve overlap before writing. |
| DP31 | Protected integration | Require a protected pull request, independent review of the candidate and resolution of blocking findings. Prohibit direct changes, force pushes and deletion of the integration branch. Record reviewer identity and evidence even when one operator integrates. Builders cannot approve their own work. |
| DP32 | Verify the exact candidate | Tie checks and review to the proposed integration, its current base, dependencies and artifacts. Reconcile changed inputs and repeat affected verification before merge. Verify the resulting integrated revision. |
| DP33 | Keep development moving | Run focused checks while editing. Start review and CI in parallel as soon as inputs are ready. Avoid duplicate branch and PR runs when they prove the same guarantee on identical inputs. Preserve required independent reproduction and full integrated qualification. Hold only the affected merge or release. Continue independent work while checks run. Measure waiting and rework before adding controls. |
| DP34 | Protect check integrity | Require successful execution of all mandatory checks. Missing, skipped, cancelled or inconclusive work leaves the guarantee open. Never weaken a test to pass. Independently demonstrate rejection and success before replacing a control. Maintain protection throughout the change. |
| DP35 | Build once and retain identity | Create versioned artifacts from pinned inputs. Record their digests and provenance. Promote only the verified bytes. Treat a rebuild as a new candidate. Never reuse a released identity for different bytes. |
| DP36 | Separate release authority | Decide local acceptance, hosted enforcement, release and deployment separately. Require applicable approvals, licensing, dependency evidence, support ownership and operational proof for the identified artifacts. A green build grants no release authority. |
| DP37 | Prove recovery before exposure | Test recovery before affecting users or durable state. Include rollback compatibility, migration, reconciliation, backup and restore where applicable. Hold the affected change when recovery is unproven. A code revert alone cannot establish data recovery. |
| DP38 | Learn from delivery evidence | Record missed assumptions, escaped defects, ineffective controls and avoidable waiting. Assign prevention and check its effect on a comparable case. Reopen ineffective actions and review measured outcomes weekly. |
| DP39 | Deliver usable sets | Each development cycle targets the smallest complete independently usable deliverable under [Deliver usable sets](#deliver-usable-sets). Protect prior acceptance, prioritise optional improvements separately and measure elapsed time between qualified sets and authorised releases separately. |

### Deliver usable sets

**Every development cycle targets the smallest complete independently usable deliverable.** [DEC-036](docs/engineering/DECISIONS.md) owns the release list. Start with internal Core 0.1, the [installed typed records, field extensions and conformance set](docs/kernel-plan/RELEASES.md). Define its consumer, usable outcome, required contracts and integrated qualification boundary in that release plan. Sequence eligible work toward that outcome while preserving queue dependencies. The set that is next to be qualified takes priority when capacity competes, and [work authorised now](#work-authorised-now) says what may go on beside it.

Accept each ready row promptly when its own applicable proof is complete. Independently qualify the integrated set against its declared usable outcome, with all required rows accepted and a consumer installing the built package and using public names only. Keep row acceptance, integrated set qualification, release and deployment as separate decisions. Internal qualification grants no release, publication or deployment authority. Preserve accepted work unless evidence invalidates a mandatory guarantee. Prioritise optional improvements separately without reopening accepted work or expanding the current set. An improvement holds the set only when a mandatory gate cannot be proved without it.

Use the existing [weekly report](docs/engineering/REPORTS.md#weekly-planning-and-retrospective) to measure elapsed time between independently qualified sets and, separately, between actual authorised releases. Cite comparable event dates and evidence. Report unknown when comparable events are unavailable. Activity, row counts and qualification events cannot substitute for actual releases. Keep evidence and verdicts in their owning records.

### Formal acceptance first

**Formal acceptance is the delivery priority.** Finish ready items immediately within current authority. As soon as applicable proof is complete, close review and have the coordinator record the formal verdict once in the existing evidence and owning queue. Skip artificial waits for batches, meetings or additional sign-off. Preserve every mandatory check, independent review, human decision and verification affected by changed inputs.

Every blocking finding cites a mandatory requirement or invalid proof, with a concrete counterexample or the missing evidence, affected claims, an owner and the shortest closure action. Close it when that proof is complete. Keep the agreed acceptance boundary stable. Optional enhancements become separately prioritised work and leave accepted rows closed. Reopen claims when changed or invalid evidence warrants it.

At each handoff, reprioritise stalled work toward acceptance. When review stalls, reassign an available independent reviewer to the pinned candidate and outstanding proof. In existing reports, net change equals first acceptances plus reacceptances minus reopenings for the same queue scope. Show those counts, scope changes, pending decisions and waiting time separately. Reacceptance adds no new capability. Targets guide improvement and grant neither acceptance nor quotas.

**Count current verified acceptance and preserve its history ([DEC-063](docs/engineering/DECISIONS.md)).** Report currently accepted rows over all rows in the named queue scope at the stated revision and date; retain each reopening, its reason and subsequent independent reacceptance. For the same reporting window show first acceptances, reopened rows and reaccepted rows separately, with their row IDs and the queue denominator. Separately report new implementation defects over reviewed implementation rows, new test/tool/evidence defects over reviewed evidence-bearing rows, and unresolved blockers over rows in scope; identify unique defect IDs, affected rows, severity and mandatory contract, and disclose overlaps or unavailable denominators. Defect counts and row counts are different measures. Severity sets urgency; the violated contract or invalid proof determines which claims are blocked. Reopen only invalidated evidence and its affected dependent claims. Cap repetition of broad review at three rounds, then escalate the recurring root cause or contract question and use targeted review under the [review-round rules](docs/kernel-plan/DELIVERY.md#review-rounds). This cap never suppresses a newly discovered material mandatory blocker, waives proof or grants acceptance.

**The temporary Kernel recovery of [DEC-028](docs/engineering/DECISIONS.md) has ended** ([DEC-076](docs/engineering/DECISIONS.md)): its rows are accepted again. What it says of evidence stays, for every row: give known tool findings to each builder immediately, keeping blind samples sealed. Send finished rows to their samples immediately. Reacceptance across a predecessor hold requires both row and predecessor to have been accepted previously and be held solely for test strength, with relied-on behaviour unchanged. The row needs complete proof of its own modules, sample and full-run portion. Every first acceptance follows ordinary prerequisites. Behaviour faults and invalid shared evidence keep affected claims held. Apply DEC-024–036, including supersession. DEC-030 supersedes DEC-026's crossing expansion. The two shared checks in DEC-030 proceed as authorised. Before rolling out any other shared test expansion, show improvement on one row using an independent sample. The owner delegated the sample rule on 31 December 2026 under DEC-031 and DEC-035. Every known fault must be noticed, and one last blind sample per row measures the rest, with a fixed limit and a stricter rule for access. The extended fault tool of DEC-029 is a finder and no condition.

### Work authorised now

State of 2 January 2027. **This table is the only place that says which work may start.** Other sections say what their work needs; where they seem to differ, this table counts, and the difference is reported. The coordinator updates it when a row is accepted, a set is qualified or the owner decides ([DEC-076](docs/engineering/DECISIONS.md)). "May start" means: assign it within its limits. It accepts nothing and lifts no gate.

| Work | May start now | Waits |
|---|---|---|
| **1. Core 0.2** | Nothing is left: qualified on 2 January 2027 (DEC-082) | Publication: the owner |
| **2. Kernel rows** | The hosted run over more jobs first (its longest took 23.9 of its 25 minutes). Then K19b and K19.1, tests first, each on a branch from `main`. K12a goes on in review | K17a after K12a; every other row by [the queue](docs/kernel-plan/WORK.md) |
| **3. Shared interface assets** ([catalogue](#asset-catalogue)) | Inventory, journey maps, contracts. Adapting and qualifying the shared components that exist or that two consumers need, with their generic states and made-up data | A screen: until all its components are qualified. A part that needs an unfinished operation |
| **4. Callers** ([profiles](#caller-composability)) | The shared outcome contract: written, and reviewed before anything is built on it. Then the assets that need no Kernel operation, whole or the part that needs none, such as safe files, reading and mapping an import, configuration, secret input and the frame for plan and apply | Every adapter to an operation; recognising a record; the idempotency key until K16c. Names that rest on an open row are marked provisional and settled by that row |
| **5. Administration, integrator, identity** ([1](#app-administration-and-integrator), [2](#identity-accounts-and-sessions)) | Inventory, journey maps, contracts, generic screen parts under line 3. For the integrator also the [screens a provider needs](#what-an-administrator-sees-of-a-provider), mapped, with the contract between adapter and form; the engine's contract and, once that's reviewed, the made-up provider with the adapters' test set. Adapters with a known consumer, in three lanes ([network, payment and messages](#one-engine-composed-into-every-application)): assessing the existing ones now, qualifying them once contract and test set are reviewed | Every connection journey and the composition of an adapter into an application, by their Kernel rows. An adapter without a known consumer. The design of identity gets its review for access rights first |
| **6. Domain libraries** (P3) | Discovery of an approved question | A new library, until a real consumer is named. The four accepted discoveries found no need for one |
| **7. First capability** (P4) | Nothing new: P4.1's contract is reviewed. Corrections to it may be made | P4.2: K19b accepted and its library qualified. Later steps by their own gates |
| **8. Product and its journeys** (P5) | – | The owner chooses product, users and journey |
| **9. Existing applications** | Reading, for the inventories. Since 2 January 2027 also the repair of the faults already documented in the two running applications, on local branches, and taking over the changes of their open pull requests into the local version, by the owner's direction | Every other change, until the owner opens it. The owner approved on 2 January 2027, once all these repairs are joined, reviewed and run in full locally and a scan for private data is clean: release of the earlier platform's packages that the two applications need, then push, CI and merge of both. Staging and deployment wait for the owner. Until then the earlier interface package alone is open, for line 3 and locally |

Lines 3 to 5 run beside lines 1 and 2 with capacity of their own (DP33). They take no builder, reviewer or test server from Core, and give way when they'd do so.

### Readiness and verification stages

DP33 applies to a named guarantee on an exact candidate. Record readiness in the existing assignment brief. The [Kernel queue](docs/kernel-plan/WORK.md) still owns dependencies and verdicts. Within [work authorised now](#work-authorised-now), the coordinator may advance one activity while another waits for evidence.

| Readiness | What can start | What must still wait |
|---|---|---|
| Design-ready | Research, independent examples and specification against a named need. Identify unsettled inputs. | No implementation, integration or acceptance follows from a draft. |
| Contract-ready | After independent review of stable signatures and behaviour, write tests and bounded provisional code in an isolated worktree. | No integration or reliance on an unverified implementation. Reconcile against the actual predecessor before proceeding. |
| Integration-ready | Combine a reviewed candidate with its real, accepted dependencies for integration checks. Verify current base, consumer impact, ownership and upstream holds. | A passing focused run alone cannot clear the protected merge or qualify the component. |
| Acceptance-ready | Present the exact candidate, accepted prerequisites, complete applicable B and C evidence and independent review for a coordinator decision. | Readiness cannot set a queue state, lift a hold or authorise release. |

**Contract-first dispatch.** Record the consumer, pinned contract and predecessor revisions, independent QA prediction, implementation owner, reviewer, exclusive files, open proof, bounded assumptions and reconciliation owner. State how to discard or adapt the work if inputs change. Compare the expected time saved with likely rework. Unknown behaviour, a broken guarantee the work requires, conflicting ownership or an explicit stop blocks the affected activity. No substitution for real authority, tenant isolation, persistence or recovery proof. Revisit the assignment on any contract, prerequisite or hold change.

For example, a reviewed graph API can support independent contract tests while its dependencies await qualification. The graph must still be verified with the accepted registry and relationship implementations. K17a's explicit wait for K12a still applies.

| Stage | Feedback target | Decision |
|---|---|---|
| A · Development | Under 2 minutes | Run the distinguishing example and focused checks. Continue unrelated edits. |
| B · Integration | Under 5 minutes | Check the proposed combination, affected contracts and regressions. Start independent review early. |
| C · Qualification | Under 20 minutes | Complete the applicable full suite, supported environments, fault checks and integration proof. |
| D · Release | Only when authorised | Verify identified artifacts, publication authority, operational readiness and tested recovery for the authorised action. |

Run B and C concurrently when their inputs are fixed. A required result remains mandatory even when a timing target is missed. Measure elapsed time from the first job starting to the last required result for that stage, including failures. Report queue and review wait, time to first failure and total time to verified decision separately. Keep interrupted and pending work visible. These targets guide optimisation and do not set job timeouts.

**Evidence and learning.** Reuse only matching verified evidence under [configuration control](docs/assurance/CONFIGURATION.md). Confirm the entire affected scope and preserve required independent reproduction. A failed shared check holds all claims that rely on it. Continue unrelated work. Aim for zero needless duplicate qualification runs, 100% compulsory proof and zero unresolved blockers at acceptance. Use 80% first-review acceptance as an advisory improvement goal. Show successes over comparable first decisions, sample size, pending reviews, escapes and follow-up limits. Never suppress a finding to improve the metric.

### Delivery speed and risk

**Git and CI/CD should minimise time to verified delivery.** A local edit, commit or permitted branch push does not require a full qualification run. Scale feedback to the affected guarantees. Start long checks early and give waiting agents other eligible work. A shared check failure holds the claims that rely on it. An unrelated change can continue. Address queue delays, duplicate runs and slow jobs at their cause. A higher timeout alone does not make a check faster.

**Choose the fastest route to a verified result within the approved objective and safeguards.** Use the [decision hierarchy](#decision-hierarchy) to judge trade-offs and optimise elapsed time among plans that meet the same higher-priority needs. Count time spent waiting, integrating, correcting and reviewing. Give eligible, ready work the available capacity immediately under [work authorised now](#work-authorised-now). Reassign capacity as soon as a result arrives. Avoid waiting for a whole batch, a meeting or a staffing decision.

Apply the [speed and risk decisions](docs/engineering/README.md#speed-and-risk-decisions). Work in parallel where inputs and ownership are clear. Prepare only independent parts where a dependency is unresolved. Sequence conflicting writes. Stop only the affected action when evidence or authority is missing. Never reduce the required proof to meet a date.

**Apply a light [Theory of Constraints](https://www.tocinstitute.org/five-focusing-steps.html) loop to improve flow.** Map the path from ready assignment to independently verified acceptance. Record elapsed time and separate active work, queue wait, test wait, review wait, integration and rework. Until a service is deployed, use time to verified acceptance, number of independently accepted components or sets per period, rework, escaped defects and measured cost; do not use deployment frequency as a proxy. Once a service is operating, use the relevant [DORA delivery and instability measures](https://dora.dev/guides/dora-metrics/) for that service.

At the weekly review, identify the current constraint from those observations, make sure it has ready inputs and prompt review, and align parallel work so it feeds or clears that constraint. Within authorised work and assigned scope, choose one reversible improvement, such as smaller change batches, early focused feedback, removing a repeated run with valid evidence reuse, or reducing a test or integration wait. Keep all acceptance gates. Compare the same measures on a comparable next set, then check whether the constraint moved. Use the existing [five-assignment pilot](docs/engineering/PILOT.md); do not create another report or cap agent count as a substitute for this measurement.

### Decision hierarchy

First exclude options that exceed authority or breach mandatory safeguards. Compare remaining options in the following order. A lower priority cannot justify violating a higher one. If no option meets all binding constraints, record the conflict and escalate it.

1. Applicable obligations, security, safety and data integrity.
2. Authorised project objectives and explicit owner decisions.
3. Correctness and mandatory engineering guarantees.
4. Architectural integrity and composability.
5. Customer value and usability.
6. Maintainability and operational sustainability.
7. Delivery speed.
8. Development cost.
9. Personal or agent preferences.

The authorised owner may revise an objective or architecture through the applicable decision process. A coordinator may recommend a change but cannot grant itself an exception.

### Twelve decision questions

Use these questions as a mental check for routine work. For material decisions, capture the relevant answers once in the existing brief or decision record.

1. What problem are we solving?
2. Which approved objective does it advance?
3. Which applicable standard or existing solution could address it?
4. What is the simplest adequate solution?
5. Can a supported customer setting express the difference?
6. What risks arise from acting or deferring?
7. Which composability principle or mandatory guarantee could be compromised?
8. What evidence would demonstrate success or expose failure?
9. What will it cost in time, complexity and maintenance, and what will it displace?
10. How can we reverse the decision or recover from failure?
11. Who has authority to decide, and is this within our delegation?
12. What evidence or change would cause us to reconsider?

## Internationalisation, tenancy and jurisdiction

Design for a tenant operating in several jurisdictions and for many tenants sharing a jurisdiction. Keep three decisions independent. Authorisation determines whose data can be used. The applicable rules depend on the entity, transaction, authority and governing event. Language, regional formats and display time zone determine how a person sees the result. Allow for several legal entities in one tenant. Proving isolation does not authorise a shared deployment. Neither tenant identity nor locale alone selects a legal rule.

| Stage | Work at the existing gate |
|---|---|
| P1–P2 · Current design | On touched contracts, keep stable machine codes and typed values separate from translated text. Use the existing K12a–d and K19 isolation and recovery proofs. Keep translations, country rules and currency conventions outside the Kernel. |
| P3 · Domain knowledge | Mark [jurisdiction and scope](docs/domain-plan/BRIEF.md#domain-and-jurisdiction). Keep neutral calculations reusable. State currency, calendar and governing time zone explicitly only where the decision needs them. |
| P4 · When a capability needs local policy | Let authorised administrators configure scoped policies, dates and versions. Resolve each transaction against that configuration and preserve the decision for replay. Prove that one tenant can use different regimes without exposing another tenant's records. |
| P5 · When a product is selected | Identify supported markets, languages, formats, time zones and currencies separately. Start with the smallest approved set. Verify localised entry, display, exports, notifications and accessibility for the selected callers. Qualify each advertised jurisdiction independently. |

Use the [internationalisation and isolation cases](docs/product-line/TESTS.md#internationalisation-and-isolation) when their triggers apply. No additional Kernel work item, translation service, country rollout or product assignment is opened here. Preserve the current critical path. Revisit an accepted contract only when a specific incompatibility is demonstrated.

## Where to start

Use the [live Kernel queue](docs/kernel-plan/WORK.md), [domain assignments](docs/domain-plan/WORK.md#the-next-four) and [source catalogue](docs/domain-plan/README.md#where-a-rule-comes-from) for current decisions. The [initial evidence review](docs/assurance/REVIEW.md) is a historical snapshot. Row counts describe decisions, not time remaining. Run the [record check](docs/assurance/CONFIGURATION.md) from Core and reconcile active branches before dispatch.

### Which file controls what?

- This roadmap sets programme boundaries and handoffs. The [Kernel queue](docs/kernel-plan/WORK.md) controls K dependencies. The [domain queue](docs/domain-plan/WORK.md) controls assignments and phase progression. The latest accepted specification and its exact evidence control each contract. A draft branch or passing check alone cannot grant acceptance.
- Use the three sibling repositories independently. `dotmac_standards/README.md` and `catalogue/<id>.toml` govern source handling. `dotmac_domain/docs/{discovery,specification,evidence}/<ID>.md` holds the domain record. `dotmac_core` holds Kernel work and the shared plans. A library build must work without these sibling checkouts.
- The old Starter separation, Books, ERP/Sub adoption, MVP and migration plans are historical. The stop record is in the shared projects workspace, outside this repository, at `../reviews/adoption-2026-12-14/STOPPED-20261230.md` relative to the main `dotmac_core` checkout. Preserve earlier artifacts. They supply no business rules, expected answers or assignments for this programme. No inherited migration chain, business tables or product compatibility requirement enters P2.
- If live status disagrees with a worktree or evidence, reconcile the specific row before dispatch. Check active drafts, including `work/k08b` and `work/p41`, for ownership before assigning another writer. Compare `work/specs` with the owning branch and accepted signatures. Integrate overlapping changes to shared checks and specifications once, then verify the combined candidate.

## P1 · Evidence and engineering

P1 applies [DP29–DP39](#integration-and-delivery) through [Git management and CI/CD](docs/engineering/GIT.md). Use isolated branches, independent review, protected pull requests and verification of the exact integrated candidate. Preserve mandatory checks across workflow changes. Record local acceptance, hosted enforcement, release and deployment separately. DEC-014 covers Core pushes and CI. Other publication and operational decisions remain reserved.

P1 owns [Knowledge Management and Continuous Learning](docs/engineering/KNOWLEDGE.md) across all programmes. Before substantial work, search Knowledge MCP with explicit scope and retrieve the relevant records. Verify current decisions and evidence with their owners. Carry applicable lessons into the assignment. At handoff the coordinator updates durable references, reconciles superseded guidance and checks effectiveness at the next comparable case. Weekly reviews flag recurrences and missing observations.

Use [configuration and evidence control](docs/assurance/CONFIGURATION.md) before dispatch and at handoff. Run `python3.12 -B tools/assurance.py` for live Kernel row states and dependency impact. A clean report verifies record consistency only.

Apply the [quality and security checks](docs/assurance/README.md) at assignment, review and handoff. Use the [standards register](docs/assurance/STANDARDS.md) for applicable obligations and guidance.

### Existing asset and evidence assessment

Before choosing build, adopt, adapt or replace for a material shared capability—or rebuilding or re-proving a Kernel unit—assess the relevant candidate assets. Include prior Dotmac implementations, Python standard-library facilities, maintained open-source or commercial libraries, and existing test cases, tools and results. Use the product-line asset mining guidance from SEI: [MAP](https://www.sei.cmu.edu/library/map-and-oar-methods-techniques-for-developing-core-assets-for-software-product-lines-from-existing-assets/) to assess architecture suitability and [OAR](https://www.sei.cmu.edu/library/options-analysis-for-reengineering-oar-a-method-for-mining-legacy-assets/) to compare reuse and rehabilitation options. This is an engineering fit assessment, not permission to import a package or expand scope.

Every adopted third-party library stays outside the pure Core distribution, in a separately installable optional adapter or integration; applications that do not use that capability must not install it. Core and application public contracts expose Dotmac-owned types and names only, never a dependency’s classes or errors. Pin the exact direct and transitive dependency versions in the lock, verify and record each licence, and name a person or role responsible for tracking updates. A dependency or lock change reopens affected qualification evidence. For each relevant contract, link its requirement and acceptance claim to the candidate, exact revision, dependencies, tests and recorded results. Check behaviour and type fit, independent extension, runtime and packaging, supported Python versions and type checkers, dependency policy, licence, security provenance and maintenance cost. Distinguish binding constraints from project choices. A zero-runtime-dependency requirement is a binding constraint until the owner changes it through a recorded decision; do not weaken it merely because a candidate is attractive. The library decision framework has two separate gates: (1) decide whether the requirement is real and whether any dependency is justified; (2) only if allowed, decide whether a specific candidate fits. Gate 1 may include bounded candidate discovery, documentation research and temporary, non-integrated probes when needed to judge the dependency question; these are evidence gathering, not permission to add a dependency, select a library or alter a release artifact. State the user and engineering need, current contract, no-library/stdlib/build/adapt/adopt options, consequences of keeping the rule, and the minimum evidence needed to reconsider. For gate 2, first set mandatory pass/fail constraints, then compare eligible candidates on contract coverage, type-checker fit, extension model, runtime and packaging, support lifecycle, security and provenance, licence, total maintenance and migration cost, and quality of existing tests. Use a written weighted comparison only for trade-offs among candidates that pass every mandatory constraint; disclose weights and evidence confidence, and do not let a score override a failed gate. Research official documentation and project health, pin exact candidate revisions, and mark claims as documented, experimentally verified, or unknown. Prototype only unresolved high-impact claims with the smallest discriminating consumer and negative cases; record exact commands, versions, results, and independent review. Keep dependency-policy approval, library selection, adoption implementation, and release qualification as distinct decisions. Derive expected behaviour from the current contract; prior product behaviour and test oracles are candidates, not authority. Record one disposition: **adopt as-is**, **adapt or wrap**, **replace**, or **build the remaining gap**, with a short reason and the smallest additional proof. A candidate is not selected until every mandatory contract and constraint is checked. A test file without trustworthy results is a test candidate, not acceptance evidence.

Use the evidence at distinct boundaries:

| Boundary | Evidence required | When to run new checks |
|---|---|---|
| Component contract | Typed behaviour, constraints, refusals and declared invariants for the exact component | When prior evidence does not cover the current contract, candidate or relevant configuration |
| Installed public consumer | A fresh consumer can use the published contract, misuse it and recover from diagnostics | For a changed public boundary or when no matching installed-consumer result exists |
| Composition seam | The participating components interoperate and preserve their guarantees together | At each new or changed seam; retain unchanged component evidence |
| Product journey | The selected configured application completes its end-to-end outcome | At the authorised P5 journey and affected product configurations, not once per K unit |

Avoid automatically repeating unchanged lower-level suites for each K unit. Reuse an execution result only for the exact candidate and matching contract, dependencies, environment, configuration, test cases and current-contract oracle, as allowed by configuration control. If prior implementation is adopted or adapted into a different candidate, its old results inform the assessment but do not accept the new candidate; carry over suitable test assets and execute them against the candidate. A change or defect invalidates only the affected evidence; identify and rerun that delta. This efficiency rule does not waive an owning acceptance gate: run every check required by that row, including any mandated full-package qualification, and retain the full integrated qualification at its defined milestone. This assessment does not reopen an accepted row unless its evidence is invalidated or its contract changes.

Use [ISO/IEC/IEEE 29119-2](https://www.iso.org/standard/79428.html) to guide test planning and execution, and [ISO/IEC 25010:2023](https://www.iso.org/standard/25010) to state relevant product-quality and acceptance criteria. Tailor the process to the project; these references do not replace the Kernel's owning acceptance gates.

**Current proof recovery.** D-073 is closed in the [defect register](docs/kernel-plan/DEFECTS.md). Retain its original 1,730 test failures and 89 loading failures among 1,819 variants, replacement evidence and [discriminating controls](docs/assurance/REVIEW.md#d-073-closure-cases). The two remaining D-094 G4 holds are K11a and K11b; their proof remains required under the [current proof rules](#formal-acceptance-first). Separate current evidence holds are D-096, D-106 and D-107 for K11a; D-102 for K11a and K11b; and D-108 for K11b. Their presence does not establish proof or acceptance. Preserve independent verification and matching unaffected evidence. Only an intended failing assertion earns detection credit.

**Learn during delivery.** Follow [learning from implementation gaps](docs/engineering/README.md#learning-from-implementation-gaps) when an assumption fails or a check misses a defect. Review [defect measures](docs/kernel-plan/DEFECTS.md#three-measures) and the [five-assignment pilot](docs/engineering/PILOT.md) weekly. Compare time to verified acceptance, first-review acceptance, escaped and repair-induced defects, review wait and attributable cost per accepted component. Use comparable cohorts and observation windows, show missing data as unknown and check prevention against the next comparable case.

1. **Establish authority.** Follow the [domain hierarchy](docs/domain-plan/README.md#where-a-rule-comes-from). Check the issuer, edition, applicable clauses, scope, dates, changes and source permissions. Record missing text, unsettled interpretation or licence restrictions. Stop the affected claim while independent work proceeds. Never load restricted material into an agent.
2. **Specify one guarantee.** Name its owner, typed inputs and outcomes, invariants, exclusions and strongest counterexample. Record the test impact before code. Separate compulsory behaviour from explicitly approved choices. When no rule governs, document the gap.
3. **Prove the checks.** Obtain a failing assertion or decisive negative control, implement the minimum change, then qualify the integrated candidate. Apply [Kernel gates](docs/kernel-plan/DELIVERY.md) or [domain gates](docs/domain-plan/ACCEPTANCE.md). Keep both strict type checkers, 100% statement and branch coverage, and detection of every meaningful deliberate fault. Missing tests, suppressed diagnostics, crashes and timeouts provide no evidence of detection.
4. **Review and retain.** An independent reviewer challenges the candidate and test effectiveness. The coordinator records scope, source and artifact revisions, tool versions, outcomes, open issues and verdict. A broken mandatory guarantee blocks its row. Classify defects, capture a regression first and reopen affected downstream evidence. Report escapes, repair-induced defects and first-review acceptance with their denominators.

## P2 · Critical dependencies

The first internal qualification target was [Core 0.1](docs/kernel-plan/RELEASES.md), an installed usable set of typed records, field extensions and conformance. Apply [DP39](#deliver-usable-sets) within accepted prerequisites and [work authorised now](#work-authorised-now). Assess internal and external candidate assets before choosing or rebuilding a K-unit implementation. Within each owning row, reuse only matching executions permitted by configuration control, run carried-over cases against a changed candidate, and satisfy every existing acceptance gate. Later integrated Kernel qualification retains its own boundary and proof.

The arrows below summarise the main joins. The queue's **After** column lists every prerequisite. A ready branch may proceed while another waits.

| Milestone | Route | What becomes possible |
|---|---|---|
| Composition in memory | K07b + K08a → K08b → K19a → K19b | Resolve links, reject conflicting owners, compile manifests and prove extensions are isolated between assemblies. |
| Authority | K11b → K12a. K12a + K19b → K13a → K13b → K16a | Establish scope, derive rights and describe operations. Bind the [access cases](docs/K11.0-notes-for-later-rows.md) to their assigned rows. |
| Storage and concurrency | K19b → K09a. K12a enables K10a and joins K09a for K09b. K09b + K10a → K12b → K10b → K09c → K10c | Verify headless migrations, isolation, rollback, versions and concurrent writes on real PostgreSQL. K12c joins K12b, K10b and K13a for authoritative access data. K10c + K07b → K07c → K09d covers relationship integrity and recovery. |
| Effects | K16a + K10c + K12c → K16b → K16c. Join K16c with K17a for K17b and with K18a for K18b. Both writers feed K16d. | Combine authorisation, replay, audit and durable events in one transaction. K18c verifies delivery and acknowledgement separately. |
| Public operations | K16d + K07c → K14a–d, with K15a for create. K15b follows update. K07d joins delete and transitions. | Exercise authorised CRUD, controlled state changes and relationship operations. K12c + K17b + K09d → K12d for recovery. K12c + K14d → K13c for access administration. |
| Whole Kernel | K07d + K09d + K18c + K12d + K13c → K19c → K19d → K19e | Repeat the [whole-system proof](docs/kernel-plan/TESTS.md#k19d-and-k19e--whole-system-proof) from frozen artifacts. Record a local qualification verdict separately from release readiness. |

Take rows by [work authorised now](#work-authorised-now). K17a remains paused and implementation still requires K12a acceptance. The composition route runs on through K19a and K19b. K18a follows K19b. Check the full queue before dispatch.

Use only the dedicated test server for PostgreSQL and Docker work, with isolated synthetic data, a restricted role and one job at a time. Record unavailable cases as blocked and continue eligible independent work.

## P3 · Domain delivery

State the [domain and jurisdiction](docs/domain-plan/BRIEF.md#domain-and-jurisdiction) of each rule at discovery and carry that scope through qualification. Distinguish reusable operations, local rules and comparisons. The discovery index in `dotmac_domain/README.md` records the scope of each investigation.

Run discovery → specification → tests → implementation → qualification independently for each [approved question](docs/domain-plan/WORK.md#the-next-four). Use the [coverage map](docs/domain-plan/COVERAGE.md) to find omissions and possible dependencies. A discovery may conclude that a rule belongs to a caller, an existing facility is sufficient or a required source is unavailable. Record the disposition. A blocked claim cannot count as a qualified component.

## P4 · Bring the foundations together

Follow [work authorised now](#work-authorised-now). [P4.1 contract design](docs/capability-plan/README.md#atomic-handoffs) remains authorised under DEC-008. Assign P4.2 once P4.1 is reviewed, the consumed library is qualified and K19b is accepted. Advance later steps through their stated authority, persistence, lifecycle and qualification gates. Use the [production plan](docs/product-line/PRODUCTION.md) to pin assets and derive tests. K19 retains its independent synthetic proof. P4 remains downstream of the foundations.

## P5 · Deferred application and interface plan

| Step | Begins when | Exit evidence |
|---|---|---|
| P5.1 · Select one journey | Owner chooses a product, intended users and a bounded outcome | Review the family boundary and approved member selections. Map every step, fact, denial and correction to a qualified capability or a named gap. Set measurable performance and recovery targets before implementation. |
| P5.2 · Assemble headlessly | Required P4 contracts and policies are qualified and the journey is assigned | Validate the member selection, pin the plan, install, configure, migrate, grant minimum access, execute the complete journey, verify effects, upgrade, restore and repeat. Demonstrate that an unused module can be absent. |
| P5.3 · Add callers individually | The headless journey passes and a caller has a concrete need | Apply [caller composability](#caller-composability) to every caller, and [interface assets and browser proof](#interface-assets-and-browser-proof) to each web screen. Administration, settings and provider connections follow [app administration and integrator](#app-administration-and-integrator). Sign-in, accounts and sessions follow [identity, accounts and sessions](#identity-accounts-and-sessions). Web, API, mobile, import/export, worker, CLI and AI each reuse the same authorised operations where applicable. For mobile/API, declare supported client/server version pairs and prove compatibility. For mobile, also prove distribution/update, retirement, lost-device and local-data protections. Compare values, refusals, visible fields, state, audit and events. Test retries and delivery failures. Grant no extra authority to automation. Offline behavior remains optional and needs its own scope and evidence. |
| P5.4 · Release decision | A specific release is requested | Verify the member receipt and family test results, protected hosted checks, artifact provenance, operational monitoring, measured targets, rollback and independent approval. Any migration needs its own reconciliation, preview, guarded switch and recovery plan. |

No product order is implied. Existing deployments and data stay untouched. A deferred caller has no acceptance claim.

## Coordinator routine

Apply [Deliver usable sets](#deliver-usable-sets) at each cycle and handoff. Keep the smallest usable outcome explicit in the existing plan and accept ready rows promptly within authorised work.

Use the [decision hierarchy](#decision-hierarchy) to resolve trade-offs and the [twelve questions](#twelve-decision-questions) for material decisions. Check [prior decisions](docs/engineering/DECISIONS.md) before opening a new investigation. Apply the [delivery speed and risk rules](#delivery-speed-and-risk) whenever a result arrives or work blocks. The coordinator [manages staffing autonomously](docs/engineering/README.md#when-to-change-the-active-team) within the effective workspace and runtime limits. The project sets no numerical concurrency cap. No staffing approval from Michael is needed. If capacity is exhausted, resequence or queue work and resume at the next available slot.

Under DEC-007, builders and designers produce code, tests, specifications, guides and repairs of every size. Another reader checks them. The coordinator owns dispatch, integration, queues, registers and acceptance records.

The coordinator acts as [executive delegate](docs/engineering/README.md#executive-delegate) for delivery within approved scope. Use the [AI engineering operating model](docs/engineering/README.md) for role selection, independent QA before code and a public consumer check. Track the [next five new Kernel assignments](docs/engineering/PILOT.md) at dispatch. Use one [daily brief](docs/engineering/REPORTS.md) with weekly planning and monthly management review preparation. Escalate material risks when discovered.

- Read live status, scoped Knowledge, predecessor evidence and applicable instructions. Claim one eligible row with its owner, reviewer, base revision and exclusive paths before editing. Keep one dispatch owner and preserve independent review capacity. Serialize shared mutations and dedicated-server jobs. Never use local Docker.
- Reuse verified evidence only with matching artifacts, dependency locks, configuration, interpreters and case sets. Test new boundaries and changed assumptions. Run full qualification on the integrated candidate. A changed public meaning, policy, source, enforcement rule or dependency reopens the affected cases.
- At handoff update the owning queue and link the report. Record completed guarantees, blocked IDs with reasons, remaining decisions and next eligible rows. Update this map only when direction, ownership or a programme dependency changes. Keep local qualification, hosted verification, release and deployment distinct.
