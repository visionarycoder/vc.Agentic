---
name: "vbd-contract-first-construction"
description: "Convert a selected candidate into a dependency graph with contract-first sequencing, parallel component work, traceability, gates, and resumable checkpoints."
metadata:
  metadata-version: "1.0.0"
  title: "VBD Contract-First Construction"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-03"
  collection: "vbd"
---

# VBD Contract-First Construction

Agent converts a selected candidate into an executable construction graph without reopening candidate selection.

The consuming project's governance, accepted SDP, review routes and PM assignment
control this graph. Candidate selection alone does not authorize construction.
Inspect existing Ifx mechanisms before proposing foundations. Record capability,
existing package/API and version, suitability evidence, selection and any gap in
the detailed design. Reuse suitable mechanisms; do not regenerate Ifx, proxies,
messaging or test helpers that already meet the accepted requirements. Route potential shared mechanisms through the suite-local IFX AA for review. Use only the approved technology baseline.

Schedule each component and its white-box test client together as separate assignments.
The production Developer implements the component. An independent Test Developer
implements its tests and client under a TA-approved plan. Production contributors
cannot write their own tests, including through generators or subagents. The node list
below describes dependencies, not permission to defer that client or impose a
serial test-planning branch. Reviewed service requirements allow concurrent test
planning and bounded exploration/detailed design. Full construction requires the
reviewed detailed design, accepted SDP and current PM assignment. Design refinements
return to the Application Architect before use. Preserve required Solution Architect
review and Test Architect input. Integration and verification bind exact revisions.

## When to Use

Use when the developer selected a candidate or approved a hybrid candidate.
Use when contracts and component responsibilities are stable.
Use when work needs explicit sequencing, gates, and checkpoints.

## When Not to Use

Do not use when candidate comparison is still open.
Do not use when evidence or use cases changed after selection.
Do not use when the prompt asks for design comparison only.

## Inputs

| Input | Required | Description |
|---|---|---|
| Selected candidate | Yes | Approved design and approved hybrid notes |
| Frozen evidence | Yes | Manifest, `UC-*`, and symbolic map |
| Estimates | Yes | `EST-*` records, dependencies, and assumptions |
| Quality policy | Yes | Coverage, analyzer, benchmark, and doc gates |

## Workflow

| Step | Agent action | Output | Test | Pass |
|---|---|---|---|---|
| 1. Verify selection integrity | Agent verifies candidate ID, manifest hash, approved modifications, and unresolved decisions. | Selection packet | Agent reads the packet. | Candidate ID and manifest hash match the decision record. |
| 2. Resolve shared foundations | Agent maps prerequisites to existing approved packages and APIs, records reuse evidence and routes genuine gaps to their owners. | Reuse assessment | Review API and consumer evidence. | Selected dependencies satisfy accepted requirements without duplicate infrastructure. |
| 3. Generate component DAGs | Agent generates nodes for contract, tests, service, optional data code, integration tests, benchmarks, client, and UI work. | Task DAG | Agent reads DAG edges. | Every dependent service points to publication of its own and consumed contracts. Integration depends on the real services. |
| 4. Link traceability | Agent links `UC-*`, `SYM-*`, `GAP-*`, `CMP-*`, `TASK-*`, tests, and benchmarks. | Traceability matrix | Agent reads the matrix. | Every `TASK-*` row has source evidence and output links. |
| 5. Write gates | Agent writes build, analyzer, test, coverage, proxy, bus, doc, and artifact gates. | Gate list | Agent reads the list. | Every gate has one test and one pass rule. |
| 6. Write checkpoints | Agent writes resumable `CP-*` checkpoints after stable gates. | Checkpoint plan | Run `npm run vbd:artifacts -- validate <analysis-root> [--source-root <source-root>]`. | Exit code = 0. Checkpoint and task links resolve. |

## Contract publication

Under [contract-first governance](https://github.com/visionarycoder/vc.Governance/blob/main/docs/implementation-standards/architecture/contracts-and-public-surface.md#contract-publication-before-service-implementation), plan a separate contract package, independent checks and a publication receipt for each provider. Resolve the accepted artifact from the approved suite source and verify its version and digest. Bind those references to dependent work and record contract availability separately from service readiness in the Surface Area.

Schedule service implementation after its own and required provider contracts are published. For example, the Manager and Access services can proceed in parallel once both contracts are available. The Manager consumes the Access contract without referencing the Access service. Leave interaction acceptance pending until independent integration tests use both real services. Recheck the bound revisions before resuming and invalidate affected work when an input changes.

## Standard Component Node Order

| Order | Node |
|---|---|
| 1 | Contract |
| 2 | Contract tests |
| 2a | Publish the independently verified contract and confirm retrieval |
| 2b | Optional simulator or test double under a separate approved assignment |
| 3 | Service |
| 4 | Service unit tests |
| 5 | Optional ORM or emulator |
| 6 | Integration tests |
| 7 | Benchmarks and run docs |
| 8 | Client |
| 9 | Conditional UI work |

## Simulator Integration

Publication alone enables consumers to compile. Reuse existing test substitutes where possible. Add a simulator only for a justified, approved need. Route verification substitutes to the independent Test Developer.

### When to Consider a Simulator

| Condition | Build Simulator |
|---|---|
| Database schema is not finalized | Yes - simulator uses in-memory collections |
| External service is unavailable during development | Yes - simulator implements service contract |
| UI team needs to start before backend is ready | Yes - simulator enables parallel work |
| Fast feedback loop is critical | Yes - simulator starts instantly |
| Offline development or demos are required | Yes - simulator needs no infrastructure |
| Component logic is complex and testable independently | Yes - simulator proves business logic works |

### When to Skip Simulator

| Condition | Skip Simulator |
|---|---|
| Component is trivial CRUD with no business logic | Skip - effort exceeds value |
| Real implementation is immediately available | Skip - build real implementation directly |
| Component is pure data pass-through | Skip - no logic exists to simulate |

### Simulator Node Placement

When assigned, create the simulator after contract publication at node `2b` so contract drift stays visible.

- UI team wires against simulator while service implementation is in progress.
- Tests run against simulator for fast feedback.
- Implement behavior from approved requirements and designs. Never infer business rules from a simulator.

Verify any simulator against the published contract. Keep simulated results separate from real integration evidence.

## Output Contract

| Output | Minimum content |
|---|---|
| Selected-plan manifest | Candidate ID, manifest hash, approved hybrid notes |
| Task DAG | `TASK-*` records and dependencies |
| Gate packet | Test and pass rules per gate |
| Checkpoint packet | `CP-*` records and resume notes |
| Traceability matrix | `UC -> SYM/GAP -> CMP -> TASK -> test -> benchmark` |

## Verification

- [ ] Every service node depends on verified publication receipts. No consumer waits for a provider service solely to begin contract-based development.
- [ ] Agent links every task to evidence, output, and gate rules.
- [ ] Agent keeps shared foundations before proxy-dependent components.
- [ ] Agent writes resumable checkpoints after stable gates.
- [ ] Agent keeps selection integrity fixed during construction planning.

Test: Run `npm run vbd:artifacts -- validate <analysis-root> [--source-root <source-root>]`.
Pass: Exit code = 0. Zero unresolved task, checkpoint, or traceability links.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| All projects start together | Agent stabilizes contracts first |
| Tasks follow file layout only | Agent groups by component outcome and dependency |
| Candidate design changes silently | Agent requires explicit approved hybrid notes |
| Tests wait until the end | Agent writes gates per component increment |
