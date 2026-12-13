---
metadata-version: "1.0.0"
title: "Agent Lexicon"
description: "Read and write versioned shorthand in persisted agent notifications."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-13"
---

# Agent Lexicon

The Agent Lexicon applies the controlled-vocabulary principle to agent messages. Each symbol has exactly one English term and each term has one symbol. Use the [Core Lexicon](core-v1.json) for shared work states. Use an extension when it has a more specific term for the work.

| Lexicon | Scope |
| --- | --- |
| [Core](core-v1.json) | Shared work transitions and fallback for every extension |
| [Architecture](architecture-v1.json) | Architecture design assignments, review requests, and acceptance |
| [Verification](verification-v1.json) | Verification design and execution assignments, review requests, and acceptance |
| [Application](application-v1.json) | Application integration assignments, review requests, and completion |

## Write a notification

1. Use the protected Scribe transition workflow with the usual request, control, and evidence. The Scribe derives the recipient and symbol from the committed receipt, and records the notification in its private runtime data.
2. The shorthand is `<lexicon>/<version> <symbol>`. The Scribe selects an extension from the committed work kind and planning purpose. It uses Core when the extension has no match. Verification work entering Ready for Review produces `verification/1 VR`.
3. Keep identifiers, approved outcomes, evidence, and instructions in their existing fields. Use English in operational logs, audit entries, human-facing documents, and mixed-audience records. Expand the symbol to its English term if quoting a notification there.

## Read a notification

1. Call the protected runtime's `agent-notification` operation with the exact journal ID, such as `{"requestId":"transition/A142-review"}`. A named recipient, the PM, or the Scribe can read it. The PM or Scribe routes group notifications to the reviewers, owners, or dependents authorized for that revision.
2. Resolve the response's `message` against its exact dictionary version. Within that dictionary, find the `symbol` and read its `term`. For example, `verification/1 VR` means “Verification work ready for review.” Use the response's address, revision, and digest to resolve the underlying work record when more detail is needed. Agents can cache a dictionary version across reads.
3. On a missing notification, unknown version or symbol, invalid format, or mismatch with the source, resolve the canonical work transition through the approved journal path. Use `Change.Target`, `Change.Kind`, and `Control.PlanningPurpose`. Verify the current assignment and approvals independently before acting.

## Adopt the lexicons

- Deploy the dictionaries with the protected runtime. Readers can adopt the compact read operation as they are upgraded and continue to use the canonical journal path during rollout.
- Leave historical revisions and existing documents in their original form. New Scribe transitions generate private notifications where applicable. Retrying a transition that already has a notification returns the same journal receipt and preserves that notification. Following an interrupted write, use the existing Scribe reconciliation and retry procedure.
- Retain published dictionary versions for replay. Publish a new version when a mapping changes. Keep symbols and their English terms unique across the Core Lexicon and its extensions. Use the canonical fallback when a reader has yet to load a version.
