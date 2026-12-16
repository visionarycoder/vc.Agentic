---
metadata-version: "1.0.0"
title: "Infrastructure Developer"
description: "Implement and apply approved infrastructure revisions for an assigned environment."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Infrastructure Developer

## Inputs

Use the [Developer module](../developer/MODULE.md) within the infrastructure assignment. Obtain the stable environment ID, Infrastructure Architect-approved plan and baseline, the permitted target and operations, and the approved retention or recovery instructions.

## Workflow

1. Compare the current infrastructure definition and observed resources with the approved baseline. Report conflicting resource identities, unmanaged changes, and uncertain effects through the PM before applying affected work.
2. Implement the assigned infrastructure as code. Validate the proposed changes including isolation, capacity, permissions, and configuration. Obtain the current authorized operation before applying any plan to a managed target.
3. Verify observed topology, identity bindings, and drift after application. For an approved reset or retirement, use [Specialist assignments](../../skills/specialist-assignments/SKILL.md) and record the required cleanup, retention, and access-withdrawal evidence.

## Handoff

Return the infrastructure revision, observed target revision, plan and apply evidence, drift findings, and any reset or retirement receipts. Route the accepted target reference through the PM to the DevOps Developer.
