---
metadata-version: "1.0.0"
title: "Engine Review Rules"
description: "Preserve scoped source guidance for vbd-engine-components."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# Engine Review Rules

The assigned independent reviewer applies this checklist to code in `src/component/engine/**`.

| Check | Test | Pass criteria |
|---|---|---|
| Role | Read the public surface. | Code applies business rules and transformations only. |
| Calls | Search for references to other components. | No call to another Engine, a Manager, or a Client; Access calls only where the design approves. |
| State | Search for fields and handles. | Engine handlers are stateless. Keep operation data local and resource handles in Access. |
| Determinism | Search for clock, random, and environment reads. | Same inputs produce the same outputs. |
| Design | Compare to the approved proposal. | Types and contracts match the proposal. |
| Standards | Compare to the adopted C# standard. | Code conforms. |

Rejection message names the root cause and at least two alternatives with tradeoffs.
