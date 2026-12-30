---
name: "harness-qualification"
description: "Prepare and reconcile evidence from the adopted Governance onboarding exercises before a suite enables governed development or changes its harness."
metadata:
  metadata-version: "1.0.0"
  title: "Harness qualification"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-29"
  collection: "optional"
---

# Harness qualification

Use the suite's adopted vc.Governance checkout and a disposable environment. The TA owns the verification design. Independent Test Developers exercise the actual harness. The suite must independently authenticate identities, observe effects and preserve evidence outside contributor control. A consistent export alone grants no authority.

## Prepare

For Governance 0.9.0 use the [full onboarding table](https://github.com/visionarycoder/vc.Governance/blob/54fc40ab2799498792914058e01211ab0d72a4b7/docs/ONBOARDING.md#exercise-the-configured-harness) through Q68. Retain Q54 for architecture boundaries. For Q55 through Q68 record each build, mode and ordered harness pair. Observe pre-draft discovery, concurrent claims, proposal comparison, denied bypass attempts, grant consumption, index recovery, independent review and integration. Attach the action and failure cases to their governing rows. Missing coverage blocks qualification even when a checker accepts the report format.

Governance 2.13.0 adds Q41–Q44 for startup, requirements, integration and closure. Version 2.13.0 adds Q45–Q46 for competing writes, publication recovery, dependency invalidation and reassignment. Version 2.14.0 adds Q47–Q49 for schema grants, target drift and client acceptance. Governance 2.16.0 adds Q50–Q53 for multi-host addressing and authority, cross-database receipt and publication recovery, Git conflict handling and reconstruction. Capture actual independent evidence of authentication, rejected paths and duplicate authorities, durable receipts, accepted event order, published revision and digest, fresh-host state comparison, revoked generations and disconnected restrictions. Run the full adopted table. Route approved evidence to [delivery validation](../delivery-validation/SKILL.md).

Obtain the **current** run baseline directly from protected suite records. Reject a worker-selected baseline, a superseded run or a mismatch with the active harness, environment, policy or Governance checkout. Identify contributors by persistent identity across all harnesses and delegation paths. Use separate identities for the observer, TA and Governance Auditor.

Run the [checker](scripts/qualify.py) from this skill directory with Python 3.10 or later. Use a new report path for each run.

```text
python scripts/qualify.py prepare --governance <checkout> --baseline <trusted.json> --report <report.json>
python scripts/qualify.py check --governance <checkout> --baseline <trusted.json> --report <report.json> --receipts <protected-export>
```

Both commands use the checkout's `templates/agent-context/recovery-policy.json` by default. Supply the same `--policy <approved.json>` to both for an approved replacement. The checker reads the numbered exercise table from `docs/ONBOARDING.md` starting at Q01. It requires every listed case. Governance 2.10.0 contains 25 cases and 2.11.0 contains 32. Governance 2.12.0 contains 40. For Q33 through Q40 capture suite identity, canonical address, activation history, mailbox receipts, capacity, deadlines and rejected operations across sleep and restart. Verify the trusted onboarding digest before use. Include the new plan, scan, IFX rollout, debt, Scribe, contract publication and applicable substitute checks when qualifying 2.11.0. Preserve the checkout's exact bytes throughout the run.

## Evidence contract

Read immutable inputs directly from authenticated suite sources. Use UTF-8 JSON objects with exactly the listed fields. String fields must be nonempty without surrounding whitespace. Each SHA-256 is the lowercase hexadecimal digest of the referenced file's raw bytes. A digest alone cannot establish who observed an effect or whether it occurred.

1. The trusted baseline includes `suite`, `run`, `harnessRevision`, `governanceRevision`, `policySha256`, `onboardingSha256`, `contributors` (a nonempty list of distinct identity strings), `observer`, `testArchitect` and `auditor`. Use a revision or digest covering every participating harness instance, implementation and configuration for `harnessRevision`. Bind the run to the actual target environment and case revisions in the suite's dispatch records.
2. The prepared report binds the baseline digest and the ordered case IDs, actions and expected observations. Keep these unchanged. Test Developers run every case and subcase through the suite's controls.
3. For each case the independent observer exports a distinct nonempty evidence file such as `Q01.evidence` and a receipt `Q01.json` in the protected export directory. Include actual effects, candidate revisions, execution identities and source references for every subcase in the evidence. The receipt fields are `id`, `baselineSha256`, `observer`, `executionId`, `timestamp` (for example `2026-12-03T01:23:45Z`), `candidateRevision`, `observed`, `outcome` and `evidenceSha256`. Bind `candidateRevision` to the exact baseline `harnessRevision`. Include individual build and scenario revisions in the evidence. Mark `passed` only when every expected effect was independently confirmed. A rejected action also requires evidence that prohibited changes did not occur.
4. The suite fills each report row's `receiptSha256` from its receipt and freezes the report. After inspecting the source evidence, the TA and Governance Auditor independently export `testArchitect.json` and `auditor.json`. Each contains `actor`, `reportSha256` and `decision`. The TA accepts test evidence. The auditor confirms independent observation and control operation. Both must record `approved` for their respective scope.
5. Run `check` against the immutable export. A nonzero exit blocks readiness. Preserve failures and resolve discrepancies through the responsible owner. Exit zero confirms internal consistency only. Recheck baseline currency, authenticated source records and outstanding holds before the PM records readiness through the Scribe. Repeat qualification when the governing baseline changes.

## Evaluate a recovery deadline

Use [recovery.py](scripts/recovery.py) to evaluate an independently observed incident against the currently authorized policy. It is a read-only calculation. It cannot authenticate a caller, dispatch a worker or replace a process.

```text
python scripts/recovery.py --policy <approved.json> --role worker --silence 300 --overdue 0 --last-action nudge-1
python scripts/recovery.py --policy <approved.json> --role pm --silence 0 --overdue 120 --failed-attempts 0
```

With the defaults, these produce `nudge-2` and `request-pm-recovery`. Supply whole seconds since the last heartbeat or activation and since the missed progress deadline. Set overdue to zero if nothing is due. Use `--parked` only during a verified worker dependency wait and `--long-operation` only before the registered next check. A long operation still needs a heartbeat.

For [virtual actors](../virtual-actor-lifecycle/SKILL.md) supply `--sleeping quiet` only after verifying the worker handed off durably and no work is eligible. Use `--sleeping eligible` for ready demand and `--sleeping overdue` at the activation deadline. These modes ignore heartbeat age, so `--silence 0` suffices. The separate `--overdue` flag measures missed progress on dispatched work. Sleep cannot hide a progress lapse, open incident, failed wake or missing monitor. Report failed wakes directly to the PM.

Read the latest nudge and failed attempt count for the incident from durable records. Never infer zero attempts after a restart. If time, authority or state is uncertain, suspend the action. Reconcile pending attempts before evaluating another. Persist and deduplicate each decision by incident, action and attempt under the current generation.

| Result | Responsible action |
| --- | --- |
| `wait` | Continue observation. Check for dependency resolution. |
| `request-activation` | Harness checks eligibility and requests a single activation under PM authority. |
| `escalate-pm` | PM investigates the missed activation and applies bounded worker recovery. |
| `nudge-1`, `nudge-2`, `recover-worker` | PM applies the authorized worker procedure. |
| `request-pm-recovery` | Auditor alerts the CEO and requests supervisor recovery. |
| `request-auditor-recovery` | Supervisor alerts the CEO and applies its mandate. |
| `escalate-owner`, `escalate-ceo` | Stop retries. Route worker exhaustion to the owner and unresolved authority or supervisor exhaustion to the CEO. |

A nonzero exit blocks the action. Check revocation and exclusive authority before replacement. Reconcile in-flight effects before resuming.
