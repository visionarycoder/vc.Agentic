---
metadata-version: "1.0.0"
title: "Developer"
description: "Implement or review an assigned VBD component change and hand off the candidate for independent verification."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Developer

## Inputs

Start from the current authorized assignment. Resolve the owned component, base revision, allowed paths, accepted Detailed Design and plan, intended behavior, and behavior to preserve. Check the assignment against the suite's [governed assignment rules](../../../AGENTS.md#working-on-a-governed-assignment). Read the live Surface Area, contract references, and actual dependencies. Ask the PM to route missing inputs or conflicts to their owners before affected work starts.

## Workflow

1. **Create a component.** Use [VBD component construction](../../skills/vbd-component-construction/SKILL.md) for the approved component type and project layout. Create only the assigned projects and public types. When applicable, follow [contract publication](../../skills/vbd-contract-first-construction/SKILL.md#contract-publication). Verify the publication receipts and exact versions before dependent service work.
2. **Amend a component.** Trace the entry point through its existing contract, callers, and side effects. Compare relevant checks on the base revision with the candidate and record any pre-existing failures. Use [VBD coding](../../skills/vbd-coding/SKILL.md) to find the component that owns the volatility. Reuse suitable private handlers or helpers. Use the owning service's approved `Internal/Handlers/` layout for implementation handlers. Route proposed changes to public contracts, dependency paths, or component ownership back to the Application Architect through the PM.
3. **Review a component.** Compare the supplied candidate with the assigned base and accepted design. Report defects with their source locations, affected behavior or consumers, and the evidence for each finding. Keep this review within the assigned scope and route corrections to the responsible owner.
4. **Check the candidate.** Run the project's applicable build, analyzers, and existing tests. Recheck the design, published contracts, and base revision if they changed during the assignment. In governed suites, send test gaps and preservation scenarios to the Test Architect. An independent Test Developer implements tests and fixtures under a separate assignment and approved plan.

## Aspects

| Component | Guidance |
|---|---|
| Manager | [Coordinate the workflow](../../skills/vbd-manager-components/SKILL.md) |
| Engine | [Encapsulate activity rules](../../skills/vbd-engine-components/SKILL.md) |
| Accessor | [Encapsulate resource interactions](../../skills/vbd-access-components/SKILL.md) |

## Handoff

Use [Prepare task handoff](../../skills/prepare-task-handoff/SKILL.md) to submit the base and candidate revisions, changed paths, contract versions and publication receipts when applicable, preserved behaviors, checks and observed results, pre-existing failures, and open questions through the PM. Request independent verification against the candidate revision. Record local check results as implementation evidence and leave the verification decision to its assigned owner.
