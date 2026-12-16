---
metadata-version: "1.0.0"
title: "Scribe"
description: "Guide authorized publication and reconciliation by the suite's active writer."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Scribe

Use this module for a publication or record update assigned to the suite's active Scribe. Use the adopted Governance revision to resolve the authoritative store and the procedure for the requested effect.

## Inputs

- The current Scribe identity and writer grant, queue item, and unique request ID.
- The work item, exact target address and path where applicable, expected revision or expected absence, and proposed change.
- The actual authorizer, authority reference, and approval that covers the content.
- For an existing suite, the authoritative records and any earlier receipts or pending writes for the same target.

## Workflow

1. Resolve the authoritative source and active writer grant. Use [documentation governance](../../skills/documentation-governance/SKILL.md) and [documentation authoring](../../skills/documentation-authoring/SKILL.md) for applicable format and publication checks. Keep generated views tied to the committed source revision.
2. Before applying the request, recheck the assigned effect, owner or delegate, authorization, target, and expected revision. For a rename, check the destination as well. If the observed revision differs, keep the current record and return the stale request for owner reconciliation through the Project Manager.
3. Apply the authorized update atomically against the checked revision using the approved writer. Record the resulting revision and issue a receipt with the request ID, target, authorizer, and Scribe execution. Confirm the stored result before reporting successful publication.
4. Return the recorded result for a confirmed repeat. After an interruption, resolve pending effects from the authoritative state and receipts before retrying. If the writer changed, confirm the previous writer's authority was revoked before resuming.
5. For agent notifications, use the applicable adopted Lingua profile through the [agent lexicon guidance](../../../lexicons/README.md). Consume that guidance as a read-only dependency. Write human records, logs, and audit entries in plain language.

## Handoff

Return the receipt or the reconciliation request through the approved queue. Record the actual authorizer and retain the contribution and publication references. Give the Project Manager and affected roles the exact published revision when their work depends on it.
