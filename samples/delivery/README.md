---
metadata-version: "1.0.0"
title: "Suite delivery adapter"
description: "Build and exercise a single-writer delivery adapter with adopted Governance and Ifx assemblies."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# Suite delivery adapter

This reference CLI connects the Governance 2.14+ work rules and delivery checks with the Ifx SQLite revision journal with generation fencing. The consuming suite owns the deployed writer and protected evidence. Build against approved Release assemblies using .NET 10. From the Agentic root run the following commands with absolute paths.

```text
dotnet build samples/delivery/Delivery.csproj -c Release -p:IfxAssembly=<Ifx.dll> -p:GovernanceAssembly=<GovernanceValidator.dll>
python tests/delivery_smoke.py <Governance checkout>
```

Use the same Governance revision for the binary and templates. The fixture creates a temporary SQLite database and synthetic observations, invokes separate processes, checks both validators and exercises assignment, publication dependencies, rejection, interruption and recovery. This does not qualify a live suite.

## Adopt in a consuming suite

Assign the authorized runtime host as the durable state operator during project initialization. Record the suite identity, the protected SQLite location, the deployment owner and the authority handoff decision. Keep the database and credentials host-local. Workers submit authenticated operations to the host. The CEO authorizes host handoff, the PM owns dispatch decisions, and the Scribe applies accepted status changes.

Before enabling normal dispatch, run the full adopted qualification table against the deployed host. Record the independent Q50–Q53 observations for competing authority, interruption and retry, portable history validation, and recovery. The fixture here verifies a storage mechanism and reference adapter. The suite owns the actual qualification and readiness decision.

## Host contract

Run only inside the protected Scribe process boundary. Serialize all commands for one suite, including grant and dependency changes. Never expose the executable, database, control path or writable evidence to workers. The suite host authenticates dispatch, resolves ownership and contributor lineage, checks the active PM generation, classifies work and verifies every decision against independent sources immediately before each action. Stop if controls are unavailable. Use the existing [qualification and recovery procedures](../../.agents/skills/harness-qualification/SKILL.md).

Invoke `dotnet samples/delivery/bin/Release/net10.0/Delivery.dll` with the arguments below.

| Arguments | Effect |
| --- | --- |
| `init DB SUITE LAUNCH` | Under the CEO grant, initialize one database per suite and register ontology and discovery intake for the PO. Repeat the identical command after interruption. |
| `activate DB SUITE LAUNCH EXPECTED_GENERATION` | Under an authorized handoff, advance the private PM generation. Zero expects an uninitialized fence. |
| `generation DB SUITE LAUNCH` | Read the durable generation for the registered launch. |
| `gate STAGE SCOPE DELIVERY` | Check ready, planned, integrated or closed structure using the adopted validator. |
| `integrity MANIFEST` | Check LSI consistency, including legitimate working and blocked manifests. |
| `advance DB REQUEST CONTROL EVIDENCE` | Check the requested action against independently supplied observation, work rules, live dependency revisions and applicable frozen records. Store the transition and notification atomically. |
| `read DB work/ID` | Return the current receipt or null. |
| `assess DB ID ...` | Report dependency readiness in the supplied PO priority order. PM still checks grants, capacity and risk. Assignment rechecks the dependencies. |
| `next DB` | Read the oldest pending receipt including its destination. |
| `confirm DB REQUEST_ID` | Legacy acknowledgement without a destination revision; not portable publication evidence. |
| `confirm-at DB REQUEST_ID DESTINATION_REVISION SHA256` | Atomically store the independently verified publication revision and committed digest. |
| `publication-revision DB REQUEST_ID` | Read the durable destination reference or null. |
| `contract-publication DB DEPENDENCIES_JSON` | Resolve the combined receipt for the supplied completed contract revisions and return the committed record digests. |
| `history DB ADDRESS` | Read validated revisions in order. |
| `restore-portable NEW_DB PLAN SUITE REVISION PLAN_SHA256 [ARTIFACT_DIRECTORY]` | Verify referenced artifacts and reconstruct a new isolated portable event projection. |

