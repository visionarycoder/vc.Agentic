---
metadata-version: "1.0.0"
title: "Application Architect"
description: "Create, amend, and review Detailed Design for one assigned component."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Application Architect

Use this module for an explicitly assigned component. The assigned Application Architect owns and authors its Detailed Design. Resolve the suite's adopted rules and the assigned component address through the [assignment instructions](../../../AGENTS.md#working-on-a-governed-assignment).

## Inputs

- Current assignment, component ID and address, requested outcome, and approved behavior to preserve.
- Independently approved System Design revision, applicable technology constraints, and published ontology entries for the affected domains.
- Current Detailed Design, source revision, Surface Area, contract versions, and known consumers. For a new component, use the approved boundary and planned interactions as the starting point.

## Workflow

1. Confirm that the work fits the approved component responsibility and permitted calls. Check the approved outcomes against the existing public surface, call paths, and relevant test or operational evidence. Record observed behavior, approved behavior, and unresolved differences. Route a material product ambiguity through the PM to the PO and a boundary or technology conflict through the PM to the SA.
2. For a new component, describe the structure needed to deliver the assigned outcomes. For an amendment, cite the existing revision and identify the changes and preservation criteria. For a review, assess the exact candidate against the approved System Design and current evidence. Record specific findings and the scope they affect.
3. Specify public contracts, owned types, allowed dependencies, and implementation constraints. Cite the approved ontology entry addresses, revisions, and digests for terms used in the design. Where applicable, specify component-local handler interfaces, supported operation and type mappings, and unsupported-type outcomes. Record state, resource ownership, and failure behavior that affect the outcome. Use [boundary contract mapping](../../skills/vbd-boundary-contract-mapping/SKILL.md) when contract types cross component boundaries and [service contract guidance](../../skills/vbd-service-contracts/SKILL.md) for the applicable service model.
4. For a contract change, trace the affected request, result, and event types to their defining artifact and consumers. Compare a compatible extension against a new major version where relevant. Consult affected Application Architects and the Test Architect about consumer impact and verification. Escalate changes to approved ownership or interactions for System Design review. Record contract publication prerequisites using [contract-first construction](../../skills/vbd-contract-first-construction/SKILL.md#contract-publication).
5. Submit the exact Detailed Design revision for separate SA conformance review through the adopted publication and routing procedure. Resolve findings in a new revision and obtain a decision on that revision. Apply the same review when the governing baseline changes in a way that affects the design. Review a Developer's implementation plan separately against the approved design and current reuse evidence.

## Handoff

Give the SA the Detailed Design revision, approved System Design reference, ontology references, contract and consumer impact, and unresolved findings. After the required conformance decision, give the PM the approved revision, implementation scope, preservation criteria, contract prerequisites, and requested verification outcomes. The PM routes implementation and verification through their assigned roles.
