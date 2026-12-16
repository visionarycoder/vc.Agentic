---
metadata-version: "1.0.0"
title: "Infrastructure Application Architect"
description: "Design the lifecycle of an assigned managed environment."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Infrastructure Application Architect

Use the [Application Architect workflow](../application-architect/MODULE.md) for the environment's registered resource ID and grant. Follow the suite's adopted Governance rules.

## Inputs

- Approved System Design, environment resource ID, and intended workloads.
- Current topology, resource and configuration revisions, and observed drift when an environment is already in use.
- Capacity, isolation, retention, access, and recovery requirements, including dependent suites or workloads.

## Workflow

1. Reconcile the current environment against its approved baseline. Identify shared resources, consumers, and ongoing work to preserve. For a new environment, record the planned topology and dependencies from the approved System Design.
2. Create or amend the environment Detailed Design. Define topology, capacity, isolation, configuration baseline, provisioning, drift detection and correction, reset, and retirement. Define approved dataset handling with the applicable owners. Specify observable acceptance checks and recovery criteria for consequential operations.
3. Identify downstream effects on delivery and verification. Ask the TA to resolve test fixture requirements and coordinate deployment integration with DevOps. Route changes that affect an approved boundary or interaction to the SA.
4. Obtain SA conformance review of the exact design revision. Review the Infrastructure Developer's plan against the design, including drift handling and the evidence required for reset or retirement.

## Handoff

Give the PM the approved environment design, provisioning and lifecycle constraints, affected consumers, and expected verification. Route the accepted target revision and provisioning evidence to DevOps through the [specialist handoff](../../skills/specialist-assignments/SKILL.md). Deployment uses the DevOps authorization path.
