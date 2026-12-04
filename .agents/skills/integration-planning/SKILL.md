---
name: "integration-planning"
description: "Sequence actual VBD interactions from approved scope and identify the earliest end-to-end use case, publication dependencies and independent checks."
metadata:
  metadata-version: "1.0.0"
  title: "Integration planning"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Integration planning

Use the adopted [integration procedure](https://github.com/visionarycoder/vc.Governance/blob/b718c341f28ea347e50b5ceb222ee610d60fe3dd/docs/software-delivery-governance/workflows/project-delivery.md#plan-and-prove-integration). Obtain approved System Design interactions from the SA and verification design from the TA. For each required ID bind the requirement revision, ordered participant calls, contracts, external resources, environment, test data, cleanup and substitute retirement conditions.

Reconcile [specialist assignments](../specialist-assignments/SKILL.md) and bind applicable migration digests, accepted target revisions and client journey IDs to the plan. The PM schedules the earliest complete use case by PO priority and dependency readiness. Separate [contract publication](../vbd-contract-first-construction/SKILL.md) from service readiness. A published contract enables consumer construction. Require the actual provider and consumer builds for integration. Verify the planned gate through [delivery validation](../delivery-validation/SKILL.md) before implementation.

Independent Test Developers compare success, failure and recovery effects against the frozen plan. Record a distinct receipt for each outcome. On changes, invalidate affected runs, preserve unrelated decisions and request reassignment. Return actual build references, TA decision and integrated gate evidence before promotion.
