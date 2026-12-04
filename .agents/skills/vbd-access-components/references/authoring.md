---
metadata-version: "1.0.0"
title: "Vbd Access Authoring"
description: "Detailed patterns within the canonical component skill."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# VBD Access Authoring

Agent keeps Access code query-focused, infrastructure-aware, and free of business rules. Follow the [canonical handler standard](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/the-method/project-design/service-implementation-handlers.md); this skill describes its execution in Access work.

## Handler implementation and routing

- Inspect Surface Area and existing Access handlers/helpers before implementation. Reuse within the owning component; route cross-component reuse candidates through the suite-local IFX Application Architect.
- Place resource-specific handlers under `Access.<Capability>.Service/Internal/Handlers/`. Keep the component's storage or resource implementation in those handler types; the operation method only routes and delegates.
- For generic `GetAsync<T>`, `FindAsync<T>`, `SaveAsync<T>`, `DeleteAsync<T>`, and similar operations, switch on `typeof(T)` to select the matching handler and use DI to create it. The handler is not defined inline in the operation method.
- Keep resource-specific implementation behind the Access contract. Use `Success`, `ErrorsCollection`, and `FaultsCollection` in returned component responses; faults may accompany either success outcome.
- Name public nouns, verbs, and handler operations from the approved ontology. CRUD verbs are appropriate when they are business terms.

## When to Use

| Condition | Use |
|---|---|
| Agent writes `Access.*.Contract`, `Access.*.Service`, or `Access.*.Orm.*` code | Use this skill |
| Agent reviews repository shape, `DbContext` usage, or projection drift | Use this skill |
| Agent fixes caller references to ORM types or concrete repositories | Use this skill |
| Agent standardizes Access scaffolding across features | Use this skill |
| Agent already routed through `vbd-intake-router` to Access capability work | Use this skill |

## When Not to Use

| Condition | Use |
|---|---|
| Workflow orchestration belongs in a Manager | Route to `vbd-manager-components` |
| Business rules belong in an Engine | Route to `vbd-engine-components` |
| Type is request or response transport only | Route to `vbd-dto-authoring` |

## Required Inputs

| Input | Required | Notes |
|---|---|---|
| Data scope | Yes | Entity set, external dataset, or aggregate root |
| Storage technology | Yes | EF Core, SQL adapter, storage SDK, or external system adapter |
| Query shape | Yes | Lookup, list, paging, projection, or mutation |
| Mapping target | No | Contract DTO, entity, or adapter result |

## Workflow

1. Agent classifies the Access scope and owning contract.
2. Agent applies the rule matrix before writing repository or adapter code.
3. Agent keeps query composition, mapping, and persistence scope explicit.
4. Agent verifies caller scope, `DbContext` lifetime, and materialization points.

Test: Run `dotnet build [project].csproj`.
Pass: Zero compile errors. Zero new layer violations in changed scope.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Repository returns `List<T>` for convenience | Return query or explicit projection |
| Repository verifies policy rules | Move rule to Engine |
| Manager references ORM entity directly | Return contract DTO |
| Access helper hides side effects | Keep persistence calls explicit |

## Rule Matrix

| Rule | Agent verifies | Detection pattern | Fix |
|---|---|---|---|
| ACC-001 | Access contract owns business operations | Callers depend on concrete repositories or ORM projects | Expose only the business contract. Keep repository interfaces internal to Access |
| ACC-002 | Repository code contains no business rules | Pricing logic, policy branching, or domain verification in repository methods | Move rule to an Engine |
| ACC-003 | Query composition stays server-side | Repository materializes early, then filters in memory | Keep IQueryable inside Access and materialize bounded contract results |
| ACC-004 | `DbContext` lifetime stays scoped | Manual `new`, singleton context, static cache, or manual disposal | Inject scoped context through dependency injection |
| ACC-005 | Mapping stays at the Access scope | Controller or Manager maps ORM entities inline | Map inside Access service or mapper |
| ACC-006 | Method names expose persistence intent | Generic helper names hide query or mutation behavior | Rename to explicit query or mutation names |
| ACC-007 | Access code exposes scope-owned DTOs | Higher layers consume ORM entities directly | Map to contract types before return |
| ACC-008 | Transactions stay outside repository orchestration | Repository opens multi-step workflow transaction | Keep resource transactions in Access and coordinate workflow steps in the Manager |

## Pattern Matrix

| Scenario | Use | Avoid |
|---|---|---|
| Read-only list | Filter, project and materialize in Access | `ToList()` before filtering |
| Single aggregate save | Scoped repository or adapter method | Static context reuse |
| External adapter call | Access gateway behind contract | HTTP or SDK call from Manager |
| Cross-layer DTO handoff | Contract DTO mapped at Access scope | ORM entity leak into Web API |

## Verification Matrix

| Test | Run | Pass |
|---|---|---|
| Compile verification | `dotnet build [project].csproj` | Zero compile errors |
| Scope verification | Search changed files for `new DbContext`, static context fields, or business formulas | Zero unauthorized matches |
| Query verification | Review changed queries for provider-side filtering and projection | Zero early materialization defects |

## Verification Checklist

Agent verifies:
- [ ] Access contracts live in `Access.*.Contract`
- [ ] Repository code contains no business rules
- [ ] Query composition stays provider-side until Access materializes bounded contract results
- [ ] `DbContext` or storage client lifetime stays scoped
- [ ] Mapping stays inside Access scope
