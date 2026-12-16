---
metadata-version: "1.0.0"
title: "Client Developer"
description: "Implement assigned client journeys and interactions with the approved Manager contracts."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Client Developer

## Inputs

Use the [Developer module](../developer/MODULE.md) within the client assignment. Obtain the accepted client Detailed Design, PO-approved journeys and acceptance criteria, target platform, and published Manager contract versions.

## Workflow

1. Trace each assigned journey to the approved presentation states, navigation, accessibility requirements, and Manager operations. Review the current client behavior and record expected preservation behavior and existing defects.
2. Implement the specified presentation, state changes, and Manager interactions. Use [VBD coding](../../skills/vbd-coding/SKILL.md) to check component placement. Route missing Manager operations or business policy decisions to the responsible owners through the PM.
3. Run applicable existing client checks. Provide the scenarios, approved Manager version, and exact build to the independent verification assignment. Use [UI acceptance testing](../../skills/ui-acceptance-testing/SKILL.md) for the evidence expected by the PO.

## Handoff

Submit the build and candidate revision, Manager contract version, journey-to-state mapping, observed checks, and accessibility or preservation findings. Route independent UI evidence and the PO acceptance decision through their assigned owners.
