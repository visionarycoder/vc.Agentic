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

This reference CLI connects the Governance 2.14+ work rules and delivery checks with the Ifx 4.1 SQLite revision journal. The consuming suite owns the deployed writer and protected evidence. Build against approved Release assemblies using .NET 10. From the Agentic root run the following commands with absolute paths.

```text
dotnet build samples/delivery/Delivery.csproj -c Release -p:IfxAssembly=<Ifx.dll> -p:GovernanceAssembly=<GovernanceValidator.dll>
python tests/delivery_smoke.py <Governance checkout>
```

Use the same Governance revision for the binary and templates. The fixture creates a temporary SQLite database and synthetic observations, invokes separate processes, checks both validators and exercises assignment, publication dependencies, rejection, interruption and recovery. This does not qualify a live suite.

## Host contract

Run only inside the protected Scribe process boundary. Serialize all commands for one suite, including grant and dependency changes. Never expose the executable, database, control path or writable evidence to workers. The suite host authenticates dispatch, resolves ownership and contributor lineage, checks the active PM generation, classifies work and verifies every decision against independent sources immediately before each action. Stop if controls are unavailable. Use the existing [qualification and recovery procedures](../../.agents/skills/harness-qualification/SKILL.md).

Invoke `dotnet samples/delivery/bin/Release/net10.0/Delivery.dll` with the arguments below.

| Arguments | Effect |
| --- | --- |
| `init DB SUITE LAUNCH` | Under the CEO grant, initialize one database per suite and register ontology and discovery intake for the PO. Repeat the identical command after interruption. |
| `gate STAGE SCOPE DELIVERY` | Check ready, planned, integrated or closed structure using the adopted validator. |
| `integrity MANIFEST` | Check LSI consistency, including legitimate working and blocked manifests. |
| `advance DB REQUEST CONTROL EVIDENCE` | Check the requested action against independently supplied observation, work rules, live dependency revisions and applicable frozen records. Store the transition and notification atomically. |
| `read DB work/ID` | Return the current receipt or null. |
| `assess DB ID ...` | Report dependency readiness in the supplied PO priority order. PM still checks grants, capacity and risk. Assignment rechecks the dependencies. |
| `next DB` | Read the oldest pending receipt including its destination. |
| `confirm DB REQUEST_ID` | Legacy acknowledgement without a destination revision; not portable publication evidence. |
| `confirm-at DB REQUEST_ID DESTINATION_REVISION SHA256` | Atomically store the independently verified publication revision and committed digest. |
| `publication-revision DB REQUEST_ID` | Read the durable destination reference or null. |
| `history DB ADDRESS` | Read validated revisions in order. |
| `restore-portable NEW_DB PLAN SUITE REVISION PLAN_SHA256` | Reconstruct an isolated portable event projection; refuses an existing database. |

Use the exact field names from [Transition](Transition.cs) and [Control](Control.cs). The protected host supplies the control record separately. RequestHash is lowercase SHA-256 of the exact request bytes. Generation is a revision reference such as `pm@1`. Dependencies map work IDs to completed revisions. Expected is the current revision or zero for creation. Use one unique request ID per mutation. Record the active worker execution at assignment and rotate on reassignment. The PM records acceptance only after independently verified decisions.

The evidence directory is a frozen read-only snapshot containing scope.json, delivery.json and the applicable change-set.lsi.json. Digests maps those filenames to independently verified lowercase SHA-256 hashes. Receipts maps the [transition table](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/templates/project-delivery/transitions.json) checks and the additional work-kind conditions to authoritative address@revision references. The suite verifies that the LSI manifest, receipts and candidate belong together. The adapter checks the supplied facts and cannot authenticate them. See the [fixture](../../tests/delivery_smoke.py) for executable payload examples.

On denial keep the original outcome, alert the owner and reconcile. Use the same request ID for identical retries. Read historical receipts to recover an uncertain result. Drain pending publications in order with one consumer. Store the receipt ID and highest revision at the destination before confirmation. Never replay a business operation to regenerate a view.

The fixture checks discovery of at least Q01–Q49 and, when adopting Governance 2.16.0, Q50–Q53. The [portable record checker](../../tools/README.md#portable-records) creates a deterministic reconstruction plan from approved Git blobs. The restore command checks the independently supplied plan digest, suite and candidate revision, commits event bytes in causal order and records the supplied publication revision. It writes a new isolated database, never an operational database or active leases. Compare the reconstructed stream heads and external artifacts, reconcile pending effects and obtain fresh authority before use. A failed reconstruction leaves an isolated partial database for investigation, not a usable runtime. The host must independently verify the protected commit, plan, grants and referenced artifacts before calling it. The sample does not implement or qualify remote authentication, host fencing, or the complete coordinated runtime. The consuming suite must exercise those deployed controls independently. The host must resolve [specialist assignments](../../.agents/skills/specialist-assignments/SKILL.md), validate handoff receipts and obtain PO journey decisions before supplying control observations.
