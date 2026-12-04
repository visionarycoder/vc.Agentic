---
metadata-version: "1.0.0"
title: "Vbd Engine Authoring"
description: "Detailed patterns within the canonical component skill."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-04"
---

# VBD Engine Authoring

Agent keeps Engines focused on business rules, deterministic transforms, and stateless design. Follow the [canonical handler standard](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/the-method/project-design/service-implementation-handlers.md); this skill describes its execution in Engine work.

## Handler implementation

- Inspect Surface Area and existing Engine handlers/helpers before implementation. Reuse within the owning component; route cross-component reuse candidates through the suite-local IFX Application Architect.
- Implement the assigned small rule or transformation step in a separate handler under `Engine.<GerundCapability>.Service/Internal/Handlers/`. The component operation delegates to that DI-created handler.
- Keep handlers stateless and deterministic. Do not access resources or orchestrate a workflow in an Engine.
- Return the Ifx response shape: `Success`, `ErrorsCollection`, and `FaultsCollection`. Set `Success` from the operation outcome; do not derive it from collection emptiness. A nonfatal fault can accompany success; a fault that prevents the required outcome can accompany failure.
- Use ontology terms for rule, transformation, request, and response names.

## When to Use

| Condition | Use |
|---|---|
| Agent writes `Engine.*` code | Use this skill |
| Agent extracts rules from Managers, handlers, or repositories | Use this skill |
| Agent reviews domain verification or calculations | Use this skill |
| Agent replaces infrastructure calls in business code | Use this skill |
| Agent already routed through `vbd-intake-router` to Engine capability work | Use this skill |

## When Not to Use

| Condition | Use |
|---|---|
| Code coordinates workflow steps | Route to `vbd-manager-components` |
| Code loads or saves data | Route to `vbd-access-components` |
| Code defines boundary contracts | Route to `vbd-dto-authoring` |

## Required Inputs

| Input | Required | Notes |
|---|---|---|
| Business capability | Yes | Rule set, decision, or calculation |
| Inputs and outputs | Yes | Domain types, result types, or value objects |
| Allowed dependencies | No | Clock, logger, verifier, or policy helper |
| Caller scope | No | Manager, job, or handler |

## Workflow

1. Agent writes one sentence that defines the Engine capability.
2. Agent moves all infrastructure access outside the Engine scope.
3. Agent keeps dependencies immutable and method state local.
4. Agent verifies deterministic behavior, naming, and test scope.

Test: Run `dotnet build [project].csproj`.
Pass: Zero compile errors. Zero new infrastructure dependencies in Engine scope.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Repository injected for convenience | Load data before Engine call |
| Engine calls another Engine for workflow order | Move order to Manager |
| Engine returns ORM entities | Map to domain type |
| Mutable field stores request data | Keep data local |

## Rule Matrix

| Rule | Agent verifies | Detection pattern | Fix |
|---|---|---|---|
| ENG-001 | Engine owns one business capability | Utility bag or mixed-purpose service | Split by capability |
| ENG-002 | Engine state stays stateless | Mutable fields, cached workflow data, or request-scoped state | Keep state local to method |
| ENG-003 | Engine code contains no infrastructure calls | `DbContext`, repository, HTTP client, queue, or storage SDK usage | Load data outside Engine |
| ENG-004 | Engine code contains no workflow orchestration | Engine calls Engine for ordering or transaction control | Move ordering to Manager |
| ENG-005 | Engine inputs and outputs use domain-safe types | ORM entities or transport DTOs leak into Engine methods | Map to domain or value objects |
| ENG-006 | Dependencies stay explicit | Service location or manual collaborator construction | Use constructor injection |
| ENG-007 | Naming exposes business intent | Generic service names hide rule scope | Rename to `<Capability>Engine` |
| ENG-008 | Behavior stays deterministic | Hidden time, random, or environment state drives output | Inject abstractions for external state |

## Pattern Matrix

| Scenario | Use | Avoid |
|---|---|---|
| Calculation | Pure method or stateless Engine method | Repository-backed calculation |
| Verification | Engine returns domain result or exception | Controller-only verification copy |
| Transformation | Map domain inputs to domain outputs | Return ORM entity shape |
| Shared rule | Constructor-injected helper abstraction | Static global state |

## Verification Matrix

| Test | Run | Pass |
|---|---|---|
| Compile verification | `dotnet build [project].csproj` | Zero compile errors |
| Scope verification | Search changed Engine files for `DbContext`, `HttpClient`, repository interfaces, or queue clients | Zero unauthorized matches |
| Behavior verification | Run `dotnet test [test-project].csproj --filter Engine` when tests exist | Zero failing tests |

## Verification Checklist

Agent verifies:
- [ ] Engine owns one business capability
- [ ] Engine state stays stateless
- [ ] Engine code contains no infrastructure access
- [ ] Manager code owns workflow ordering
- [ ] Domain-safe types cross the Engine boundary
