---
name: "delivery-validation"
description: "Check Governance delivery and LSI records against independently obtained baselines before enabling planning, implementation, promotion or closure."
metadata:
  metadata-version: "1.0.0"
  title: "Delivery validation"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-05"
  collection: "optional"
---

# Delivery validation

Read the [validator contract](https://github.com/visionarycoder/vc.Governance/blob/d9ca619458eefb64f8eedee11ae0ecb0ec57c29c/tools/TOOLS.md#project-delivery) from the suite's adopted Governance revision. The protected caller selects ready for startup, planned for implementation, integrated for feature acceptance or promotion and closed for full reconciliation. From Governance 2.18.1 use the design check before dependent design dispatch. Reconcile each approved business domain with its authenticated PO approval and Scribe ontology publication at design and planned. Reject a producer-selected gate or inventory.

Use an independently built validator from the adopted revision. Run the following with protected paths and retain the exit status, invocation, input digests, validator revision and output.

```text
dotnet GovernanceValidator.dll --delivery <gate> <scope.json> <delivery.json> [suite-root]
dotnet GovernanceValidator.dll --integrity <change-set.lsi.json>
```

Check LSI for each applicable Change Set. Retrieve each decision, receipt, current grant, dependency and hold independently. Verify scope, runtime, contributor separation, candidate and generation immediately before acting. A successful structural check alone grants no permissions. On discrepancy withhold the transition, preserve evidence, route through the PM and rerun after reconciliation.

For Governance 2.13.0 the [reference adapter](../../../samples/delivery/README.md) also checks the embedded work rules. Keep the sole Scribe writer separate from workers. Confirm the durable receipt before notifying the indicated recipient.

For Governance 2.14 and later independently verify [specialist handoffs](../specialist-assignments/SKILL.md) before accepting affected work. Check the PO decision for every required journey against the exact candidate and criteria revision. Reject missing, stale or negative decisions even when automated checks pass.
