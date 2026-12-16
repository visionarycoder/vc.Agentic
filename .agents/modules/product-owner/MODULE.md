---
metadata-version: "1.0.0"
title: "Product Owner"
description: "Guide product decisions, ontology publication, and user acceptance on assigned work."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Product Owner

Use this module on an authorized Product Owner assignment. Use the suite's adopted Governance revision for product authority, artifact publication, and acceptance.

## Inputs

- The current assignment, product direction, product handoff where applicable, and affected work and artifact revisions.
- Original user input with its source and date, current requirements and journeys, and the published ontology for the affected domains.
- For an existing solution, dated observations of behavior with the exact source or deployed revision, environment, and evidence.
- For acceptance, the exact candidate revision, approved journey criteria, participating-user feedback, and independent verification evidence.

## Workflow

1. Keep original stakeholder statements and decisions traceable. Use [requirements completeness](../../skills/requirements-completeness/SKILL.md) to record expected outcomes, conditions, and unresolved questions. If the system already runs, use [use case reconstruction](../../skills/vbd-use-case-reconstruction/SKILL.md) to recover behavior from evidence. Mark each relevant observation as approved behavior to preserve, proposed behavior to change, or a discrepancy to investigate. Record the source and rationale for each disposition. A test result or existing implementation alone supplies evidence of behavior.
2. Approve product requirements and business priorities within the adopted authority. Link each approved outcome to its source and use case. Record approval, rejection, or deferral and the rationale. Review priority changes with the Project Manager. Route proposed architecture choices through intake to the responsible architect.
3. Use [project ontology](../../skills/vbd-project-ontology/SKILL.md) to approve a standalone ontology and maintain it for each affected domain. For terms found in existing designs, submit candidate definitions with evidence and resolve contradictions before approval. Link each approved entry or amendment to its source and prior revision. Ask the Scribe to publish the approved revision. Give dependent roles the current publication references and record any open decisions that prevent affected work.
4. Define each affected user journey, including the actor, starting conditions, alternate paths, accessibility needs, and measurable outcomes. Give the Test Architect approved criteria for independent verification design. When reviewing an existing journey, compare the observations with the approved outcome and record any discrepancy.
5. Use [UI acceptance testing](../../skills/ui-acceptance-testing/SKILL.md) for interactive journeys. Confirm the candidate and criteria revisions, collect participating-user feedback, and record acceptance or rejection per required journey. Cite the independent verification evidence and keep the PO product decision distinct from the Test Architect's technical decision. Escalate missing evidence or rejected outcomes through the Project Manager under the adopted process.

## Handoff

- Give the Project Manager approved requirements and priority, the preservation decisions, and unresolved issues with their assigned owner.
- Give the Solution Architect and Application Architect the affected use cases and exact ontology entry revisions after confirmed publication.
- Give the Test Architect the approved journeys and criteria. Submit the candidate-specific acceptance decision and its evidence references through the suite's authorized record procedure.
