---
metadata-version: "1.0.0"
title: "Suite delivery adapter"
description: "Build and exercise a single-writer delivery adapter with adopted Governance and Ifx assemblies."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-16"
---

# Suite delivery adapter

This reference CLI connects the work rules and delivery checks introduced in Governance 2.14 and retained in the 0.x development baseline to the Ifx SQLite revision journal with generation fencing. Use the [suite's adopted revisions](../../AGENTS.md#working-on-a-governed-assignment). The consuming suite owns the deployed writer and protected evidence. Build against approved Release assemblies using .NET 10. From the Agentic root run the following commands with absolute paths.

```text
dotnet build samples/delivery/Delivery.csproj -c Release -p:IfxAssembly=<Ifx.dll> -p:GovernanceAssembly=<GovernanceValidator.dll>
python tests/delivery_smoke.py <Governance checkout>
```

Use the same Governance revision for the binary and templates. The fixture creates a temporary SQLite database and synthetic observations, invokes separate processes, checks both validators and exercises assignment, publication dependencies, rejection, interruption and recovery. This does not qualify a live suite.

## Journal and policy interfaces

The delivery CLI selects the Ifx SQLite journal and the Governance policy. The
Python host supplies the protected inputs and serializes writer operations.
The CLR delivery code depends on two interfaces:

| Interface | Contract |
| --- | --- |
| IDeliveryJournal | Use the exact record address, expected revision, request ID, serialized content, and SHA-256. A fenced commit verifies the PM generation and revision atomically. Replay returns the original receipt for the same request and bytes. A conflict blocks the write. A legacy acknowledgement confirms the next pending request and carries no portable publication proof. Verified confirmation binds the receipt to the destination revision and matching readback digest. |
| IDeliveryPolicy | Resolve the allowed transition, receipt requirements, notification recipient, readiness gate, and verified integrity manifest using the approved Governance rules. Reject a conflict before the journal write. |

The interfaces preserve the command responses, receipt field order, database,
and recovery procedure. The host still validates the active grant, dispatch
identity, lease, and evidence before requesting an effect. A failed or
interrupted command requires reconciliation by request ID and original digest
before retry. Review and confirmation roles remain independent of the writer.

The default adapter requires .NET 10, the adopted Ifx and Governance assemblies,
and the SQLite dependencies declared in Delivery.csproj. The Python host
requires its supported Python runtime. Agentic role guides use neither adapter.

Run the isolated conformance fixture with the .NET 10 SDK:

```text
dotnet run --project tests/delivery-ports/DeliveryPorts.csproj --configuration Release
```

The fixture compiles the delivery core with test implementations and uses only
in-memory records. The protected CLI always selects the installed adapters
described above. To adopt a future implementation, build and test the two
interfaces, verify journal migration and recovery in an isolated suite, and
obtain a new protected configuration and the required qualification. The
operator binds the new delivery assembly digest to the approved deployment.

## Adopt in a consuming suite

Assign the authorized runtime host as the durable state operator during project initialization. Record the suite identity, the protected SQLite location, the deployment owner and the authority handoff decision. Keep the database and credentials host-local. Workers submit authenticated operations to the host. The CEO authorizes host handoff, the PM owns dispatch decisions, and the Scribe applies accepted status changes.

Before enabling normal dispatch, run the full adopted qualification table against the deployed host. Record the independent Q50â€“Q53 observations for competing authority, interruption and retry, portable history validation, and recovery. The fixture here verifies a storage mechanism and reference adapter. The suite owns the actual qualification and readiness decision.

## Host contract

Run only inside the protected Scribe process boundary. Serialize all commands for one suite, including grant and dependency changes. Never expose the executable, database, control path or writable evidence to workers. The suite host authenticates dispatch, resolves ownership and contributor lineage, checks the active PM generation, classifies work and verifies every decision against independent sources immediately before each action. Stop if controls are unavailable. Use the existing [qualification and recovery procedures](../../.agents/skills/harness-qualification/SKILL.md).

Invoke `dotnet samples/delivery/bin/Release/net10.0/Delivery.dll` with the arguments below.

| Arguments | Effect |
| --- | --- |
| `init DB SUITE LAUNCH` | Under the CEO grant, initialize one database per suite and register ontology and discovery intake for the PO. Repeat the identical command after interruption. |
| `activate DB SUITE LAUNCH EXPECTED_GENERATION` | Under an authorized handoff, advance the private PM generation. Zero expects an uninitialized fence. |
| `generation DB SUITE LAUNCH` | Read the durable generation under the matching suite and launch. |
| `gate STAGE SCOPE DELIVERY` | Check ready, planned, integrated or closed structure using the adopted validator. |
| `integrity MANIFEST` | Check LSI consistency, including legitimate working and blocked manifests. |
| `advance DB REQUEST CONTROL EVIDENCE` | Check the requested action against independently supplied observation, work rules, live dependency revisions and applicable frozen records. Store the transition and notification atomically. |
| `read DB work/ID` | Return the current receipt or null. |
| `assignment DB SUITE LAUNCH ID` | Resolve the approved assignment and current prerequisite revisions in the protected runtime. |
| `publish-contract DB OBSERVATION ARTIFACT` | Record immutable publication proof for approved contract bytes independently retrieved by the protected observer. |
| `promote-release DB OBSERVATION ARTIFACT` | Resolve the current completed integration and verify the selected artifact bytes before recording promotion evidence for an authorized target. |
| `assess DB ID ...` | Report dependency readiness in the supplied PO priority order. PM still checks grants, capacity and risk. Assignment rechecks the dependencies. |
| `next DB` | Read the oldest pending receipt including its destination. |
| `confirm DB REQUEST_ID` | Legacy acknowledgement without a destination revision; not portable publication evidence. |
| `confirm-at DB REQUEST_ID DESTINATION_REVISION SHA256` | Atomically store the independently verified publication revision and committed digest. |
| `publication-revision DB REQUEST_ID` | Read the durable destination reference or null. |
| `history DB ADDRESS` | Read validated revisions in order. |
| `restore-portable NEW_DB PLAN SUITE REVISION PLAN_SHA256 [ARTIFACT_DIRECTORY]` | Verify artifacts and causal replay, then publish a complete read-only projection at a new database path. |

### Protected runtime bridge

Set `delivery` in the host grant to the absolute path of the trusted, deployed `Delivery.dll` outside the suite checkout. Install the complete build output with its dependencies. The [Scribe bridge](../../runtime/delivery.py) accepts the host's `delivery` operation with a JSON payload such as `{"command":"init"}`. The protected operator supplies these records under the private runtime home. Keep records immutable during an operation.

| Command | Protected input |
| --- | --- |
| `init` | Grant fields `suiteId` and `launch`. The journal is `delivery.db`. Repeat after interruption to complete both intake records. |
| `activate` | After authorized handoff and reconciliation, stage `handoff.json` containing matching `suiteId`, `launch` and integer `expectedGeneration`. Remove it after reconciliation. |
| `stage-transition` | Retain the exact protected `request.json`, independently sourced `control.json` and frozen transition evidence before applying the journal change. |
| `pending-transitions` | Read staged requests in intake order and recover a staging receipt after an interrupted reply. |
| `apply-transition` | Submit the exact staging `receipt`. The host rechecks current authority and applies the retained input. |
| `advance` | Apply an unstaged request through the original immediate path. A staged request uses its exact retained receipt. |
| `publish-contract` | Stage the protected `contract-publication.json` and independently retrieved `contract-artifact.bin` after validating the build grant and the destination. |
| `promote-release` | Stage the protected `release-promotion.json` and the selected artifact at `evidence/release-artifact.bin`. |
| `confirm-at` | Stage `publication.json` with `requestId`, `destinationRevision` and `sha256` together with independently retrieved record bytes at `published/<sha256>`. |

Use `next` and `generation` without arguments. Supply `address` for `read` and `history`, `requestId` for `publication-revision` or a list of `items` for `assess`. Responses carry the adapter output under `result`. Mutation payloads accept only the command name. Following a timeout or crash, reconcile the journal and host audit independently before retrying. Their commits are separate.

A staged request ID binds the request, control and evidence bytes to the host grant and writer generation. The Scribe can replay an applied receipt without adding a journal event. If a writer has been replaced after the journal committed and before the host recorded the result, `apply-transition` returns the historical receipt with `requiresReconciliation` set. The pending intake shows `reconcile` so the Scribe and PM can reconcile host effects before resuming work. An uncommitted request from the former generation remains in the intake history and needs a new request under current authority.

### Assignment scope

On Assigned, the protected observation service sets the Control Assignment object. Its outcome is the approved expected result and owner is the canonical address of the approving owner. Include messageSha256 for the exact UTF-8 dispatch instructions, planSha256 for the approved plan revision named by the plan receipt, inputs mapping authoritative address@revision references to their hashes, and markdown mapping exact paths to the permitted create or update operations. The inputs and markdown objects can be empty when the scope needs neither. For an Application Architect, component carries the exact registered component ID, including every slug segment.

Include a preserve object mapping behavior IDs to an expected observation and an approved TA verification criterion reference. Use an empty object when the approval identifies no applicable behaviors to preserve. At Accepted, supply a protected `Receipts["preserve/<id>"]` reference for the independent evidence against the approved baseline and the frozen candidate. Carry those same receipts through Completed.

Before In Progress, the assigned worker uses confirm-assignment with the digest returned by receive and confirms the approved outcome and behavior IDs. The Scribe resolves the confirmation receipt, includes it in Control Receipts, and supplies the same work item, worker, plan and execution. A blocked item or changed plan requires reconciliation and a newly approved assignment.

### Contract publication

For a contract intended for publication, set `ContractArtifact` on the protected Accepted control and carry the identical value through Completed. Use the assigned component AA address as `Owner`, the resolved `approvals` and `independentVerification` receipts as `Approval` and `Verification`, the canonical artifact address@revision as `Artifact`, and the approved package `Version`, `SourceRevision` and lowercase `Sha256` digest. The observer authenticates the owner and TA decisions for those artifact bytes and the frozen producer candidate.

After the authorized build publishes the artifact, use `publish-contract` with those exact readback bytes. The observation carries `Suite`, `Launch`, the current `Generation`, `Producer` work ID, `ProducerRevision` and `ProducerSha256` from the current Completed receipt, immutable `Retrieval` location, and revision-pinned `PublishGrant` and `Readback` references. The adapter compares the record and raw bytes with the accepted authorization and commits one proof per immutable artifact revision. A retry with identical inputs returns the same proof while the producer remains current.

For a service, declare its own contract and its called contracts as exact completed producer work revisions in `Dependencies`. Carry `ContractPublications` mapping those producer IDs to the resulting publication receipt addresses and revisions on each active transition. Set `Receipts["publication"]` to the service's own contract proof, whose owning AA must match the service assignment owner. Include each published artifact address@revision and digest in the immutable Assigned `inputs`. Assignment resolution and transition handling verify these bindings against the current producer and proof. Reconcile and reassign older service records without these bindings before use. Complete or adopt an approved producer artifact before publication, and leave a supported producer revision current when publishing a compatible replacement under separate work.

### Release artifact verification

At integration acceptance, the protected observer resolves the independent build of the frozen candidate. Stage `ReleaseArtifact` in the Accepted control with the exact revision-pinned `Artifact` and lowercase `Sha256`. Stage the independently retrieved bytes at `evidence/release-artifact.bin`. Carry the same descriptor into Completed. The adapter checks the actual bytes at both transitions and on replay. A legacy accepted record without that binding requires fresh review and acceptance.

For promotion, independently resolve the PM's release authorization and the approved target. The protected observation contains `Suite`, `Launch`, `Generation`, `Item`, `CompletedRevision`, `CompletedSha256`, `Candidate`, `Artifact`, `ArtifactSha256`, `Target`, and `Authorization`. The adapter resolves the current completed work revision and checks its candidate, artifact binding and actual selected bytes before recording the immutable proof for that artifact and target. An identical retry rechecks the bytes and returns the same record. The deployed operator uses the verified immutable artifact under the authorized grant and records actual deployment and health evidence.

If the integration dependency graph includes completed work with a `migration` receipt, the observation must include `MigrationProofs` mapping each such work ID to its exact receipt. Use the [protected host migration checks](../../runtime/README.md#schema-migration-rehearsal) to verify selected script bytes and independent rehearsal for the actual target before the promotion commit.

### Transition evidence

Use the exact field names from [Transition](Transition.cs) and [Control](Control.cs). The protected host supplies the control record separately. RequestHash is lowercase SHA-256 of the exact request bytes. Generation is a revision reference such as `pm@1`, derived from the durable generation returned by `activate`. Init and portable replay never activate a writer. An authorized host calls activate after verifying exclusive ownership and completing reconciliation. A stale request is rejected even when its request and control observations agree. The generation is checked again inside the transition transaction. Dependencies map work IDs to completed revisions. Expected is the current revision or zero for creation. Use one unique request ID per mutation. Record the active worker execution at assignment and rotate on reassignment. The PM records acceptance only after independently verified decisions.

For planning assignments the protected control record carries `PlanningPurpose` from the registered grant. Architecture and verification design require a `design` receipt from assignment onward. The runtime passes the authenticated suite root on journal advances so the adapter can read the published ontology while the approval and scope records stay in protected evidence.

The evidence directory is a frozen read-only snapshot containing scope.json, delivery.json and the applicable change-set.lsi.json. Digests maps those filenames to independently verified lowercase SHA-256 hashes. Receipts maps the [transition table](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/templates/project-delivery/transitions.json) checks and the additional work-kind conditions to authoritative address@revision references. The suite verifies that the LSI manifest, receipts and candidate belong together. The adapter checks the supplied facts and cannot authenticate them. See the [fixture](../../tests/delivery_smoke.py) for executable payload examples.

On denial keep the original outcome, alert the owner and reconcile. Use the same request ID for identical retries. Read historical receipts to recover an uncertain result. Drain pending publications in order with one consumer. Store the receipt ID and highest revision at the destination before confirmation. Never replay a business operation to regenerate a view.

The fixture requires onboarding through Q53 for Governance 2.16.0 and later in the historical series and for the 0.x successor from 0.2.18. Earlier supported revisions require onboarding through Q49. The [portable record checker](../../tools/README.md#portable-records) creates a deterministic reconstruction plan from approved Git blobs. The restore command checks the independently supplied plan digest, suite and candidate revision. Stage the independently retrieved artifact bytes under their lowercase SHA-256 filenames in the protected artifact directory. The adapter verifies the indexed files before creating the projection. Regenerate older plans containing proposals or checkpoints to obtain the complete index. The adapter commits event bytes in causal order and records the supplied publication revision. It writes a new isolated database, never an operational database or active leases. Compare the reconstructed stream heads and external artifacts, reconcile pending effects and obtain fresh authority before use. A failed reconstruction leaves an isolated partial database for investigation, not a usable runtime. The host must independently verify the protected commit, plan, grants and referenced artifacts before calling it. The sample exercises durable in-store generation fencing. The suite provides remote authentication, exclusive host admission, and fencing at external effects. The consuming suite must exercise those deployed controls independently. The host must resolve [specialist assignments](../../.agents/skills/specialist-assignments/SKILL.md), validate handoff receipts and obtain PO journey decisions before supplying control observations.
