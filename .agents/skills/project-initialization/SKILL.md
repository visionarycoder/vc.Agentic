---
name: "project-initialization"
description: "Initialize an authorized suite, reconcile a restart and collect evidence for the Governance ready gate before normal project work."
metadata:
  metadata-version: "1.0.0"
  title: "Project initialization"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Project initialization

Read the [project delivery workflow](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/software-delivery-governance/workflows/project-delivery.md#initialize-the-suite) at the adopted revision. Resolve suite ID, CEO launch revision, installer grant, expiry, permitted paths and independent observation. Refuse bootstrap outside the isolated scope.

1. Inventory existing stores, pending writes and grants. Resume the original launch. Reconcile conflicting or partially committed requests before new writes.
2. Confirm the Infrastructure AA design and authorized Infrastructure Developer installation under the launch grant. Reconcile [specialist assignments](../specialist-assignments/SKILL.md) as scope becomes known. Have the authorized operator use that workspace to establish the approved stores, Scribe, independent auditor and supervisor. The PM registers grants through the Scribe. Obtain independent audit and recovery health receipts. Keep upstream inputs read-only.
For Governance 2.16.0 and later, establish the [runtime directory](https://github.com/visionarycoder/vc.Governance/blob/a1e1bd9e6ff30780262e404ad6dc3d7c02a14ade/docs/software-delivery-governance/infrastructure/durable-context-and-rehydration.md#agent-runtime-directory) before normal dispatch. Confirm one trusted suite root across worktrees, authenticated human and remote-worker access, a protected runtime host, the EA-approved storage mapping, Git exclusions and approved portable records. If adopting from an older suite, pause writes, inventory and reconcile existing records and pending effects; publish and verify a portable baseline, compare reconstructed revisions, revoke old writers and qualify the adopted configuration. Never create a competing authority from a clone. The Infrastructure AA and authorized Infrastructure Developer own the implementation and deployment; the suite's Security Architect approves data classification. Preserve local-only private state and history until authorized migration is complete.

3. Register one ontology intake and one discovery intake for the PO. Normal dispatch waits for readiness. The [sample adapter](../../../samples/delivery/README.md) demonstrates restart-safe registration. Check the PO handoff and source references.
4. Run [qualification](../harness-qualification/SKILL.md) under the TA design. Confirm distinct decisions on the frozen report, revoke temporary grants and route the readiness record through the Scribe.
5. Run [delivery validation](../delivery-validation/SKILL.md) for ready. Return the launch, readiness receipt, active policy and any blocked addresses. Continue to [requirements completeness](../requirements-completeness/SKILL.md) only on authorized readiness.
