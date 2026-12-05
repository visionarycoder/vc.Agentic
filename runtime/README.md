---
metadata-version: "1.0.0"
title: Local agent runtime
description: "Deploy the protected host, route requests and recover local execution."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# Local agent runtime

The [host](host.py) is a local command endpoint. An operator invokes it once per request under a dedicated OS account. SQLite serializes those invocations across processes. Idle workers need no process or inference call. The [service runner](service.md) schedules the supervisor, independent auditor and PM in separate processes with separate credentials. This endpoint does not expose a network listener.

## Install and register

1. Use the CEO launch grant and the [project initialization procedure](../.agents/skills/project-initialization/SKILL.md). Install the locked Agentic tree and Python 3.10 or later outside worker control. Build the [delivery adapter](../samples/delivery/README.md) and Governance validator from the approved baseline. Protect executables, dependencies, environment and operator inputs.
2. Configure one absolute `VC_RUNTIME_HOME` per suite outside all working trees. Set owner-only access (0700 on POSIX or an equivalent Windows ACL). Point every caller at the canonical protected checkout. Give the operator account exclusive filesystem write access. Keep databases, tokens and qualification exports out of Git.
3. Use [launch provisioning](service.md#launch) to generate the protected `grant.json` or supply the example below with every placeholder replaced. Use independent high-entropy credentials. Each operator value is lowercase SHA-256 of the corresponding UTF-8 token. Pass one original token as `VC_RUNTIME_TOKEN` through the trusted caller. Workers must have no access to this account or its files. An operator-controlled gateway must authenticate remote callers before mapping them to these credentials.
4. Invoke `python runtime/host.py init --suite <canonical-checkout>` as CEO. The suite ID must match framework.json. Repeat the same request safely after interruption. Register the durable intake pair and activate the Ifx writer through the Scribe as described below. Complete [qualification](qualification.md) before starting.
5. Run `python runtime/host.py start --suite <canonical-checkout>`. Submit command data with `--input <protected-request.json>`. A successful call prints JSON and exits zero. Treat any failure as requiring reconciliation before retry.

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

## Assign work at the correct gate

At `ready`, the PM may dispatch exact requests from the authenticated grant's `planning` map. Each stable ID binds a single `kind`, `to` and `message`. See the [launch example](service.md#launch). Send the ID alone, or supply the same recipient and instructions. Priority can affect ordering only. The host rejects any changed request or duplicate ID with superseded evidence. Reconcile the original and register a new ID after a change.

| Planning purpose | Authorized recipient |
| --- | --- |
| `discovery` | `agent/po` |
| `architecture` | `agent/ea`, `agent/sa`, `agent/aa/<component>`, `agent/devops-architect` or `agent/security-architect` |
| `verification-design` | `agent/ta` |
| `planning` | `agent/pm` |

These purposes all map to the `planning` work kind in the Governance lifecycle. All other assignments, including implementation and executable tests, require `planned`. The host binds the required gate and the PM decision to the assignment and rechecks them when claiming work, retrying and recording a result. When a claim discovers superseded queued work, the host blocks it for reconciliation.

For early design publication, list each approved Markdown path under `docs/business/`, `docs/design/`, `docs/adr/` or `docs/plan/` in `planningDocuments` and give its exact owner in `documents`. The owner must hold one of the roles above. Explicitly granted PO business documents remain available at readiness. Only the owner may propose a revision and only the Scribe publishes. Other publications require `planned`.

## Governed construction

In protected `construction`, key each plan by its assignment ID. Supply `owner`, `worker`, `kind`, `inputs` (path to digest), `surface` (the reviewed Surface Area input), `answers` (the five plan answers), and `paths` (path to `{op, sha256}`). Use `source` or `service` for `src/` and `test` for `tests/`. The leaf operations are `create`, `replace` and `delete` on UTF-8 content. Supply the starting digest or null for a new file. Route Markdown through the Scribe. Service plans also supply `contracts` (work ID to completed revision) and the resolved `publication` reference. Test plans supply `verifies`, the production work IDs under test. Map role aliases to the same underlying identity in protected `principals`.

1. The responsible AA or TA invokes `approve-plan` with `id` and `planSha256`. Compute the digest from the canonical JSON produced by the host's `encode` function.
2. The PM sends the approved assignment. The worker claims it and calls `write` with a unique effect `id`, the `assignment` ID, current `lease`, `path`, and `content` (null for delete). Repeat an identical request using the same ID while the lease remains valid. A denial blocks the originating assignment when its lease still matches and records a notice for the PM, Auditor and owner.
3. After completion, the PM calls `freeze-candidate` with the work ID. The host compares Git-tracked and nonignored untracked files against the dispatch baseline plus approved effects. Confirm the supporting inputs and complete linked test edits before freezing. Reconcile other checkout changes before proceeding.

### Independent verification and closure

The TA calls `approve-verification-plan` with a new `id`, frozen `candidate`, independent `worker` and `command` array whose executable is absolute. The PM sends that assignment with `verification` set to the candidate reference. The observer obtains the live dispatch via `verification-task`, runs [the controlled runner](verify_candidate.py) on a disposable copy under a separate test account, and stages its output as `verification/<id>.log` under the protected home. The observer submits the runner's result via `observe-verification`. After the Test Developer acknowledges the run, the TA calls `approve-verification` with the run ID and its observed `resultSha256`. A passing run yields the verification and TA approval references.

The PO, SA, EA and owning AA record their decisions using `review-candidate` with `candidate`, `outcome` and `evidenceSha256`. Add applicable specialist review addresses to `candidateReviewers` for each assignment. Stage their evidence under `reviews/<sha256>`. At acceptance, use the exact candidate for the LSI implementation and the controlled verification reference for the test. The `lsi` receipt is `lsi/<manifest-sha256>@1`. Candidate, execution, review and test log bytes are rechecked at acceptance and completion.

Register each increment's work IDs under `increments` in the grant. The auditor invokes `audit-debt` with the candidate reference and digest of `debt/<sha256>.json` containing `candidate` and a map of `findings`. Each finding specifies `priority`, `state` and the digest of retained evidence in `debt/<sha256>`. The SA can submit `justify-debt` on an exact P1 or P2, with its rationale, owner, risk, follow-up ticket and due increment. Only CEO `defer-debt` can authorize that justification digest. The PM requests the increment closure with the candidate, controlled test and approval references, and scan digest. The Scribe uses `close-increment` with the resulting PM request digest. The host rechecks the scan, deferrals, review and actual Scribe work completions.

## Host operations

| Caller | Command and protected request | Outcome |
| --- | --- | --- |
| CEO | init, start, pause, resume, stop, restart | Pause and stop prevent new work and acknowledgements. Start, resume and restart advance the generation and block prior running assignments for reconciliation. |
| CEO, PM or auditor | readiness | Verify the current development gate, decision digest, grant and holds without starting dispatch. Deployment and user acceptance are separate. |
| CEO or PM | overview | Inspect status, active hold, job IDs and states, and advisory decisions. Messages, results and leases remain private. |
| PM, auditor or supervisor | escalate with id and question | Open a durable decision request. Reuse the ID only for the identical question and sender. |
| CEO | decide with id and answer | Record an immutable response. A response cannot clear a hold, qualify the deployment, reassign work or authorize dispatch. |
| Any registered operator | status | Read counters, intake categories, reservations and agent activity. |
| PO | discover | After the ready decision, inspect the ontology and requirements intake categories. Read original inputs from the adopted suite and obtain actual intake receipts from the Scribe. |
| PM | send with id, to, message and optional priority, after and verification, or a registered planning ID | Enqueue by unique ID. A duplicate must match the original request. `after` holds work until each named assignment completes. Higher priorities run first, then earlier arrival. |
| Assigned actor | receive | Claim one eligible message and obtain its ID, execution, lease, deadline and body. |
| Assigned actor | ack or fail with id, lease and result | Persist the result or block the assignment. Expired or stale leases cannot complete work. |
| PM | run | Claim one eligible provider message, dispatch and record its answer. Run concurrently up to the global and per-provider limits. |
| PM or assignee | read with id | Inspect the saved assignment and result without exposing its lease. |
| PM and auditor | pulse | Report service liveness at the adopted heartbeat intervals. A pulse cannot extend a worker lease. |
| Supervisor | tick | Return expired IDs, block uncertain effects and pause on missing PM or auditor heartbeats. Schedule independently and route worker alerts to the PM and service alerts to the CEO. |
| PM | retry with id and reconciliation | After independently checking prior effects, requeue a blocked assignment within the retry limit. |
| Auditor | audit, hold with reason, release | Verify the chained log, pause execution or lift a hold. CEO resume is still required. |
| Document owner | propose with id, path, content and expected | Stage an owner-authorized Markdown revision. Supply the prior file digest or null for creation. |
| Scribe | publish with id | Check the owner proposal, replace the file in its existing directory and verify the digest. Retry the same ID after an uncertain write. |
| PM, auditor, owner or author | notices | Look up rejected effects requiring independent reconciliation. |
| Scribe | delivery with command and any required identifiers | Call the [Ifx journal bridge](../samples/delivery/README.md#protected-runtime-bridge) using protected evidence. Start with command init, then activate under an authorized handoff while stopped. |

For journal transitions the Scribe stages the exact request, control and evidence under exclusive operator access. Match the current scope and delivery digests. At readiness the Scribe can request or define work and advance registered planning items whose worker matches the grant. The journal adapter independently enforces transition, generation, integrity and integration checks. A protected request to record a blocked item can proceed under a hold. Assessment and confirmation of existing publication receipts are available at readiness.

Escalation and decision records remain available during holds. Keep their text free of sensitive details. A supervisor hold is visible in `overview` even if sending an alert failed. The operator must retain a separate route to the CEO for failures that prevent recording the alert.

Use the Ifx delivery journal for authoritative work transitions and portable publication receipts. The local mailbox records inference or manual responses only. A response never approves a work transition. Scribe file replacement provides a local read-back digest. Confirm portable revisions separately against the protected destination.

## Recovery and upgrades

The CEO's first `init` records the suite, checkout, launch and runtime home in `authority.db` in the private authority directory. The default is `~/.vc-framework-authority`. An installation can designate one absolute protected `authorityHome` outside the runtime and checkout. Every local caller for the suite uses that same registry. For an existing protected home, rerun `init` as CEO to register it before starting the upgraded runtime. Authenticate access from other machines through the same authority.

Keep the private runtime.db and delivery.db across process restarts. Service heartbeats update two local rows without extending the event log. Read-only status and heartbeat polling verify the current snapshot. The independent auditor and protected work operations verify the full chain. Audit independently and retain an external record of trusted receipts. The hash chain detects local inconsistencies and cannot attest to a complete database replacement. The supervisor must track scheduled service heartbeats, protect the CEO alert route and monitor PM and auditor availability outside the command process. A lease timeout alone cannot establish Governance recovery coverage. Do not approve any unexercised case.

For a launch-preserving grant change, pause dispatch, reconcile all obligations for addresses whose routing or credential changes, and stop the host. Stage the approved replacement at next-grant.json in the protected home. The CEO invokes `rebind` with the exact file SHA-256 in `sha256`. After the database commits the successor pin, the operator replaces grant.json with the staged bytes. An interruption between these steps leaves the old grant blocked. Complete the approved replacement before resuming. Keep the same suite, canonical root, launch and authority directory. Retiring an address removes its route and credential permanently. Repeat qualification and obtain fresh decisions. Preserve superseded assignments for reconciliation and issue fresh IDs.
