---
title: Runtime qualification and release decisions
status: active
updated: 2027-01-01
---

# Runtime qualification and release decisions

For Governance 0.9.0 require the full Q01 through Q68 table. Include the [code reuse qualification cases](code-reuse-qualification.md) for Q55 through Q68. Later revisions require the entire adopted table. A checker minimum or successful preflight cannot establish that the host supports every action, harness mode, write restriction and recovery path.

The protected operator sets `VC_RUNTIME_HOME` and supplies the caller's `VC_RUNTIME_TOKEN`. Keep the installation and evidence outside the application checkout. Restrict changes to the authorized host, including changes to the validator, its dependencies and the operator's PATH. Authenticate every exported decision independently. File hashes detect changed records but cannot authenticate an observer.

1. Set `governance` and `validator` in the host grant to the absolute paths of the adopted Governance directory and independently built GovernanceValidator.dll. Set `harnessRevision` to the approved revision covering the implementation, configuration and environment. Verify the installation against the release manifest.
2. Place the current [trusted baseline](../.agents/skills/harness-qualification/SKILL.md#evidence-contract) at `qualification/baseline.json` below the protected home. Match `suite` to the grant's `suiteId`, `governanceRevision` to the suite lock and `harnessRevision` to the grant. Use the adopted default recovery policy.
3. Run the [deployed inspection](#deployed-inspection) preflight. As CEO or TA, run `python runtime/qualify.py prepare --suite <checkout>`. The command exclusively creates `qualification/report.json`. Preserve prior runs separately. An independent Test Developer exercises every listed case in an isolated environment. Use the [exercise runner](#run-and-review-the-exercises) to hand off execution traces to the observer. Freeze the report with each receipt digest and obtain distinct TA and auditor decisions there.
4. Run `python runtime/qualify.py check --suite <checkout>`. This reconciles the report and source evidence. It cannot approve readiness or replace the live exercises.
5. Export the independently approved `scope.json` and current `delivery.json` to the protected home. Reconcile grants, receipts, holds and generation with the active suite. Obtain the PM decision there as `pm.json`. Record exactly the fields below. The operator must revoke that export on supersession or a new hold.

| Field | Value |
| --- | --- |
| actor, decision, gate | `agent/pm`, `approved`, and `ready` or `planned` respectively |
| reportSha256, deliverySha256, grantSha256 | Digests of the frozen report, delivery record and runtime grant |
| configurationSha256, lockSha256 | Digests of the suite's framework.json and framework-lock.json |
| validatorSha256 | Digest of GovernanceValidator.dll |

Use lowercase SHA-256 of exact file bytes. The host checks live evidence and invokes the Governance delivery validator before guarded actions. A planned decision also covers readiness. The delivery record binds the approved scope digest. Changes require fresh decisions, and changes to the harness, adopted baseline or enforcement configuration require fresh qualification.

Apply the qualification rules introduced in Governance 2.18.4 and retained in the 0.x development baseline. Exercise exact assignment confirmation, owner resolution of material clarifications, and rejection of dispatch, work-item start and document writes against missing or superseded journal work. Verify readback of published contract bytes and rejection of stale contract proofs before service work proceeds. The `design` prerequisite uses the current PM readiness or planned decision, the approved outcome domains, and the suite's live ontology files. For each `ontologies` item in `delivery.json`, put the protected, Scribe-confirmed proposal ID in `publication`. The host verifies the path, authenticated PO proposal and confirmed publication digest in its own runtime record. The validator reads the artifact and checks its bytes, domain coverage and version. The `planned` check also verifies the outcome plans' entry revisions and digests.

## Deployed inspection

Use a dedicated, stopped instance of the installed host in the protected qualification environment. The independent Test Developer exercises the candidate in an isolated target under the approved test plan. The independent observer records actual effects, including absence of prohibited changes on rejection. Never use the integration fixture as live evidence.

Provision distinct operator credentials for `agent/observer`, `agent/ta` and `agent/auditor`. Use these exact addresses in `observer`, `testArchitect` and `auditor` in the baseline. Register the observer without document ownership or worker dispatch. Keep the identity mapping, original evidence, execution records and protected exports outside contributor control. The operator serializes collection and freezing.

Run `vc framework qualify ACTION --suite <checkout>` with the appropriate credential for each action. From source use `python runtime/inspection.py` for preflight, capture and freeze, and `python runtime/qualify.py` for prepare and check.

| Action | Caller and effect |
| --- | --- |
| `preflight` | A registered operator checks the active host, Governance and harness binding, deployed validator and delivery paths, independent identities and the entire adopted table through at least Q53. The missing list records absent files only. An empty list cannot establish a pass. |
| `prepare` | CEO or TA creates a fresh report. Archive prior runs outside the active evidence folder. |
| `capture --input <home>/qualification/incoming/Q01.json` | The observer supplies the complete [receipt](../.agents/skills/harness-qualification/SKILL.md#evidence-contract) and matching Q01.evidence in the same protected incoming folder. Set candidateRevision to the baseline harnessRevision. Capture once per case with the actual passed or failed outcome. A retry can only reproduce identical bytes. Preserve any failed run before remediation and a fresh run. |
| `freeze` | The TA binds the prepared report to the complete ordered set of distinct, passing observations. Capture cannot change a frozen report. Obtain separate TA and auditor decisions on its returned digest. |
| `check` | Reconcile the frozen report, original receipts, evidence and both decisions. The PM separately resolves the current delivery gate. |

Any grant, runtime or baseline change requires reconciliation and a fresh qualification run. For earlier exports whose candidate field named an individual build, preserve the historical records and collect new evidence under the current harness binding.

## Development readiness

On the protected development host, run `python runtime/host.py readiness --suite SUITE` as the CEO, PM or auditor. This read-only check verifies the current development qualification and PM decision. It reports the decision digest, state and generation. A missing or stale approval, expired grant or hold blocks the check. Preserve the result with the protected decision record. The CEO can start, resume or restart the host before qualification completes. On a running host, a successful readiness check permits work within the approved planning scope. Implementation still requires `planned`.

The host under review is the development harness. Application installation, release authorization and end-user acceptance require their own evidence. They cannot substitute for development controls, and development readiness grants none of them.

## Run and review the exercises

The TA gives the independent Test Developer a copy of the prepared report. Transfer only the draft to a separate test account on an authorized disposable target. Keep the protected host stopped and its credentials, storage and approval files out of the test account. Verify the draft digest with the TA. Use a fresh private output directory per run.

~~~sh
python runtime/exercise.py --report report.json --output traces
~~~

Guided mode presents every adopted action and expected observation in order. Perform each action on the isolated deployment, retain the actual trace and enter its path. For automated exercises append `--timeout 300 --driver python /approved/driver.py`. The driver is the Test Developer's approved deployment-specific executable. It receives one JSON object on stdin containing `executionId` and `task` with `id`, `baselineSha256`, `action` and `expected`. Execute the named case and write its trace to stdout. Return nonzero for any failure or unsupported step. The runner never executes commands from the report. Automated mode requires a driver that implements the adopted exercises. Guided mode can be used without one.

Resume using the same arguments. The runner skips completed cases after checking their bindings and trace hashes. On an interrupted action, timeout, failure or changed output, retain the run, reconcile effects and start a fresh authorized run. Do not delete markers to force a retry. A successful exit leaves every case pending review.

### Observer handoff

The operator authenticates the source and stages each case's `.json` and `.log` in the protected `qualification/incoming/` directory. Never grant the executor access to this directory. The independent observer checks the real effects against every clause of the adopted row. Supply a separate raw observation as `Q01.evidence` and a UTF-8 JSON `Q01.review` with the following fields, repeating for every case.

| Field | Source |
| --- | --- |
| executionId, logSha256 | Verify the execution identity and SHA-256 of the actual developer log |
| timestamp | Observation time in ISO 8601 with offset |
| observed | Independent account of what changed or was denied |
| outcome | `passed` or `failed` |
| evidenceSha256 | SHA-256 of the independent evidence bytes |

Run `python runtime/inspection.py observe --suite SUITE --input /protected/qualification/incoming/Q01.review` under the observer credential. Omit `--input` to import all adopted reviews in order. A retry preserves matching receipts. This validates the case, trace and review and records the receipt. Retain the protected traces and reviews. Failed observations prevent freezing. Existing external observers can still use `capture` with complete independently issued receipts. Only the TA freezes a complete report. Separate TA and auditor decisions and PM readiness are still required.
