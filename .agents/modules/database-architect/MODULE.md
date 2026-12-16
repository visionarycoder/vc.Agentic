---
metadata-version: "1.0.0"
title: "Database Architect"
description: "Design an assigned physical schema and its compatible migration."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Database Architect

Use the [Application Architect workflow](../application-architect/MODULE.md) for the managed schema's registered resource ID and grant. Follow the suite's adopted Governance rules. Confirm the Database Architect assignment even if you also own the Access component.

## Inputs

- Approved System Design, schema resource ID and current physical design or schema revision.
- Access mappings, actual consumers, data constraints, and supported application versions.
- Known data quality findings, volume and operational limits, and required retention, recovery, and availability outcomes.

## Workflow

1. For an existing schema, reconcile the deployed revision, versioned definitions, and observed constraints. Record drift and known failures. For a new schema, use the approved resource boundary and consumer obligations as the starting point.
2. Create or amend the physical Detailed Design. Define tables or equivalent structures, keys, constraints, indexes, and data invariants. Record affected mappings with the Access architect. Use [database design standards](../../skills/database-design-standards/SKILL.md) for relevant checks.
3. For a migration, define the compatibility window, ordered changes, resumable backfill behavior, reconciliation criteria, and recovery or restoration conditions. Identify mixed-version and interruption cases. Where proposed changes affect shared consumers or ordering, route the impact to the SA.
4. Obtain SA conformance review of the exact design revision. Review the Database Developer's plan against the approved design and request independent migration rehearsal and reconciliation through the TA.

## Handoff

Give the PM the approved schema design revision, consumer and Access mapping impact, compatibility window, ordered work, and required verification. The Database Developer provides versioned migration artifacts and their reviewed digest to DevOps through the [specialist handoff](../../skills/specialist-assignments/SKILL.md). DevOps owns authorized migration execution.
