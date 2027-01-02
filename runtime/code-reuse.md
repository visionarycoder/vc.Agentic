---
metadata-version: "1.0.0"
title: "Code reuse orchestration"
description: "Proposed assignment, reservation, admission and verification procedures for a protected suite."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2027-01-01"
---

# Code reuse orchestration

An agent must discover existing behavior before it drafts a method. Only a qualified host may persist a checked change. These requirements apply to protected delivery under the adopted duplicate prevention policy. They cover production, test, infrastructure, scripts, templates, generated output, corrections and delegated work. The procedure defines future runtime behavior. The action names below identify Lingua operations. They do not register host commands.

## Authority and compatibility

| Reviewed input | Responsibility |
|---|---|
| [Governance 0.9.0](https://github.com/visionarycoder/vc.Governance/blob/54fc40ab2799498792914058e01211ab0d72a4b7/docs/software-delivery-governance/workflows/clone-detection.md) | DP-01 through DP-12 govern decisions, independent verification, debt and closure. |
| [Lingua 0.12.0](https://github.com/visionarycoder/vc.Lingua/blob/034030162263b8f83e0c8f2d9ccd66f0eaf3f42a/docs/code-reuse-protocol.md) | The [action table](https://github.com/visionarycoder/vc.Lingua/blob/034030162263b8f83e0c8f2d9ccd66f0eaf3f42a/ontology/software/contracts/code-reuse-v1.yaml) defines subjects, field order, outcomes and errors. |
| [Ifx technical contracts](https://github.com/visionarycoder/vc.Ifx/blob/12eba0226c5d5a21015823ccf81cf60060fd43c2/docs/architecture/code-reuse-contracts.md) | Proposed compiler, embedding, discovery and storage operations supply evidence. They cannot issue permission. |
| [Protected host](README.md#governed-construction) and [service roles](service.md#scheduling) | Agentic coordinates identities, assignments, decisions, effects and recovery. Framework distributes the compatible set. |

**AR-01.** Resolve the exact revisions and digests from the suite's adopted release. Verify the full contract table and protocol alongside the grammar, error catalog and Wire mappings. The [bundled validator pin](../tools/lingua_validate/spec/PIN.json) predates these actions. The existing [line scanner](scan_duplicates.py) detects exact multiline matches. Neither that scanner nor a successful notification proves semantic coverage or write isolation. A deployment missing any required operation, independent observation or enforcement must deny managed implementation. Keep authorized planning, isolated qualification and diagnosis available. No fallback to prompt-only checks, plain text approval or the old write route is permitted.

### Current comparison boundary

The [scanner](scan_duplicates.py) selects the source inventory and emits version 1 findings. The [text comparison library](text_blocks.py) operates only on supplied inputs. It returns repeated blocks and original line ranges. The [review workflow](clone_review.py) validates the report against the candidate and the independent assignment. The protected host retains decision authority. A matching block can justify review. An empty report grants no write permission.

Keep the analyzer fingerprint current when the library changes. Recompute affected scan evidence even when the report format stays the same. The four-line comparison remains an exact-text diagnostic. It does not implement the proposed intent search or reservation protocol.

## Join or resume a session

**AR-02.** Each adapter must bind the installed build and mode, authenticated principal, canonical mailbox and aliases, contributor lineage, suite, protected host, PM generation, work item, assignment, execution and permitted operations. Resolve the repository, worktree, pinned inputs and permitted paths through that host. Verify the same binding at startup, resume, compaction, delegation, reconnect and immediately before each effect. Run one authority per suite across machines. A remote adapter uses an authenticated gateway to the operator. It must never open the host's database or receive operator credentials.

| Harness | How the operator supplies the instructions | Required recovery behavior |
|---|---|---|
| Codex | Adopted AGENTS.md and startup guidance | After compaction, reload the pending receipt and live reservation before drafting again. |
| Hermes Agent | Trusted session instructions with the adopted AGENTS.md and work reference | After chat reset, recover the canonical pending request and original Wire bytes from the host. |
| GitHub Copilot | Repository instructions or explicit operator handoff | Qualify CLI, IDE and cloud modes separately. Resolve checkout-relative paths and deny unmediated edits in each mode. |
| Claude Code | CLAUDE.md and its adopted AGENTS.md | Resolve delegation to the actual principal. A child cannot inherit a parent's lease or grant. |
| OpenCode | Workspace AGENTS.md or explicit handoff | Rebind on workspace changes. Require fresh comparison for a different tree. |

The same conditions apply to other deployed harnesses. Provider configuration, instruction discovery and an authenticated adapter are different capabilities. A working model request does not qualify a harness. A prompt may describe the procedure. The operator must isolate workspace permissions independently of the prompt.

**AR-03.** Use the adopted Wire grammar and [action examples](https://github.com/visionarycoder/vc.Lingua/blob/034030162263b8f83e0c8f2d9ccd66f0eaf3f42a/docs/code-reuse-actions.md). The host binds the actor independently of the envelope. Keep one durable request identity per suite, canonical sender and message ID. Persist the exact request, trusted sequence, context, correlation, effect reference and terminal reply outside worker control. Human renderings are for inspection only. A delivery acknowledgement leaves the request pending. A blocked report retains its hold. A rejection produces no domain mutation. Only the matching authenticated grant report can lead to consumption.

On timeout or lost delivery, look up the original request first. Under the same verified identity, retransmit identical bytes with the same ID only to recover the outcome. A changed request under that ID returns E102. Changed inputs after rejection require new evidence and a new ID. Quarantine forged, wrong-recipient, conflicting or uncorrelated reports. A replay recovers evidence and never renews authority.

## From assignment to application

**AR-04.** The PM verifies the approved planning scope, increment review and current ownership. No implementation dispatch starts before the planned decision. During authorized read-only planning the worker breaks the request into independently reusable behaviors and links the search evidence to the five plan answers. The authorized architect approves the exact plan. Keep normal assignment, role, test independence, contract publication and integrity checks in force.

Search the intent representation before source exists. Include the Surface Area, approved contracts and plans, dependencies, pending work and live reservations. For each accessible candidate, return its repository and immutable revision, project, repository-relative folder and file, full namespace, containing type, symbol, signature, build context, source span and digest where applicable. The worker must resolve the occurrence against its authorized snapshot and verify the digest before relying on the result. Preserve all locations and exact zero-match receipts. A missing required location blocks clearance.

| Message | Actor and action | Required next decision |
|---|---|---|
| CR-01 RegisterIntent | Worker submits one behavior with the approved contract, scope, expected results, errors, effects and dependency revisions. | Obtain a durable registration and intent representation. Material unknowns go to the accountable owner. No source is required. |
| CR-02 SearchIntent | Worker requests the complete comparison of accepted and provisional behavior, contracts, symbols and current claims. | A clear receipt supports planning. Review goes to CR-06. A conflict waits for a durable claim change and a fresh search. Unavailable coverage blocks progress. |
| CR-03 ReserveCapability | After plan approval, the host serializes search and reservation against the current view. | Only the confirmed holder can draft an isolated proposal for that scope. No lease authorizes persistence. |
| CR-04 ReleaseReservation | Holder releases a live reservation on completion, cancellation or supersession. | End the lease, revoke unused grants and wake affected waiters after reconciliation. Release cannot erase evidence or lift a finding. |
| CR-05 CompareImplementation | Holder submits the entire immutable proposed result. The host independently derives observed intent from source and requests source, exact, structural and behavior comparisons. | Clear evidence applies only to the exact candidate. A match invokes CR-06. Drift requires new registration and plan review. Retain all signals when both occur. |
| CR-06 ReportDuplicate | Authorized reporter binds the evidence to the affected intent or occurrence, work and baseline. | The host opens or links a finding and holds the affected behavior. No source score is invented for a pre-draft match. |
| CR-07 ResolveDuplicate | Independent decision owners record the scoped disposition and approval. | Verify the release conditions below. A decision alone grants no write. |
| CR-08 AuthorizeWrite | Holder requests admission for the checked candidate. Only the protected host can issue the bounded grant. | Revalidate at consumption. A held report, acknowledgement or missing approval conveys no grant. |
| CR-09 IndexImplementation | Authorized maintainer stages current occurrences and their complete representations. | Keep changes provisional and visible to competing searches. Require independent reconciliation. |
| CR-10 ReconcileIndex | Independent reconciler compares a sealed generation to an independently obtained inventory. | Only current verified readiness permits host activation. Divergence retains a hold. |
| CR-11 InvalidateIndexEntry | Authorized maintainer withdraws obsolete live bindings on a superseding event. | Invalidate dependent decisions immediately. For replacement, withdrawal precedes CR-09. Deletion needs no replacement. |

The message numbers identify contracts. Event order follows prerequisites. For example, a worker that discovers an existing method can stop after search, report the match and reserve only a permitted integration change after review.

### Reservation and concurrency

**AR-05.** A mailbox lease identifies a running assignment. A capability reservation excludes competing implementations of the same behavior. A writer fence rejects superseded maintainers. A write grant covers one exact change. The controls are independent of provider token budgets and each other.

The host orders overlapping requests by durable acceptance sequence. Within the serialized decision, recheck the search basis, provisional work and active claim revision. Include differently named methods, shared fragments and overlapping scopes on other branches. An unresolved match takes precedence over a competing claim. Persist the claim before returning success. Never rely on equality of paths, hashes or intent wording alone. Deny clearance when overlap cannot be assessed.

Bind the reservation to the actual principal, execution, work, scoped behavior, baseline, generation, sequence and validity interval. The start is inclusive and expiry exclusive under the host clock. An assignment heartbeat cannot extend this interval. Where the change covers multiple behaviors, verify every required claim together before drafting or applying it. Release partial acquisitions before waiting to prevent circular waits. Recheck after each applicable view change. Quiesce in-flight effects before release. On expiry, fence prior work and require a fresh search. Waiters sleep on a durable dependency with a wake deadline. A wake event permits another search, never automatic inheritance.

### Write boundary

**AR-06.** Give a worker read-only managed inputs and an isolated proposal area. No direct editor, shell, generator, subprocess, alternate checkout, Git staging or protected-ref route may bypass the host. Compare complete resulting bodies, related files, generated output and earlier edits together. Include originals and both endpoints for moves. Require valid locator, model and coverage evidence. The host must withhold any mutation while comparison is incomplete.

Bind admission to the actor, PM and execution generations, assignment, plan, required approvals, reservations, scopes, expected paths and operations, base and result digests, comparison receipt, index and claim revisions, policy and expiry. At the actual write, verify all bindings again and reject new holds. A changed byte, new overlapping claim, revoked execution, expired grant or stale comparison requires new checks. The current single-path write interface cannot by itself certify an entire multi-file proposal.

**AR-07.** Record the intended effect durably before applying checked bytes. Serialize consumption by grant and effect ID. Consume a grant once. Apply the complete checked set, independently read the actual bytes and compare the resulting digest. Record the result and durable source event before admitting conflicting work. Fence the affected scope immediately until [index maintenance](index-maintenance.md) confirms current provisional coverage. A failed or interrupted set cannot become an accepted partial result.

If a crash separates source mutation from its receipt, compare the protected before and after manifests and journal. For unchanged inputs with no effect, reconcile the attempt before fresh authorization. For an exact completed result, complete only missing records and indexing under the original effect identity. For a partial, conflicting or unknown result, quarantine it and alert the PM and Governance Auditor. Never reapply blindly or overwrite unrelated work. An unauthorized effect follows the P0 integrity route.

## Resolution and independent verification

**AR-08.** Preserve the original behavior, candidate revisions, signals and evidence. The component architect evaluates behavior. The independent suite-local IFX Application Architect records the finding assessment. The Solution Architect decides cross-component scope and dependencies. The PM records corrective work and pauses affected assignments. Existing [clone review](README.md#independent-duplicate-analysis) records are inputs. A local finding or an approved proposal alone is insufficient to prove a disposition.

If a match first appears after application, the observer alerts the authorized reporter for CR-06. The host freezes affected delivery before promotion. Keep the provisional occurrence visible as a conflict. Preserve the original tree and evidence. The PM assigns a separate corrective scope under the approved disposition. Run discovery, reservation, comparison and admission for the correction while dependent work remains on hold. Never delete or overwrite a contributor's work automatically. Require independent confirmation of the corrected inventory and behavior before releasing the hold.

| Decision | Work the host may admit after fresh checks |
|---|---|
| Reuse | An authorized call to the published contract or owner-local method. Reject another body. |
| Extend | Only the approved uncovered behavior or compatible extension at the owner. Verify preserved caller behavior. |
| Consolidate | The assigned correction and verified migration. Keep dependent work on hold until the approved callers move and obsolete copies are removed. |
| Distinct | Only the reviewed independent rule under the exact evidence and ownership. Reopen on material change. |

A rejected IFX extraction does not dismiss the original finding. Never permit a private handler call, an illegal dependency or relocation of business behavior to technical infrastructure. The PM resumes affected work only after evidence, release conditions and remaining holds are reconciled. Unrelated eligible work may proceed. Legacy debt deferral cannot permit an additional copy.

**AR-09.** After each package, correction and prospective integration, the PM binds the exact candidate and comparison baseline. The Test Architect defines the verification plan. Independent Test Developers execute it under controlled observation. Require an independent suite-wide comparison, including successful zero-match receipts, migration and regression evidence. Check actual identities and contributor lineage across aliases, delegations, restarts and harnesses. Reject contributor verification and self-disposition. The auditor confirms observations. The Scribe records authorized decisions. The host blocks acceptance, promotion, merge and closure on stale or missing evidence. Verify the integrated tree against the approved result before promoting provisional entries to accepted reuse targets.

[Qualification criteria](code-reuse-qualification.md) define the evidence needed to enable this procedure.
