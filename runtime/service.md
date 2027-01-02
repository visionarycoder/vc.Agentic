---
metadata-version: "1.0.0"
title: Provisioning and continuous dispatch
description: "Derive the host grant from approved roles and schedule each service independently."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2027-01-01"
---

# Provisioning and continuous dispatch

## Launch

Follow the [host installation procedure](README.md#install-and-register). In the protected `VC_RUNTIME_HOME`, place an independently authenticated CEO launch inventory in `launch.json`. Use the [grant fields](README.md) with `roles` in place of `operators`, `agents` and `documents`. Keep the original authorization separately. The operator verifies its origin, installation digest, approved paths, expiry and scope before provisioning.

The following fragment shows distinct actor bindings. Replace each placeholder with the SHA-256 digest of that actor's own high-entropy token. Register the deployment alias `agent/auditor` for Governance's `agent/governance-auditor` once. The observer has no mailbox or document grant. Add approved specialist roles as required. Add a provider key only to provision an assignment address. A null provider enables manual receipt. A named [provider](providers.md) must be explicitly enabled.

~~~json
{
  "roles": [
    {"address": "agent/ceo", "credential": "<ceo hash>"},
    {"address": "agent/pm", "credential": "<pm hash>", "provider": null},
    {"address": "agent/po", "credential": "<po hash>", "provider": null, "documents": ["docs/business/ontology.md"]},
    {"address": "agent/sa", "credential": "<sa hash>", "provider": null, "documents": ["docs/design/README.md"]},
    {"address": "agent/ta", "credential": "<ta hash>", "provider": null},
    {"address": "agent/scribe", "credential": "<scribe hash>"},
    {"address": "agent/auditor", "credential": "<auditor hash>"},
    {"address": "agent/supervisor", "credential": "<supervisor hash>"},
    {"address": "agent/observer", "credential": "<observer hash>"}
  ],
  "planning": {
    "ontology-1": {"kind": "discovery", "to": "agent/po", "message": "Review candidate terms in the intake."},
    "requirements-1": {"kind": "discovery", "to": "agent/po", "message": "Reconcile original inputs with proposed behavior."}
  },
  "planningDocuments": ["docs/business/ontology.md", "docs/design/README.md"]
}
~~~

Run `vc framework provision --suite PATH` with the CEO credential. This creates the immutable grant and initializes stopped host state. Repeating the same launch preserves existing state. On a conflict use the [controlled rebind procedure](README.md#recovery-and-upgrades). The PM registers the resulting ownership mapping and the two intake records through the Scribe. The CEO can start the host for supervision while qualification is pending. Complete [independent qualification](qualification.md) and confirm readiness before dispatching work.

## Select notification encoding

This selection controls task notifications only. For a suite adopting [code reuse orchestration](code-reuse.md), keep requests, decisions and effect receipts on the authenticated protocol. A notification cannot reserve behavior, authorize a write or publish a generation.

The protected launch may specify `"notifications": {"mode": "plain"}` to store a plain-language notification. An existing grant with no notification setting retains its legacy output and reads its existing notifications.

To select Lingua, set `mode` to `lingua` and provide the exact protected export path in `spec`, the adopted Lingua commit in `revision`, the approved export manifest digest in `manifestSha256`, and the approved `aliases` for Scribe and recipients. Each alias maps a registered actor address to a unique Lingua agent identifier. Install PyYAML in the selected runtime environment.

The host verifies the export manifest and Software Wire lexicon before an advance. It renders committed Task state facts for In Progress, Ready for Review, Accepted, Completed, and Blocked. Earlier lifecycle activity and recipients without a usable alias use plain-language notifications. The host keeps committed journal content and existing notification bytes intact. Changing the setting requires the normal grant and qualification procedure.

## Scheduling

The proposed [index maintenance procedure](index-maintenance.md) assigns change observation, staging, independent reconciliation and recovery to protected principals. Apply its readiness checks before dispatching affected implementation under the duplicate prevention policy.

After start, run each of these commands in a separate supervised process with only that principal's `VC_RUNTIME_TOKEN`. Keep provider credentials in the protected PM dispatch context. Route exit failures and supervisor alerts to the CEO outside the worker environment.

~~~text
vc framework serve --role supervisor --suite PATH
vc framework serve --role auditor --suite PATH
vc framework serve --role pm --suite PATH
~~~

The source equivalent uses `python runtime/service.py` in place of `vc framework`. The role flag checks the authenticated role. Use `--once` for one iteration that waits for any children it starts. Continuous operation checks state every two seconds. The PM and auditor issue their own pulses on the adopted recovery schedule. The auditor verifies the event chain. The supervisor fences expired leases and escalates missed heartbeats.

The PM submits each explicitly preauthorized planning request once per ID when its gate passes and the protected journal has its matching Assigned revision. A request awaiting that revision appears in the PM service's waitingForAssignment result. Design requests waiting for a current ontology appear in `waitingForOntology` on inspection while discovery and scheduling proceed. Normal implementation requires a PM assignment and the planned decision. Provider workers claim queued work under the host's concurrency and budget checks. Manual mailboxes wait for the authorized actor. A failed worker escalates and exits the PM service for reconciliation. Independent supervision and auditing continue. Preserve blocked work including exhausted retries. Inspect results before authorizing any recovery.

Pause inhibits new dispatch while the processes keep monitoring. Stop ends the loops after in-flight workers return. Review uncertain effects and restart each service after an authorized restart or grant replacement. A copied checkout cannot authorize another runtime.
