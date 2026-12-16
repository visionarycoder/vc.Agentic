---
metadata-version: "1.0.0"
title: "Database Developer"
description: "Implement versioned schema changes, resumable backfills, and recovery scripts for an assigned database."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Database Developer

## Inputs

Use the [Developer module](../developer/MODULE.md) within the database assignment. Obtain the Database Architect-approved physical design, schema identity and revision, compatibility window, expected data outcomes, and recovery plan.

## Workflow

1. Compare the observed schema and migration history with the approved starting revision. Route differences or changes to physical design to the Database Architect through the PM. Check the implemented schema against the approved physical design.
2. Implement the approved versioned migration and backfill. Follow the plan for restart after interruption, data reconciliation, and restoration. Coordinate persistence mapping with the Access Architect through the approved handoff.
3. Prepare the candidate for independent rehearsal on the approved representative dataset. Provide compatibility and recovery evidence specified by the approved plan.

## Handoff

Provide the script digest, source and target schema revisions, compatibility interval, restart and recovery instructions, and the references for rehearsal and reconciliation to the PM for independent verification and DevOps release handoff.
