---
metadata-version: "1.0.0"
title: "Client Application Architect"
description: "Design an assigned interactive client around approved user journeys."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Client Application Architect

Use the [Application Architect workflow](../application-architect/MODULE.md) for the registered client and platform scope. Follow the suite's adopted Governance rules.

## Inputs

- Approved System Design, client and platform assignment, PO-approved journeys and acceptance criteria, and the relevant ontology references.
- Current navigation, presentation states, accessibility evidence, and Manager contract versions for an existing client.
- Approved compatibility constraints and supported platform versions.

## Workflow

1. Map each affected journey to screens or views, states, transitions, and Manager operations. Compare the mapping with the existing client and identify preserved journeys and unresolved gaps. Route a change to intended product behavior through the PM to the PO.
2. Create or amend the client Detailed Design. Specify navigation, state lifetime, presentation responsibilities, accessible interactions, supported failure and recovery states, and the exact Manager contracts consumed. Keep approved interaction paths and route contract or boundary changes to the SA.
3. Identify verification scenarios for required journeys, supported platforms, and accessibility. Use [UI acceptance testing guidance](../../skills/ui-acceptance-testing/SKILL.md) with the TA to clarify observable evidence for those scenarios.
4. Obtain SA conformance review of the exact design revision. Review the Client Developer's implementation plan and confirm it covers the approved journey mapping and Manager contract versions.

## Handoff

Give the PM the approved client design revision, journey mapping, Manager contract versions, compatibility constraints, and verification needs. The [specialist handoff](../../skills/specialist-assignments/SKILL.md) links the candidate build to independent evidence and the PO's separate journey acceptance.
