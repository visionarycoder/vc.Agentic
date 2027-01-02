---
metadata-version: "1.0.0"
title: Local agent runtime
description: "Deploy the protected host, route requests and recover local execution."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2027-01-01"
---

# Local agent runtime

The [host](host.py) is a local command endpoint. An operator invokes it once per request under a dedicated OS account. SQLite serializes those invocations across processes. Idle workers need no process or inference call. The [service runner](service.md) schedules the supervisor, independent auditor and PM in separate processes with separate credentials. This endpoint does not expose a network listener.

## Install and register

Resolve the runtime rules against the suite's adopted Governance revision. See the [version reset guidance](../AGENTS.md#working-on-a-governed-assignment) when a procedure refers to a historical 2.x introduction point.

1. Use the CEO launch grant and the [project initialization procedure](../.agents/skills/project-initialization/SKILL.md). Install the locked Agentic tree and Python 3.10 or later outside worker control. Build the [delivery adapter](../samples/delivery/README.md) and Governance validator from the approved baseline. Protect executables, dependencies, environment and operator inputs.
2. Configure one absolute `VC_RUNTIME_HOME` per suite on the authorized host, outside all working trees. Set owner-only access (0700 on POSIX or an equivalent Windows ACL). Bind all worktrees to one protected canonical checkout. Never initialize a competing home from a clone. Keep its databases, tokens and qualification exports out of Git. Enforce exclusive OS access to the publication target during Scribe writes.
3. Use [launch provisioning](service.md#launch) to generate the protected `grant.json` or supply the example below with every placeholder replaced. Use independent high-entropy credentials. Each operator value is lowercase SHA-256 of the corresponding UTF-8 token. Pass one original token as `VC_RUNTIME_TOKEN` through the trusted caller. Workers must have no access to this account or its files. An operator-controlled gateway must authenticate remote callers before mapping them to these credentials.
4. Invoke `python runtime/host.py init --suite <canonical-checkout>` as CEO. The suite ID must match framework.json. Repeat the same request safely after interruption. Register the durable intake pair and activate the Ifx writer through the Scribe as described below.
5. Run `python runtime/host.py start --suite <canonical-checkout>` as CEO. The CEO can start, resume, or restart the host before development qualification is complete. Complete [qualification](qualification.md) and confirm current readiness before dispatching work. Submit command data with `--input <protected-request.json>`. A successful call prints JSON and exits zero. Treat any failure as requiring reconciliation before retry.

~~~json
{
  "suiteId": "replace-with-suite-id",
  "root": "/protected/checkout",
  "launch": "launch@1",
  "governance": "/protected/governance",
  "validator": "/protected/bin/GovernanceValidator.dll",
  "delivery": "/protected/bin/Delivery.dll",
  "harnessRevision": "replace-with-approved-revision",
  "operators": {
    "agent/ceo": "ceo-token-digest",
    "agent/pm": "pm-token-digest",
    "agent/po": "po-token-digest",
    "agent/ta": "ta-token-digest",
    "agent/observer": "observer-token-digest",
    "agent/scribe": "scribe-token-digest",
    "agent/auditor": "auditor-token-digest",
    "agent/supervisor": "supervisor-token-digest"
  },
  "agents": {"agent/po": null},
  "documents": {"docs/business/ontology.md": "agent/po"},
  "providers": {},
  "concurrency": 2,
  "leaseSeconds": 600,
  "retries": 3
}
~~~

The optional `expires` field is a Unix timestamp. Revoke temporary installation permissions before readiness. The installed grant binds stable actor addresses, assignment routes, document ownership and provider selection. Map each activated agent to a [provider key](providers.md) or null for manual handling. Only explicitly authorized provider configurations may run. An optional `budget` object bounds aggregate `maxTokens` and `maxCostMicros` reservations for this launch. Each provider attempt reserves its configured maxima, including failed attempts. No reservation is refunded.

The optional protected `aliases` map links an unoccupied legacy agent address or an `alias/<slug>` address to a registered mailbox in the same suite. Its values can point to another alias or use a suite-qualified form such as `orders/agent/developer`. The host rejects cycles, unknown targets, cross-suite routes and names already used by operators. Aliases grant no credentials or ownership. Dispatch resolves the canonical mailbox before assignment comparison and request deduplication, and queued work retains that mailbox address. PM notices retain rejected routes and their reasons.

After outstanding obligations are resolved, the CEO can remove an alias or retire its registered recipient through the stopped-host grant replacement. Remove aliases that point to a retiring recipient in the same successor grant. Retired agent addresses and aliases stay reserved, and a continuing alias must keep its original canonical mailbox.

### Temporary document ownership

Use the optional protected `documentOwnerLeases` map for scoped temporary ownership of suite Markdown. Each exact document path maps to its registered `owner`, a Unix timestamp `expires` and the CEO's `decision` address@revision. The owner must match the installed documents map. PM and Scribe can request `document-owner` with the path and use the returned registry reference and digest in the Assigned `inputs`. The assignment must identify the same owner. The runtime checks the binding when dispatching, claiming, reviewing or performing effects for the document. Expiry holds that document's work while work outside its scope can continue.

Reconcile affected work and stage the exact successor grant under `next-grant.json` while the host is stopped. The CEO uses `rebind` with its SHA-256 digest and the Scribe uses `confirm-rebind` with the identical digest. The Scribe receipt advances the tracked document registry and preserves its previous revisions. Install the approved successor grant after receipt, refresh the PM decision and create a fresh assignment using the new registry reference and digest before resuming. Repeat an interrupted confirmation using the same digest after the protected grant is installed to recover the committed receipt.

## Reconcile a planned reboot

Use `requirements-status` as CEO or PM to inspect the current intake digest and the digest used for the last activation. As CEO, send `plan-reboot` with a unique `id` and the current `requirementsSha256`. The host checks for pending file effects, pauses delivery and records the launch, generation, active increment evidence and running assignments in a protected receipt.

Include the receipt's `reference` as `rebootPlan` in the next CEO `start`, `restart` or `resume`. The host verifies the requirements inventory against the actual source files before advancing the execution generation. Following a requirements change, reconcile the intake with the Product Owner and include the new `requirementsSha256` in the CEO request. Reconcile blocked assignments under the current generation before restarting their work. An active audit hold blocks activation.

### Authorized development reset

If the adopted Governance revision defines an authorized development reset, follow that procedure from the adopted checkout. Use `plan-reboot` only for execution handback. The receipt records the paused execution state and supplies no authority for removal or replacement.

Use the ordinary authorized work path for approved changes. The `planned` gate still applies to protected source changes.

## Assign work at the correct gate

Each mailbox request resolves an existing Assigned revision in the protected delivery journal. The exact recipient, work kind, execution, approved plan, instruction digest, and permissions come from that revision. Claim rechecks the journal, live dependencies and suite decision.

The protected assignment scope includes the registered `owner` address, the plan's intended `outcome`, and a `preserve` object keyed by stable criterion IDs. Supply `expected` behavior and the TA's `verification` criterion for each ID. Use an empty object if no preservation criteria apply. The protected harness resolves the approved plan and obtains the owner's and TA's decisions. The worker confirms the assigned outcome and every criterion ID and records their understanding. Reviewers use the frozen candidate and independent verification to decide whether the behavior conforms.

The PM dispatches exact requests from the authenticated grant's `planning` map once their gate passes. Each stable ID binds a single `kind`, `to` and `message`. See the [launch example](service.md#launch). Send the ID alone, or supply the same recipient and instructions. Priority can affect ordering only. The host rejects any changed request or duplicate ID with superseded evidence. Reconcile the original and register a new ID after a change.

| Planning purpose | Authorized recipient | Required check |
| --- | --- | --- |
| `discovery` | `agent/po` | `ready` |
| `architecture` | `agent/ea`, `agent/sa`, `agent/aa/<component>`, `agent/devops-architect` or `agent/security-architect` | `design` |
| `verification-design` | `agent/ta` | `design` |
| `planning` | `agent/pm` | `ready` |

These purposes all map to the `planning` work kind in the Governance lifecycle. All other assignments, including implementation and executable tests, require `planned`. The host binds the required gate and the PM decision to the assignment and rechecks them when claiming work, retrying and recording a result. When a claim discovers superseded queued work, the host blocks it for reconciliation.

For planning publications, list each approved Markdown path under `docs/business/`, `docs/design/`, `docs/adr/` or `docs/plan/` in `planningDocuments` and give its exact owner in `documents`. The owner must hold one of the roles above. Explicitly granted PO business documents remain available at readiness. The PO proposes the approved ontology and the Scribe publishes it. Design publications require the `design` check. Other publications require `planned`.

For product-ranked work, configure the protected `outcomeWork` map from approved outcome IDs to exact work items. The PO uses `order-product-outcomes` with the complete ordered `outcomes`, the `expected` order revision, and the `rationale`. The PM uses `select-product-work` with the defined `item`, its current `revision`, and the PO `order` reference. The Scribe includes the returned `productSelection` receipt in the Assigned transition. The receipt records which higher-ranked items were blocked and why. Dispatch uses the recorded order for queue priority and checks current eligibility again at claim.

## System Design approval

When the adopted Governance revision requires a System Design self-check, the SA completes the [pre-submission checks](../.agents/skills/vbd-system-design/SKILL.md#before-submitting-system-design) before asking the Scribe to publish. The PM resolves the self-check evidence in the governed work record and confirms it applies to the published bytes before submitting the revision. Independent reviewers record their own decision and evidence through the existing command.

Register the canonical SA-owned Markdown path in `systemDesign`, `documents`, and `planningDocuments` in the protected grant. The SA proposes the revision under the active assignment and the Scribe publishes it as the review candidate. The PM calls `submit-system-design` with the current publication ID and the observed contributor addresses, including the SA. The host freezes the publication ID, exact file digest, protected scope and ontology selection.

The EA approves the ordinary route. The CEO can record a durable direction with `set-design-mandate`, `route` (`ea`, `ceo`, or `dual`) and `rationale`. The CEO and EA must use independent principals on the dual route. The host checks their principals against the recorded design contributors. Each required approver invokes `review-system-design` with the frozen `design` reference, `outcome` (`accepted` or `rejected`), and `evidenceSha256` for preserved review evidence at `reviews/<sha256>` in the protected home.

Record the exact `design` and aggregate `approval` references in the protected delivery record as `systemDesign` and `designApproval` and refresh the planned PM decision. All required approvals must match the same current design, protected inputs, and mandate. Amendments and changed mandates require a fresh submission and decisions. Rejection or missing and changed evidence blocks planned execution. Installations without a configured `systemDesign` path retain their current setup until the protected grant is adopted and qualified. Independent observation establishes the completeness of the contributor and review evidence.

## Governed construction

For suites adopting Governance 0.9.0 duplicate prevention, see [code reuse orchestration](code-reuse.md), [index maintenance](index-maintenance.md) and [required qualification](code-reuse-qualification.md). These specifications describe additional controls. The commands below alone cannot qualify the host for that policy. Hold affected implementation until the operator provides evidence for the complete deployed configuration.

Use the registered Surface Area path from the protected grant's `surfaceArea` field. The default is `surface.md`. Each responsible component AA records `review-increment` with the increment ID, Surface Area path and exact digest after inspecting current implementations and reusable capabilities. The PM calls `start-increment` with that ID after the current reviews are complete. The construction gate requires planned readiness. The ready gate permits eligible discovery and planning on a running host.

Stage approved plan bytes in protected `construction/<sha256>.json`. Name the work `item`, exact `plan` reference, `increment`, registered `component`, `worker` and journal `kind`. Specify `surface`, the reviewed checkout `inputs` as path-to-digest mappings, the five plan `answers`, and the reuse `decision`, suitable capability references and `rationale` under `reuse`. Each `paths` entry specifies `op` as create, replace or delete and the expected starting `sha256`. Supply null for creation. List production work in `verifies` for independent test edits. Use dedicated test, source and infrastructure scopes, including each output a generator may change. Map role aliases to the same underlying principal in the protected `principals` mapping.

The exact component AA approves source and contract plans. The TA approves independent test edits. Infrastructure AA approves environment resource work, and DevOps Architect approves deployment and pipeline work. Use `approve-construction` with the work item `id`, exact `plan` reference and `planSha256`. Match the plan reference and digest in the Scribe's Assigned record. Assignment, dispatch, claim, start and effect checks resolve current approved evidence. A changed Surface Area, consulted input, or starting target needs reconciliation and a fresh approved assignment.

Use `write` with a unique effect `id`, mailbox `assignment` ID, live `lease`, exact `path` and UTF-8 `content`. Use null for deletion. The protected host records intent, checks current authority immediately before writing, and reads the bytes back. Identical repetition is idempotent under the same active lease. Denials are recorded in `notices` for the PM, Auditor and assigned owner. Install the host under the dedicated operator account with exclusive checkout-write permissions. Route generated and delegated writes through the same protected endpoint.

The PM freezes candidate bytes after the recorded construction effects are ready for review. The host checks the checkout inventory against the starting baseline and authorized effects. The TA approves a separate integration verification assignment against those frozen bytes, and the observer records the run from the approved literal command and logs. The host resolves independent acceptance, LSI evidence and reviewer decisions before completing the source work. Resolve recorded debt findings with the approved authorities before requesting increment closure.

### Schema migration rehearsal

For database migration work, the registered Database Architect approves the construction plan with a `migration` object. Set `script` to the exact created or replaced construction path and pin `sourceSchema`, `targetSchema`, `data`, `compatibility` and `recovery` by address@revision. The frozen candidate retains the applied script digest and the approving architect's canonical address.

The Test Architect approves a controlled verification command for this candidate. The independent observer records the rehearsal log from approved representative data. The log is one JSON object with the exact frozen `migration` object and `checks` for `reconciliation`, `mixedVersions`, `restart` and `restoration`. Each check carries a passing `outcome` of `passed` and an `observation` describing the actual result. The Test Architect reviews the observations before approval.

Immediately before promotion, the protected Scribe can call `migration-readiness` with the completed `item`, `candidate`, proposed `scriptSha256`, live `sourceSchema` and intended `targetSchema`. The read verifies the current candidate bytes, completed work, independent rehearsal and matching approvals. The suite release adapter must supply the independently observed inputs, enforce the release authorization and target, and record the actual migration and independent operational verification.

Record the Test Architect's `migration` receipt from verification approval in the source work's Accepted and Completed controls. Include every migration's exact completed work revision among the release integration prerequisites. When calling `delivery promote-release`, stage `MigrationProofs` in `release-promotion.json` as a map from migration work IDs to those receipts. Stage `release-migrations.json` with the completed integration record's `releaseSha256`, selected package `artifactSha256`, authorized `target` and a `migrations` map keyed by the same work IDs. Each entry carries the proposed candidate, script digest, live source schema and target schema using the `migration-readiness` names. Independently retrieve each proposed migration from the selected release package into `evidence/release-migrations/<scriptSha256>.bin`. The host rechecks these bytes and evidence before the adapter records promotion. The promotion receipt preserves the exact migration proofs together with the package and target.

## Host operations

The host enforces the adopted auditor heartbeat window at protected work boundaries. Expiry places a durable hold and fences live assignments even when the supervisor is unavailable. The next authenticated supervisor cycle records the CEO escalation. Late heartbeats, pause and stop preserve the hold. Reconcile the incident through the auditor before resuming work.

| Caller | Command and protected request | Outcome |
| --- | --- | --- |
| CEO | init, start, pause, resume, stop, restart | Pause and stop prevent new work and acknowledgements. Resume keeps the live lease and writer generation. Start and restart reconcile and advance the durable journal writer generation and then replace the lease generation. |
| CEO, PM or auditor | readiness | Verify the current development gate, decision digest, grant and holds without starting dispatch. Deployment and user acceptance are separate. |
| CEO or PM | overview | Inspect status, active hold, job IDs and states, and advisory decisions. Messages, results and leases remain private. |
| PM, auditor or supervisor | escalate with id and question | Open a durable decision request. Reuse the ID only for the identical question and sender. |
| CEO | decide with id and answer | Record an immutable response. A response cannot clear a hold, qualify the deployment, reassign work or authorize dispatch. |
| Any registered operator | status | Read counters, intake categories, reservations and agent activity. |
| PO | discover | After the ready decision, inspect the ontology and requirements intake categories. Read original inputs from the adopted suite and obtain actual intake receipts from the Scribe. |
| PM | send with id, to, message, optional item and priority, or a registered planning ID | Item defaults to id. Resolve a current Assigned journal revision and bind it to the message. An identical retry returns the recorded mailbox state. Higher priorities run first, then earlier arrival. |
| Assigned actor | receive | Claim one manual message and obtain the approved assignment, message, lease, deadline, fresh activation ID and latest private checkpoint. Null means no eligible assignment. |
| Assigned actor | worker-heartbeat with id and lease | Record liveness for the current manual execution. The heartbeat leaves the progress deadline and lease duration in force. |
| Assigned actor | confirm-assignment with id, lease, assignment, understanding, outcome and preserve | Confirm the assigned journal SHA-256 and exact approved outcome, explain the understood outcome and supply the complete list of preserved behavior IDs. The command returns the receipt the protected Scribe needs for In Progress. |
| Assigned actor | ack or fail with id, lease and result | Acknowledge as responded, needs-clarification, submitted or blocked using disposition. A manual ack may include activation and a context object. Submitted requires confirmed In Progress work. Fail records blocked. |
| PM | run | Claim one eligible provider message, dispatch and record its answer. Run concurrently up to the global and per-provider limits. |
| PM or assignee | read with id | Inspect the saved assignment and result without exposing its lease. |
| PM or designated owner | clarifications | Inspect recorded questions, their original assignments and owner decisions. An owner can see clarifications for their own assignments. |
| Designated owner | resolve-clarification with id, assignment and answer | Record an immutable decision under the exact original assignment SHA-256. Return its journal resolution reference. |
| PM and auditor | pulse | Report service liveness at the adopted heartbeat intervals. A pulse cannot extend a worker lease. |
| Supervisor | tick | Return expired IDs, block uncertain effects and pause on missing PM or auditor heartbeats. Schedule independently and route worker alerts to the PM and service alerts to the CEO. |
| PM | retry with id | After recording reconciliation and reassignment in the journal, reserve a bounded recovery attempt and requeue the same instructions against the newer assignment and fresh execution. |
| PM | recovery-scan | Record due worker nudges, activation deadlines, recovery deadlines and registered operation checks from the protected schedule. |
| PM | activation-failed with id, assignment and evidence | Record an observed failed wake under the exact Assigned digest and a revisioned evidence reference. Preserve the attempt count. |
| PM | register-operation with id, assignment, nextCheck and progress | Register a revisioned progress signal and finite check time as Unix seconds within a confirmed, live manual execution. |
| Auditor | observe-operation with id, assignment and evidence | Record a fresh independent progress observation for the exact due check and live assignment. |
| PM | review-operation with id, assignment and evidence | Record the PM's acknowledgement of the auditor's exact progress observation. |
| PM, responsible owner, CEO, auditor or supervisor | recovery-incidents | Inspect incidents visible to the caller. Worker records are available to the PM, CEO and recorded owner. Oversight records are available to the CEO, auditor and supervisor. |
| Supervisor | supervisor-recovery-start with target and id | Reserve one attempt for an observed oversight outage under its current generation. |
| Supervisor | supervisor-recovery-failed with target, id and evidence | Record a revisioned failure observation. At exhaustion retain the hold and file a CEO decision request. |
| Auditor | audit, audit-progress, hold with reason, release | Verify the chained log, observe overdue PM operation checks, pause execution or lift a hold. CEO resume is still required. |
| Document owner | propose with id, job, lease, path, content and expected | Stage a scoped Markdown revision during confirmed In Progress work. Supply the prior file digest or null for creation. |
| Scribe | publish with id | Recheck the active execution and authorized document operation, replace the file and verify the digest. A completed publication can be read back with the same ID. |
| Recipient, PM, or Scribe | agent-notification with exact transition requestId | Read a private work notification. See the [Agent Lexicon](../lexicons/README.md) for recipient rules and the legacy fallback. |
| Scribe | delivery with command and any required identifiers | Call the [Ifx journal bridge](../samples/delivery/README.md#protected-runtime-bridge) using protected evidence. Start with command init, then activate under an authorized handoff while stopped. |

For a manual checkpoint, send the exact `activation` from `receive` and an object in `context` with the acknowledgement. The host appends the checkpoint in the same transaction as the acknowledgement and returns `checkpointSha256`. The next authenticated claim for that address returns `checkpoint` with the prior context, activation, assignment and execution identifiers, and the digest chain. The checkpoint is a local continuity hint. The current grant, approved assignment and lease still control execution. Context is absent from provider dispatch, status, overview and mailbox reads.

For journal transitions the Scribe stages the exact request, control and evidence under exclusive operator access. Match the current scope and delivery digests. At readiness the Scribe can request or define work. Include the registered `PlanningPurpose` in protected control for planning work. Advancing design requires a `design` receipt and the worker named in the grant. The journal adapter independently verifies the ontology against the authenticated suite root and applies transition, generation, integrity and integration checks. A protected request to record a blocked item can proceed under a hold. Assessment and confirmation of existing publication receipts are available at readiness.

A worker who reports `needs-clarification` stops using the lease. The question is available to the PM and the designated owner from the original assignment. The PM records Blocked and obtains the owner's resolution. To record Blocked  Defined, the protected Scribe uses the owner's exact receipt in `Receipts.resolution` alongside reconciliation and revocation evidence. Record any affected plan approvals, then use a new assignment and execution. Routine clarification waits with the PM. Use the escalation route for matters requiring a CEO decision.

At acceptance, the protected harness supplies an independent TA verification receipt for each assigned criterion as `Receipts["preserve/<id>"]`, tied to the approved baseline and frozen candidate. Carry those same receipts through Completed.

Escalation and decision records remain available during holds. Keep their text free of sensitive details. A supervisor hold is visible in `overview` even if sending an alert failed. The operator must retain a separate route to the CEO for failures that prevent recording the alert.

Use the Ifx delivery journal for authoritative work transitions and portable publication receipts. The local mailbox records delivery and response dispositions. An automated provider can supply an advisory response. Confirmed manual work and the journal record govern consequential effects. A response never approves a work transition. Scribe file replacement provides a local read-back digest. Confirm portable revisions separately against the protected destination. Stage independently retrieved bytes at `published/<sha256>` before `confirm-at`; the bridge hashes the bytes and checks the publication observation.

## Change a published ontology

The SA uses `request-ontology-change` with the request `id`, registered ontology `path`, expected publication digest `expected`, stable `entry`, source revision `source`, proposed `wording` and `reason`. The PM opens and dispatches the PO's registered discovery work with authority to update that document, then uses `route-ontology-change` with the request `id` and mailbox `job`. Read the resulting decision and publication history with `ontology-changes`.

The PO submits approval through `propose` with `ontologyChange` set to the request ID and `rationale` alongside the existing publication parameters. Use `operation: add` in the original request to propose a new stable entry address in an already approved domain. Pin the current published document digest and add only that entry, preserving the bytes of every existing entry. For a revision request, change only the addressed entry and increment its revision. A new domain follows scope approval and initial ontology publication. To reject or defer the request use `dispose-ontology-change` with `id`, `job`, `lease`, `disposition` and `rationale`. The existing Scribe command publishes the approved bytes and confirms readback.

Bind affected work to exact ontology entry references and hashes in the approved assignment inputs. The host holds affected executions and their recorded dependents after confirming a changed entry. Reconcile the journal and supply fresh matching inputs and evidence before retry. Unrelated ready work can continue with its unchanged entry pins. Design and implementation still require a shared current delivery baseline and decision that cover the published ontology.

## Independent duplicate analysis

Retain the independent scan where required. Its exact block comparison cannot establish pre-draft discovery, method-level coverage, reservation ownership or authorization of a proposed write. See the [independent verification requirements](code-reuse.md#resolution-and-independent-verification).

The scan receipt binds the installed Python executable, packaged runtime Python modules, and qualification helpers. After an upgrade, run the duplicate analyzer again before using the scan for acceptance or increment closure.

Freeze the candidate through the existing construction workflow. The TA approves a separate verification plan with the exact absolute paths of the runtime Python executable and the installed [duplicate analyzer](scan_duplicates.py) as its two command arguments. The PM dispatches it to an independent worker. The observer runs the approved command with [verify_candidate.py](verify_candidate.py) against a disposable checkout of the same candidate and retains the report as the protected run log. The runner checks the candidate and analyzer digests before and after execution.

After the successful run is submitted, the observer invokes `record-duplicate-scan` with the verification assignment ID. The scan receipt binds the frozen candidate, comparison corpus, observed run and report digests. The built-in analyzer searches exact blocks of at least four nonblank normalized lines across the governed source, test, infrastructure and generated text inventory. Findings include exact file and line ranges. The report identifies skipped assets and scope limits. A recognized source file with unsupported text encoding fails the run.

The exact suite-local IFX AA records a reasoned `review-duplicate` decision with the scan reference and finding ID. Register that architect under `agent/aa/ifx` or set the protected `cloneArchitect` grant field to the exact suite-local IFX component architect. A dismissal records why the matching behavior should remain separate. A local disposition identifies the component and corrective work. A proposal identifies the affected components for SA review.

The SA uses `decide-duplicate-proposal` with the exact proposal reference and rationale. An approval records the permitted components, dependencies, migration constraints and System Design disposition. A declined extraction retains the applicable debt obligation. Use a fresh independently observed scan and decision when the original classification changes.

Carry the current scan reference in `Receipts.duplicateScan` for protected acceptance and completion. The runtime verifies the recorded dispositions and applicable debt before those transitions and again at increment closure. Repeat the scan and affected reviews on candidate drift. Keep the scanner reports, decision evidence and run logs in the protected home.

## Roll out an approved IFX capability

1. Bind the SA's shared-extraction decision to the IFX producer's approved assignment and complete the producer through independent candidate verification.
2. The Scribe uses `publish-ifx-capability` with the decision, completed work revision and digest, artifact path and versioned capability address. The observer reads the authoritative Surface Area with `read-ifx-capability` and uses `observe-ifx-capability` against the exact publication.
3. The SA uses `guide-ifx-reuse` with the exact publication and availability references. The guidance identifies the existing scoped consumer architects. The PM uses `issue-ifx-migration` to bind one work item per approved component. Each migration binds the ticket and completed producer revision in its assignment.
4. The observer uses `record-ifx-migration` after independent verification and completion for each consumer. The Scribe uses `close-ifx-rollout` after reconciling all current observations. Work that depends on the rollout waits for that record.

## Release artifact verification

Stage the independently verified artifact descriptor in protected integration control and the exact artifact bytes at `evidence/release-artifact.bin`. The Scribe rechecks those bytes at acceptance and completion. A changed verified build requires fresh acceptance. For promotion, stage the protected authorization and exact bytes, then invoke the Scribe's `delivery` action with `command: promote-release`. Witness the same verified artifact at the external release boundary. The [delivery adapter procedure](../samples/delivery/README.md#release-artifact-verification) defines the protected inputs.

## Recovery and upgrades

Queueing an eligible assignment records its activation deadline from the adopted worker recovery policy. Capacity waits and host restarts preserve the deadline. Claims check the deadline before issuing a lease. The PM and supervisor observe deadlines through their independent service loops. An overdue or failed wake stays blocked for PM reconciliation and a fresh assignment. Count recovery attempts at requeue, including reissues under a different mailbox ID. The PM and designated owner can inspect the recorded outcomes and exhaustion in the recovery record. Use the assigned worker's mailbox read to retrieve the PM's durable nudges for the current execution. The PM records a due worker nudge once. A registered operation defers its progress check to the agreed time and still requires liveness.

The auditor independently checks for registered operations whose PM response deadline elapsed before the PM recorded the auditor's independent progress observation. The due poll and service heartbeats leave that evidence obligation open. An overdue check creates a durable CEO decision request bound to the assignment and PM generation. The supervisor verifies the same check is still overdue before placing an oversight hold, including when both services are sending heartbeats.

The supervisor records each oversight recovery attempt before an external replacement step and records its observed result outside the failing service. A repeated attempt ID returns the recorded attempt. Only one pending attempt is allowed per observed outage. The auditor supplies a reconciliation reference before releasing a hold with recorded attempts. An exhausted outage first requires a CEO decision. Executing and independently verifying an actual replacement still uses the installed suite's recovery procedure.

The CEO's first `init` records the suite, checkout, launch and runtime home in the private authority registry. Use one authorized `authorityHome` for the suite. The default is `~/.vc-framework-authority`. Re-run `init` on the adopted protected home to register an existing installation before dispatch. Resolve outstanding work before changing an address, and retain retired identities in the registry.

Keep the private runtime.db and delivery.db across process restarts. When upgrading, retain existing mailbox and journal records. Reconcile unbound messages and active assignments that lack approved owner or preservation evidence, including pre-upgrade clarification requests. Obtain the owner's decision in the protected journal for any unresolved legacy clarification and issue a fresh approved assignment before resuming work. Service heartbeats update two local rows without extending the event log. Read-only status and heartbeat polling verify the current snapshot. The independent auditor and protected work operations verify the full chain. Audit independently and retain an external record of trusted receipts. The hash chain detects local inconsistencies and cannot attest to a complete database replacement. The supervisor must track scheduled service heartbeats, protect the CEO alert route and monitor PM and auditor availability outside the command process. A lease timeout alone cannot establish Governance recovery coverage. Do not approve any unexercised case.

For a launch-preserving grant change, pause dispatch, reconcile all work and stop the host. Stage the approved replacement at next-grant.json in the protected home. The CEO invokes `rebind` with the exact file SHA-256 in `sha256`. Changes to [temporary document ownership](#temporary-document-ownership) also require the Scribe's confirmation. After the database commits the successor pin, the operator replaces grant.json with the staged bytes. An interruption between these steps leaves the old grant blocked. Finish the approved replacement before resuming. Keep the same suite, canonical root and launch. Repeat qualification and obtain fresh decisions. Prior assignments linked to a superseded qualification cannot run. Preserve them for reconciliation and issue fresh assignment IDs.
