---
name: "requirements-completeness"
description: "Review an approved scope for missing requirements, assign unresolved questions and bind measurable acceptance criteria to the planned gate."
metadata:
  metadata-version: "1.0.0"
  title: "Requirements completeness"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-07"
  collection: "optional"
---

# Requirements completeness

Retrieve the independent scope inventory and original inputs. Reconcile selected IDs and dependencies against the PO priority revision. Consult the adopted [review matrix](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/software-delivery-governance/workflows/project-delivery.md#review-requirements-before-committing-work) and [ontology](../vbd-project-ontology/SKILL.md).

For Governance 2.18.6 and later, identify implementation prescriptions in the original inputs during requirements review. Record the source revision, affected outcomes and business need. Route placement and dependency conflicts through the PM to the SA. Route changes to approved requirements or business meaning to the PO. Keep dependent design on hold until the applicable decisions are recorded.

For each interactive use case obtain PO-owned journey IDs, actors, preconditions, success and exception paths, accessibility criteria and UAT expectations. Link them to the scope revision.

For every matrix row request a disposition from the designated owner. Record a measurable workload, window, threshold and pass rule or an observable example with expected outcome. Obtain the TA verification design and decision references. Record rationale for every permitted exclusion. Keep unresolved questions, due dates, owners and dependent IDs visible. Never fill missing targets with sample values.

Have the PM isolate affected dependencies and route changes through their owners. Reconcile revised scope bytes, preserve earlier decisions and invalidate affected checks. Return the reviewed IDs, review receipts and remaining holds to [integration planning](../integration-planning/SKILL.md).
