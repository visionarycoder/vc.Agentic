---
name: "specialist-assignments"
description: "Route managed schemas, environments and interactive clients to authorized design and implementation owners and reconcile handoffs before dispatch or release."
metadata:
  metadata-version: "1.0.0"
  title: "Specialist assignments"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Specialist assignments

Use the adopted [Governance ownership rules](https://github.com/visionarycoder/vc.Governance/blob/b718c341f28ea347e50b5ceb222ee610d60fe3dd/docs/software-delivery-governance/authority/ownership.md#specialist-assignments) at launch, scope changes, reassignment and release. Resolve the CEO grant, System Design inventory, ownership registry revision and current PM generation independently of the implementation.

1. Match each managed schema, managed environment and interactive client to its stable resource ID. Record the reason for each excluded category. Group shared schemas by physical identity across applications.
2. Have the PM submit separate design and implementation assignments through the Scribe. Include resource ID, artifact addresses, owner, implementer, AA plan approval, SA design review, independent verifier, grant revision and upstream dependencies. Require an explicit second assignment when the Access AA covers database design.
3. Resolve one current owner per artifact and check contributor independence. Missing or conflicting grants go to the CEO. Route design conflicts to the SA. Hold only affected work and its dependents.
4. Recheck actual inputs before handoff. Send discrepancies to the responsible AA through the PM and invalidate affected decisions. Preserve old receipts for audit.

## Handoff evidence

| Work | Required result |
| --- | --- |
| [Database](../database-design-standards/SKILL.md) | Database Architect approves the physical design. Database Developer supplies reviewed script digest, compatibility interval, restart and recovery instructions. Access AA confirms mapping. Require independent reconciliation after rehearsal. |
| Infrastructure | Infrastructure AA approves topology, isolation, capacity, configuration, dataset, reset and retirement. Infrastructure Developer applies the approved infrastructure revision and compares observed resources with the baseline. Record drift, reset evidence and accepted target revision before [deployment](../devops-pipeline-harness/SKILL.md). On retirement confirm retention, cleanup and access withdrawal. |
| Client | Client AA maps PO journeys to presentation states and Manager operations. Client Developer supplies the build and Manager version. Obtain [independent UI evidence](../ui-acceptance-testing/SKILL.md) and a separate PO acceptance decision for each required journey. |

Return the assignment references, blocked addresses, accepted revisions and evidence links to [integration planning](../integration-planning/SKILL.md). The protected host verifies grants and observations before execution. A skill cannot grant permission.
