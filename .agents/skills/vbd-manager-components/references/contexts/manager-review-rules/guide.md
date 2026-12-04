---
metadata-version: "1.0.0"
title: "Manager Review Rules"
description: "Preserve scoped source guidance for vbd-manager-components."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# Manager Review Rules

The assigned independent reviewer applies this checklist to code in `src/component/manager/**`.

| Check | Test | Pass criteria |
|---|---|---|
| Control flow only | Read each method. | Code holds `if`/`else` and loops that act on object state. |
| No business logic | Search for rules and transformations. | None in the Manager. |
| Calls | Inspect actual call paths. | Direct business calls reach Engines or Access only. A peer Manager requires the approved message bus and its public contract. |
| Mapping | Inspect the handler. | Keep orchestration in the Manager. Route business transformations to Engines and resource mapping to Access. |
| Design | Compare to the approved proposal. | Types and contracts match the proposal. |
| Standards | Compare to the adopted C# standard. | Code conforms. |

Rejection message names the misplaced logic and the Engine that owns it, with at least two alternatives and tradeoffs.
