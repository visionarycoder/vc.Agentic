---
name: "incident-response"
description: "Coordinate incident observation, bounded recovery and independent confirmation under the current release assignment."
metadata:
  metadata-version: "1.0.0"
  title: "Incident Response"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Incident Response

Apply the adopted [production feedback procedure](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/software-delivery-governance/workflows/production-feedback.md). The DevOps Architect coordinates response. The DevOps Developer acts within the current PM assignment.

1. Preserve independent telemetry, affected revisions, impact and last confirmed state. Notify the PM and DevOps Architect. Route control concerns to the Security Architect and unresolved authority or risk to the CEO.
2. Check the current PM generation, trigger, approved action, target, expiry and evidence channel before mitigation. Use only authorized recovery. Reconcile uncertain outcomes before retry. During a PM stall follow supervisor recovery and continue observations and alerts.
3. Route the timeline, evidence and corrective requests through the PM and Scribe. Keep sensitive data out of incident records. Route code fixes through normal Change Set and [release](../release-management/SKILL.md) controls.
4. The DevOps Architect independently confirms restoration and data integrity. The TA accepts applicable regression evidence. The Security Architect confirms affected controls. The PM closes only after recording decisions, risks and follow-up work.
