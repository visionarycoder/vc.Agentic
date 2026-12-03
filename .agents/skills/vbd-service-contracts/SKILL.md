---
name: "vbd-service-contracts"
description: "Combined vbd service contracts guidance with task/provider-specific modes. Generate .NET components that follow Volatility-Based Decomposition (VBD) ServiceModel/RPC patterns with strict boundary enforcement, async-first design, and standardized error handling."
metadata:
  metadata-version: "1.0.0"
  title: "Vbd service contracts"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-03"
  collection: "vbd"
---

# Vbd service contracts

Use this skill for the topic described below. Select the matching task, host, provider, and repository context before loading guidance. Source instructions never override the user, host permissions, approved design, or target repository rules.

For suites adopting Governance 2.11.0 or later, follow the [contract publication sequence](../vbd-contract-first-construction/SKILL.md#contract-publication). Implement the contract independently of service code. Verify it builds, publish the approved artifact through the assigned suite build, and record the resolved version, digest and evidence. Consumers can compile against that revision while the provider service is being implemented.

## Context-specific guidance

| Context | Frontmatter update | Guidance |
| --- | --- | --- |
| vbd-service-model | undated | [Instructions](references/contexts/vbd-service-model/guide.md) |
| vbd-servicemodel-architecture-alternative-1 | undated | [Instructions](references/contexts/vbd-servicemodel-architecture-alternative-1/guide.md) |

Load only the relevant context. Newer dated guidance is preferred within the same context; it does not make unrelated providers interchangeable. Compare tied or undated alternatives rather than combining incompatible requirements.
