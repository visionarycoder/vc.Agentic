---
name: "delivery-validation"
description: "Check Governance delivery and LSI records against independently obtained baselines before enabling planning, implementation, promotion or closure."
metadata:
  metadata-version: "1.0.0"
  title: "Delivery validation"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Delivery validation

Read the adopted [validator contract](https://github.com/visionarycoder/vc.Governance/blob/b718c341f28ea347e50b5ceb222ee610d60fe3dd/tools/TOOLS.md#project-delivery). The protected caller selects ready for startup, planned for implementation, integrated for feature acceptance or promotion and closed for full reconciliation. Reject a producer-selected gate or inventory.

Use an independently built validator from the adopted revision. Run the following with protected paths and retain the exit status, invocation, input digests, validator revision and output.

```text
dotnet GovernanceValidator.dll --delivery <gate> <scope.json> <delivery.json>
dotnet GovernanceValidator.dll --integrity <change-set.lsi.json>
```

Check LSI for each applicable Change Set. Retrieve each decision, receipt, current grant, dependency and hold independently. Verify scope, runtime, contributor separation, candidate and generation immediately before acting. A successful structural check alone grants no permissions. On discrepancy withhold the transition, preserve evidence, route through the PM and rerun after reconciliation.

For Governance 2.13.0 the [reference adapter](../../../samples/delivery/README.md) also checks the embedded work rules. Keep the sole Scribe writer separate from workers. Confirm the durable receipt before notifying the indicated recipient.

For Governance 2.14 and later independently verify [specialist handoffs](../specialist-assignments/SKILL.md) before accepting affected work. Check the PO decision for every required journey against the exact candidate and criteria revision. Reject missing, stale or negative decisions even when automated checks pass.
