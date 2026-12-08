---
name: "vbd-contract-first-construction"
description: "Convert a selected candidate into a dependency graph with contract-first sequencing, parallel component work, traceability, gates, and resumable checkpoints."
metadata:
  metadata-version: "1.0.0"
  title: "VBD Contract-First Construction"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-07"
  collection: "vbd"
---

# VBD Contract-First Construction

Agent converts a selected candidate into an executable construction graph without reopening candidate selection.

The consuming project's governance, accepted SDP, review routes and PM assignment
control this graph. Candidate selection alone does not authorize construction.
Apply the [governed assignment checks](../../../AGENTS.md#working-on-a-governed-assignment)
before adding a contract or IFX dependency to the graph. Trace each business contract
node to its owning component. Hold affected nodes when the approved inputs prescribe
conflicting ownership or placement.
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

For suites adopting Governance 2.11.0 or later, follow the adopted publication rules ([2.11.0 reference](https://github.com/visionarycoder/vc.Governance/blob/2a359839d77b51e38364fc02069ec4313c4cd7b9/docs/implementation-standards/architecture/contracts-and-public-surface.md#contract-publication-before-service-implementation)). For each provider, plan a separate contract package, independent checks and a publication receipt. Resolve the accepted artifact from the approved suite source and verify its version and digest. Bind those references to dependent work and record contract availability separately from service readiness in the Surface Area.

Schedule service implementation after its own and required provider contracts are published. For example, the Manager and Access services can proceed in parallel once both contracts are available. The Manager consumes the Access contract without referencing the Access service. Leave interaction acceptance pending until independent integration tests use both real services. Recheck the bound revisions before resuming and invalidate affected work when an input changes.

## Standard Component Node Order

| Order | Node |
|---|---|
| 1 | Contract |
| 2 | Contract tests |
| 2a | Publish the independently verified contract and confirm retrieval |
| Parallel to 3 | Optional simulator or emulator under a separate approved assignment |
| 3 | Service |
| 4 | Service unit tests |
| 5 | Optional ORM |
| 6 | Integration tests |
| 7 | Benchmarks and run docs |
| 8 | Client |
| 9 | Conditional UI work |

## Optional substitutes

The optional branch after publication is independent of service implementation. Skip it when consumers only need to compile. Use a small existing fixture where sufficient. For a justified executable project, choose the [smallest substitute](../vbd-component-construction/references/substitutes.md) that exercises the scenario. A simulator returns known outputs for known inputs. An emulator models richer behavior locally without requiring downstream components.

Keep verification work with the TA and independent Test Developer. Recheck scenarios against the published revision, then verify the real interaction separately. Derive expected behavior from approved requirements and designs.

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
