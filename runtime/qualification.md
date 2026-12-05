---
title: Runtime qualification and release decisions
status: active
updated: 2026-12-04
---

# Runtime qualification and release decisions

The protected operator sets `VC_RUNTIME_HOME` and supplies the caller's `VC_RUNTIME_TOKEN`. Keep the installation and evidence outside the application checkout. Restrict changes to the authorized host, including changes to the validator, its dependencies and the operator's PATH. Authenticate every exported decision independently. File hashes detect changed records but cannot authenticate an observer.

1. Set `governance` and `validator` in the host grant to the absolute paths of the adopted Governance directory and independently built GovernanceValidator.dll. Set `harnessRevision` to the approved revision covering the implementation, configuration and environment. Verify the installation against the release manifest.
2. Place the current [trusted baseline](../.agents/skills/harness-qualification/SKILL.md#evidence-contract) at `qualification/baseline.json` below the protected home. Match `suite` to the grant's `suiteId`, `governanceRevision` to the suite lock and `harnessRevision` to the grant. Use the adopted default recovery policy.
3. As CEO or TA, run `python runtime/qualify.py prepare --suite <checkout>`. The command exclusively creates `qualification/report.json`. Preserve prior runs separately. An independent Test Developer exercises every listed case in an isolated environment. The observer supplies the evidence and receipts under `qualification/receipts/`. Freeze the report with each receipt digest and obtain distinct TA and auditor decisions there.
4. Run `python runtime/qualify.py check --suite <checkout>`. This reconciles the report and source evidence. It cannot approve readiness or replace the live exercises.
5. Export the independently approved `scope.json` and current `delivery.json` to the protected home. Reconcile grants, receipts, holds and generation with the active suite. Obtain the PM decision there as `pm.json`. Record exactly the fields below. The operator must revoke that export on supersession or a new hold.

| Field | Value |
| --- | --- |
| actor, decision, gate | `agent/pm`, `approved`, and `ready` or `planned` respectively |
| reportSha256, deliverySha256, grantSha256 | Digests of the frozen report, delivery record and runtime grant |
| configurationSha256, lockSha256 | Digests of the suite's framework.json and framework-lock.json |
| validatorSha256 | Digest of GovernanceValidator.dll |

Use lowercase SHA-256 of exact file bytes. The host checks live evidence and invokes the Governance delivery validator before guarded actions. A planned decision also covers readiness. The delivery record binds the approved scope digest. Changes require fresh decisions, and changes to the harness, adopted baseline or enforcement configuration require fresh qualification.
