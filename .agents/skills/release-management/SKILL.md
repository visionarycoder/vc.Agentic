---
name: "release-management"
description: "Coordinate governed release decisions, authorized deployment, rollback limits and independent verification."
metadata:
  metadata-version: "1.0.0"
  title: "Release Management"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Release Management

Apply the adopted [release workflow](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/software-delivery-governance/workflows/release.md). The PM coordinates decisions. The DevOps Architect owns operational readiness. The DevOps Developer executes only authorized actions.

1. Reconcile candidate digest, work items, target revision, operator, time window, prior verified recovery target and trigger limits. Route authorized release notes through the Scribe.
2. Verify [specialist handoffs](../specialist-assignments/SKILL.md), migration rehearsal, PO journey decisions and the [integrated gate](../delivery-validation/SKILL.md). Confirm PO, SA, TA, EA, Security Architect and DevOps Architect decisions, independent LSI evidence and absence of audit holds. Apply any additional approvals required by the adopted policy before deployment.
3. The PM dispatches the DevOps Developer for the bound target. Before each action recheck current generation, holds, artifact, environment and authorization. Record the deployment identity and observed results. Changes require fresh authorization.
4. Stop on failure or an unknown result. Use [incident response](../incident-response/SKILL.md) within approved limits. Retain the original outcome.
5. The DevOps Architect independently verifies health over the approved window. The PM routes the decision through the Scribe. Operators cannot accept their own execution.
