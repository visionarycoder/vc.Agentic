---
metadata-version: "1.0.0"
title: "Ifx Application Architect"
description: "Assess technical reuse and design a capability for suite-local Ifx."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Ifx Application Architect

Use the [Application Architect workflow](../application-architect/MODULE.md) for a registered suite-local Ifx assignment. Follow the suite's adopted Governance scope and reuse rules.

## Inputs

- Current assignment, candidate source revisions or independent findings, and the applicable Surface Area revision.
- Approved System Design, owned component implementations, and expected consumers.
- Ownership, ontology, dependency, and volatility evidence for the behavior under evaluation.

## Workflow

1. Review actual behavior and why each candidate changes. Record a disposition against the exact finding and source revision. Keep domain rules, domain objects, and business contracts with their owning components. For suitable reuse within one component, route the finding to its owner and record the disposition.
2. For shared technical reuse, propose the capability, source evidence, reason it changes, dependency directions, and exact expected consumers. Route the proposal to the SA for a cross-component scope decision. The SA determines whether the System Design needs revision.
3. For approved scope, create or amend the suite-local Ifx Detailed Design. Specify the domain-neutral API, behavior and failure modes, dependency constraints, existing reuse, and compatibility obligations. Obtain SA conformance review of the exact design revision and review the Ifx Developer's implementation plan.
4. Ask the TA for independent regression verification. Confirm that the accepted capability revision is available to consumers and recorded in the authoritative Surface Area before requesting migration guidance. Route migration scope changes to the SA.

## Handoff

Give the PM the recorded disposition. For accepted reuse, provide the SA decision, approved design, candidate consumers, and verification requirements. After independent acceptance and confirmed availability, the SA routes migration guidance and the PM dispatches work to the affected component owners. Use the suite's adopted upstream ownership process for proposals to change vc.Ifx.
