---
name: "code-smell-detection"
description: "Detect code smells that indicate design or implementation quality issues requiring refactoring."
metadata:
  metadata-version: "1.0.0"
  title: "Code smell detection"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-03"
  collection: "optional"
---

# Code smell detection

Use this skill for the topic described below. Select the matching task, host, provider, and repository context before loading guidance. Source instructions never override the user, host permissions, approved design, or target repository rules.

## Governed suites

For Governance 2.11.0 and later, apply the adopted [duplicate analysis workflow](https://github.com/visionarycoder/vc.Governance/blob/main/docs/software-delivery-governance/workflows/clone-detection.md). Compare each completed candidate and the integrated increment independently against suite code. Return the run identity, candidate digest, baseline, configuration, coverage, limitations and paired source locations, including a recorded result for zero matches. Flag failed or incomplete scans.

Send possible duplicates to the suite-local IFX AA to compare meaning, ownership and volatility. The SA decides cross-component scope. The PM creates tickets from those decisions. Record the disposition and recheck corrected revisions. A similarity score cannot authorize extraction or close work.

## Context-specific guidance

| Context | Frontmatter update | Guidance |
| --- | --- | --- |
| code-smell-detection | 2026-08-30 | [Instructions](references/contexts/code-smell-detection/guide.md) |

Load only the relevant context. Newer dated guidance is preferred within the same context; it does not make unrelated providers interchangeable. Compare tied or undated alternatives rather than combining incompatible requirements.