### Protected runtime bridge

Set `delivery` in the host grant to the absolute path of the trusted, deployed `Delivery.dll` outside the suite checkout. Install the complete build output with its dependencies. The [Scribe bridge](../../runtime/delivery.py) accepts the host's `delivery` operation with a JSON payload such as `{"command":"init"}`. The protected operator supplies these records under the private runtime home. Keep records immutable during an operation.

| Command | Protected input |
| --- | --- |
| `init` | Grant fields `suiteId` and `launch`. The journal is `delivery.db`. Repeat after interruption to complete both intake records. |
| `activate` | After authorized handoff and reconciliation, stage `handoff.json` containing matching `suiteId`, `launch` and integer `expectedGeneration`. Remove it after reconciliation. |
| `advance` | Stage `request.json`, independently sourced `control.json` and frozen `evidence/`. |
| `confirm-at` | After independent destination verification, stage `publication.json` with `requestId`, `destinationRevision` and `sha256`. Retain the observed record bytes in `published/<sha256>` for read-back at confirmation and downstream use. |

Use `next` and `generation` without arguments. Supply `address` for `read` and `history`, `requestId` for `publication-revision`, a list of `items` for `assess`, or a `dependencies` map for `contract-publication`. Responses carry the adapter output under `result`. Mutation payloads accept only the command name. Following a timeout or crash, reconcile the journal and host audit independently before retrying. Their commits are separate.

### Transition evidence

Use the exact field names from [Transition](Transition.cs) and [Control](Control.cs). The protected host supplies the control record separately. RequestHash is lowercase SHA-256 of the exact request bytes. Generation is a revision reference such as `pm@1`, derived from the durable generation returned by `activate`. Init and portable replay never activate a writer. An authorized host calls activate after verifying exclusive ownership and completing reconciliation. A stale request is rejected even when its request and control observations agree. The generation is checked again inside the transition transaction. Dependencies map work IDs to completed revisions. Expected is the current revision or zero for creation. Use one unique request ID per mutation. Record the active worker execution at assignment and rotate on reassignment. The PM records acceptance only after independently verified decisions.

The evidence directory is a frozen read-only snapshot containing scope.json, delivery.json and the applicable change-set.lsi.json. Digests maps those filenames to independently verified lowercase SHA-256 hashes. Receipts maps the [transition table](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/templates/project-delivery/transitions.json) checks and the additional work-kind conditions to authoritative address@revision references. The suite verifies that the LSI manifest, receipts and candidate belong together. The adapter checks the supplied facts and cannot authenticate them. See the [fixture](../../tests/delivery_smoke.py) for executable payload examples.

On denial keep the original outcome, alert the owner and reconcile. Use the same request ID for identical retries. Read historical receipts to recover an uncertain result. Drain pending publications in order with one consumer. Store the receipt ID and highest revision at the destination before confirmation. Never replay a business operation to regenerate a view.

The [portable record checker](../../tools/README.md#portable-records) creates a deterministic plan from approved Git blobs. Before restoring a plan with artifacts, stage their independently retrieved bytes in the protected artifact directory using lowercase SHA-256 filenames. The adapter verifies those files before creating the projection, then commits the event bytes in causal order. Regenerate older plans containing proposals or checkpoints to obtain the complete artifact index. Compare stream heads, reconcile pending effects and obtain fresh authority before activation. Keep any partial projection isolated for investigation.

The source fixture discovers the adopted qualification cases and exercises journal fencing. The deployed suite must demonstrate remote authentication, exclusive host admission and fencing at external effects. Resolve [specialist assignments](../../.agents/skills/specialist-assignments/SKILL.md), validate handoff receipts and obtain PO journey decisions before supplying control observations.
