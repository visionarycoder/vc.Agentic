---
metadata-version: "1.0.0"
title: "Index maintenance assignments and recovery"
description: "Proposed operator requirements for index initialization, change capture, protected publication and reconciliation."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-29"
---

# Index maintenance assignments and recovery

This proposal defines how the protected runtime coordinates the [Ifx index contracts](https://github.com/visionarycoder/vc.Ifx/blob/12eba0226c5d5a21015823ccf81cf60060fd43c2/docs/architecture/code-reuse-index.md) for [code reuse](code-reuse.md). The assignments below describe responsibilities under the authorized launch. They introduce no executable command, operator credential or automatic permission.

## Assignment boundaries

**AR-10.** Use one protected home, one host authority and one ordered change history per suite. Keep the [existing service loops](service.md#scheduling) independent. Assign maintenance work through protected identities and durable mailboxes. An agent can run a deterministic task without a model session. A model's response cannot establish coverage, approve a decision or publish a generation.

| Function | Authorized output | Separation |
|---|---|---|
| Change observer | Inventory evidence, path changes, source events and detected gaps | No managed source mutation, vector edits or publication. Keep qualification observation independent from the activity being evaluated. |
| Index maintainer | Extracted occurrences, prepared representations, staged bindings, withdrawals and checkpoint receipts | Narrow fenced scope. Cannot change managed source, certify its own results or switch the active generation. |
| Independent reconciler | Differences and a readiness report for one sealed manifest and source watermark | Obtain the inventory independently. No staging edits, source contribution, self-review or publication. |
| Protected host | Admission checks, writer fences, ordered effect journal, publication and revocation under the approved authority | No substitution for independent evidence or architectural decisions. |
| PM and Scribe | PM schedules authorized work and dependencies. Scribe records authorized changes to governed records. | Neither the scheduler nor the publication mechanism decides technical equivalence. |
| Supervisor and Governance Auditor | Independent liveness monitoring, recovery escalation and observation of control outcomes | Maintain separate credentials and routes when PM dispatch is unavailable. Do not approve implementation. |

A maintainer may update only derived technical state. Findings, corrective work, approvals and Surface Area records retain their existing owners and Scribe route. Restrict source, prompts, embeddings, caches, logs and backups to the approved trust partition. Return only an opaque review reference for a protected match. Never distribute live leases, databases, credentials or private vectors as portable Git records.

## Initialization order

**AR-11.** The operator records the exact release and role bindings before any activation. Bind suite and repository identities, protected snapshot roots, all active workspaces, build contexts, accepted and provisional sources, profile revisions, approved inference destinations, schema and storage capabilities, required languages and exclusion evidence. Verify manifest digests, dimensions, tokenizer compatibility, source mapping, available capacity and rollback inputs. Validate both the complete Lingua action table and the selected Wire mappings. Installation and distribution belong to Framework.

1. Provision the stopped host with the authorized launch and separate principals. Register task scope, stream identity, checkpoint, fence, heartbeat period, expiry, retry bound, wake deadline, maximum lag, full reconciliation cadence, retention, backup target and escalation destination. An absent required value prevents readiness. Repeated provisioning with unchanged inputs preserves identities, grants, positions and receipts.
2. Exercise the complete candidate in an isolated qualification environment. During authorized bootstrap and maintenance keep developer writes disabled. Establish supervisor and auditor coverage before granting maintenance effects. Activate the change observer before the first inventory. Resume from the last verified checkpoint or create the initial watermark.
3. Initialize the store idempotently. Capture a stable baseline and stage it in inventory order on a separate import stream. Include all registered repositories, branches, worktrees, authorized overlays, tests, scripts, templates, infrastructure and generated sources. Report exclusions and missing contexts explicitly. Create separate intent and source sets for each executable occurrence. A pending reservation supplies intent only.
4. Replay changes after the watermark to a fixed cutover position. Compare the initial inventory against itself and record legacy groups without exempting additional copies. Seal the candidate generation. The independent reconciler compares the source inventory, both representations, profile compatibility, locations, payload digests, checkpoint and counts. Matching counts alone are insufficient.
5. The host rechecks current authority, absence of gaps, publication revision, manifest, fence and independent report before one atomic switch. A changed watermark requires renewed reconciliation. An empty generation requires proof of an empty inventory. Keep the previous complete view for recovery under the retention policy.
6. Confirm current qualification, registration and readiness. Activate ordinary work only under the authorized service sequence. Planning and implementation retain separate gates. The first developer session must read the current host state. No session creates another index authority from a checkout.

## Continuous operation

**AR-12.** Immediately mark affected scope pending when a managed write begins or an external change is observed. The host assigns an immutable source event with stream, sequence, event ID, source lineage, change ID, effect ID if applicable, before and after digests, expected checkpoint and writer fence. Capture the effective baseline, dependency and profile revisions. Compare actual inputs before admission to detect missed notifications. Reject unobserved changes and quarantine unauthorized effects. Detection of an external edit cannot retroactively authorize it.

| Event | Maintainer response | Release condition |
|---|---|---|
| New or corrected body | Prepare complete source and observed intent evidence from actual bytes. Stage the occurrence under CR-09. | Both complete sets match the verified source and active profile. |
| Replacement, move or rename | Withdraw the old bindings through CR-11 before CR-09. Resolve all changed locations, symbols, generated outputs and callers. | One current binding per occurrence. Verified identical inputs may reuse vector bytes. No stale path remains live. |
| Delete, revert, abandon or retire a branch | Withdraw obsolete occurrences and end obsolete claims through the host. Restore only what the resulting inventory contains. | Both obsolete vector kinds disappear from live search. Authorized historical evidence remains resolvable. |
| Change a contract, documentation, target, symbol, reference or generator | Recompute affected identities and descriptions even when method bytes match. | Reconcile the dependency closure. Unbounded impact suspends clearance for the entire affected partition. |
| Create, expire or release a reservation | The host advances the claim view and invalidates affected search receipts. | Fresh search sees the correct holder or absence of a holder. No accepted method is created by a claim. |
| Merge, rebase or switch worktrees | Recompute the comparison basis and reconcile all affected overlays and parallel work. | An independent scan covers the actual prospective result. Recheck the integrated digest before promotion. |
| Change an analyzer, embedding model, tokenizer, schema, policy or adapter | Stage a compatible replacement separately. Keep incompatible vector spaces isolated. | Independent qualification and a current CR-10 report precede activation. |

For a change affecting several occurrences, bind a fixed ordered child list to the parent. Commit each child effect and its checkpoint together. Advance the parent only after the last child succeeds. Deduplicate by stream, event ID and digest independently of message retries. Changed reuse of an event ID stops the stream. Reject obsolete writer fences and out-of-order positions. Replay only missing effects. Keep provisional work visible to competing searches throughout the change. A gap cannot appear as an empty search result.

**AR-13.** Require CR-10 before activation, at startup, after gaps or restores, before integration and at the configured full comparison interval. Check revision currency at every admission. Publish a health record containing the expected and observed stream positions, oldest pending event, lag, heartbeat, lease and fence, active and staged revisions, failed effects, missing bindings, orphan counts, profile drift and last independent report. Keep sensitive details inside the protected home. A bounded healthy scope may continue only when the host proves isolation from failed work.

## Recovery and handoff

**AR-14.** Use the adopted recovery policy for deadlines and escalation. Measure leases on the protected clock. Use the existing event queue and wake records. A missing service, expired fence, incompatible profile, exceeded lag, evidence outage or unknown effect suspends affected writes. No retry resets the original intervention deadline.

- On missed heartbeat, the supervisor records the fault and invalidates the old execution and fence before replacement. The designated authority assigns one successor. Reject late results and renew no expired authority. A reconciler failure leaves staged content unpublished.
- On restart, recover the durable request and effect receipts. Resolve actual worktree and store digests before dispatch. A completed mutation with a missing acknowledgement requires receipt recovery only. For a partial result isolate the affected state, preserve the evidence and follow approved correction. Exhausted retries alert the PM and auditor. Supervisor or auditor loss follows the independent CEO escalation path.
- On publication failure, readers see the prior complete generation or the new complete generation. Hold newer affected scope until its coverage is current. If a backup is required, verify the artifact and data pair, replay intervening events, compare against current source and obtain fresh readiness. Never restore live authority from an archive.
- On a planned stop, suspend new admission, reconcile in-flight effects, end live claims, record checkpoints and revoke outgoing write authority before handoff. Keep independent monitoring active until the stop is confirmed. A disconnected client may retain only its permitted isolated proposal. It cannot change canonical claims, decisions or source.

The [qualification cases](code-reuse-qualification.md) require observed recovery outcomes before a consuming suite can rely on these procedures.
