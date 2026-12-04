---
name: "virtual-actor-lifecycle"
description: "Manage sleep, wake, dispatch and recovery by stable agent address in a suite adopting the Governance virtual actor model."
metadata:
  metadata-version: "1.0.0"
  title: "Virtual actor lifecycle"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Virtual actor lifecycle

Use the suite's adopted [agent identity and persistence contract](https://github.com/visionarycoder/vc.Governance/blob/f1d11bd88fe6983b90975973d330f8317df67d4d/docs/software-delivery-governance/infrastructure/agent-identity-and-persistence.md) from Governance 2.12.0 or later. Verify [harness qualification](../harness-qualification/SKILL.md) for the current configuration. Use the application suite's directory, queues, evidence and dispatch controls. This procedure grants no authority.

## Route and wake

1. Resolve the suite and canonical agent address before routing. An alias and the current name share a mailbox. Reject unknown, retired, ambiguous or wrong-suite routes. Preserve the request for disposition.
2. Record the message ID, correlation ID, authenticated sender, recipient, assignment if applicable and content references. Confirm durable enqueue before acknowledging acceptance. On retry reuse the message ID and compare content. Return an existing result or reconcile an interrupted effect before retry.
3. Check PM eligibility, dependencies, deadlines, holds and available slots. Track queued demand outside the worker. A due timer or new message prompts a readiness check. Keep held work blocked. Apply PM order to ready work and record a finite deadline from first eligibility.
4. Reuse the current activation or acquire one exclusive claim across harnesses. Concurrent wake requests share that claim. Retain each distinct message. If a previous claim is uncertain, freeze effects and invoke recovery.
5. On wake load the suite and address, authority reference, valid checkpoint and subsequent verified events. Reconcile with current approved inputs, work, decisions, contributor history, holds, receipts and unresolved effects. Obtain a fresh activation ID and fresh dispatch for each resumed assignment. Revalidate the binding and scope when each effect takes place.

## Put a worker to sleep

At the next safe boundary with no ready work, stop taking requests, reconcile effects and persist the next safe action. Record each dependency, due check, open message and pending publication. Save the checkpoint and event position. Revoke the activation and its executions before releasing capacity. Coordinate the final queue check with enqueue so newly eligible work always has a consumer or durable wake request.

Confirm **Sleeping** in trusted suite records. Release the session. Leave the address and ownership intact. The harness checks the queue and timers independently. A blocked assignment can coexist with other ready work. Never suspend monitoring for the whole address because one assignment is waiting.

## Observe and recover

| Observation | Action |
| --- | --- |
| Verified sleep, no eligible work | Leave the model unloaded. Keep external checks scheduled. |
| Eligible work during sleep | Request a single activation. Check capacity and the original deadline. |
| Missed activation deadline or failed wake | Report to the PM for bounded recovery. Preserve the incident and attempts. |
| Silence without confirmed sleep | Apply the adopted heartbeat and progress thresholds. |
| PM or auditor unavailable | Use the independent continuity route. Delivery workers cannot replace either role. |

After a host restart restore the directory and queues, reconcile effects and reject old bindings. Verify PM exclusivity and independent coverage. Rebuild only the sessions needed for eligible work. Respect the recorded restart plan, preserved pauses and audit holds. Changed requirements require CEO resume. Never infer authority from a previous session.
