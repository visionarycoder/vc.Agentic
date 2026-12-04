---
metadata-version: "1.0.0"
title: "Vbd Manager Authoring"
description: "Detailed patterns within the canonical component skill."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# VBD Manager Authoring

Agent keeps Managers orchestration-focused, stateless, and explicit about workflow ordering. Follow the [canonical handler standard](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/the-method/project-design/service-implementation-handlers.md); this skill describes its execution in Manager work.

## Handler implementation

- Before implementation, inspect the Surface Area and existing handlers/helpers for reuse. Keep internal handler entries discoverable, but never call another component's private handler. Route cross-component reuse candidates through the suite-local IFX Application Architect.
- Implement each assigned workflow in a separate handler under `Manager.<Capability>.Service/Internal/Handlers/`; keep its body out of the component operation method.
- Use sequential calls, assignments, returns, `if/else`, and loops as Manager control flow. Do not use `switch` for business decisions or put business rules, calculations, transformations, or complex predicates in the Manager.
- Load data through Access contracts and delegate business rules and comparisons to Engine handlers. For multiple objects, loop and call the relevant Engine operation.
- Branch stepwise on the returned `Success` property. Preserve/report `ErrorsCollection` and `FaultsCollection` according to the accepted workflow; neither collection's emptiness determines `Success`.
- Constructor-inject workflow collaborators. The component's approved handler router may use DI to create its selected internal handler.
- Name contract nouns, verbs, and handlers from the project ontology; use CRUD terms when those are business terms.

## When to Use

| Condition | Use |
|---|---|
| Agent writes `Manager.*` contracts or services | Use this skill |
| Agent moves workflow logic out of controllers, handlers, or jobs | Use this skill |
| Agent defines transaction scope across repositories or gateways | Use this skill |
| Agent orders persistence and event publication | Use this skill |
| Agent already routed through `vbd-intake-router` to Manager workflow work | Use this skill |

## When Not to Use

| Condition | Use |
|---|---|
| Rule is pure calculation or verification | Route to `vbd-engine-components` |
| Code talks directly to storage or ORM details | Route to `vbd-access-components` |
| Workflow contracts or messages need boundary DTO design | Route to `vbd-dto-authoring` |
| Workflow is long-lived scheduler or state machine | Use domain-specific workflow abstraction |

## Required Inputs

| Input | Required | Notes |
|---|---|---|
| Workflow goal | Yes | End-to-end business operation |
| Participating Engines | When needed | Approved rule or transformation contracts |
| Access contracts | When needed | Published business operations for resource access |
| Event and transaction scope | No | Post-commit events or multi-write coordination |

## Workflow

1. Agent names the workflow and defines start and end state.
2. Agent sequences data load, Engine calls, persistence, and event publication.
3. Agent keeps business rules in Engines and persistence details in Access code.
4. Agent verifies stateless construction, transaction scope, and event order.

Test: Run `dotnet build [project].csproj`.
Pass: Zero compile errors. Zero new layer violations in changed scope.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Manager repeats Engine verification | Return clear Engine result |
| Controller coordinates multiple Engines | Move workflow into Manager |
| Manager touches ORM entity graph directly | Route through Access contract |
| Manager stores request state in fields | Keep state local |

## Rule Matrix

| Rule | Agent verifies | Detection pattern | Fix |
|---|---|---|---|
| MGR-001 | Manager orchestrates instead of calculating or evaluating rules | Business formulas, policy evaluation, or complex predicates in Manager methods | Move rule to Engine; retain simple response-based `if/else` flow in Manager |
| MGR-002 | Manager scope owns workflow ordering | Controller, handler, or job sequences Engines directly | Move workflow into Manager |
| MGR-003 | Manager depends on Access contracts only | Direct `DbContext`, ORM entity, or storage SDK usage | Call contract interface |
| MGR-004 | Transaction scope is explicit | Multi-write workflow with hidden repository transaction | Open transaction at Manager scope |
| MGR-005 | Event publication follows durable persistence | Event emitted before commit or after failed save | Commit first, then publish |
| MGR-006 | Manager state stays stateless | Mutable instance fields or cached request data | Keep state local to method |
| MGR-007 | Naming exposes workflow intent | Utility-style names hide business operation | Rename to `<Capability>Manager` and explicit method name |
| MGR-008 | Workflow collaborators stay constructor-injected | Service location or manual collaborator construction in business logic | Inject collaborators; use DI resolution only at the approved handler-router boundary |

## Pattern Matrix

| Scenario | Use | Avoid |
|---|---|---|
| One Engine, one repository | Manager loads, calls Engine, saves | Controller calls Engine and repository |
| Multi-write workflow | One explicit transaction scope | Repository-owned nested transactions |
| Post-commit event | Publish after save succeeds | Publish before durable state |
| Cross-Engine workflow | Manager orders Engine calls | Engine calls Engine for orchestration |

## Verification Matrix

| Test | Run | Pass |
|---|---|---|
| Compile verification | `dotnet build [project].csproj` | Zero compile errors |
| Scope verification | Search changed files for `DbContext`, storage SDK types, or domain formulas in Manager code | Zero unauthorized matches |
| Behavior verification | Run `dotnet test [test-project].csproj --filter Manager` when tests exist | Zero failing tests |

## Verification Checklist

Agent verifies:
- [ ] Manager methods orchestrate only
- [ ] Engines own rules and transformations
- [ ] Access contracts hide persistence details
- [ ] Transaction scope is explicit for multi-write workflows
- [ ] Events publish after durable state changes
