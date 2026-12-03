---
name: "vbd-phased-modernization"
description: "Orchestrate phased modernization from baseline evidence through candidate comparison, selected-plan construction, cutover, and governed artifact checkpoints."
metadata:
  metadata-version: "1.0.0"
  title: "Phased VBD Modernization"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-03"
  collection: "vbd"
---

# Phased VBD Modernization

Agent orchestrates incremental VBD modernization from evidence capture through production cutover.

## When to Use

Use when modernization spans multiple phases.
Use when existing behavior is incomplete or conflicting.
Use when multiple candidates need comparison before implementation.
Use when contract-first construction and phased cutover need one governed workflow.

## When Not to Use

Do not use when the prompt targets a greenfield system with no legacy evidence.
Do not use when one contract-coupling defect is the only scope.
Do not use when the prompt asks only for a previously selected implementation plan.

## Inputs

| Input | Required | Description |
|---|---|---|
| Solution root | Yes | Default analysis scope |
| Allowed paths | Yes | Read and write scope |
| Constraints | Yes | Compatibility, coverage, naming, deployment, and quality rules |
| Candidate count | No | Default count = 3 |
| UI scope | No | Declares whether UI estimates apply |

## Program Rules

| Rule | Pass |
|---|---|
| Coverage criteria | Use accepted project test and coverage criteria |
| Designated coverage | Preserve stronger criteria assigned by the governing project |
| Proxy routing | Follow the consuming repository component proxy policy |
| Manager coordination | Follow the accepted component communication design |
| Outcome compatibility | Backward compatibility is measured at `UC-*` outcome level |
| Artifact governance | Governed analysis artifacts fit `docs/analysis/**/*` contract |
| Ratio use | Golden ratio stays a note, not a target |

## Workflow

| Step | Agent action | Output | Test | Pass |
|---|---|---|---|---|
| 1. Baseline | Agent reads builds, tests, coverage, analyzers, packages, benchmarks, target frameworks, and compatibility limits. | Baseline packet | Agent reads the packet. | Pre-existing failures are separated from modernization work. |
| 2. Generate symbolic map | Agent generates symbol evidence with callers, callees, state, side effects, failures, cancellation, tests, coverage, and confidence. | `SYM-*` records | Run `npm run vbd:artifacts -- validate <analysis-root> [--source-root <source-root>]`. | Exit code = 0. `SYM-*` records resolve. |
| 3. Generate use cases | Agent routes outcome reconstruction to `vbd-use-case-reconstruction`. | `UC-*` records | Agent reads the use-case set. | Every use case links to evidence. |
| 4. Freeze evidence | Agent writes manifest hashes and identical compact inputs for each candidate. | Evidence package | Agent reads package hashes. | Every candidate receives the same manifest hash. |
| 5. Generate candidates | Agent generates at least three independent candidates with reuse, gaps, contracts, communication, Ifx, Aspire, analyzers, and estimates. | `CAND-*` packets | Agent reads candidate packets. | Candidate packets do not reference each other. |
| 6. Compare candidates | Agent generates a comparison packet and pauses for developer selection. | Decision packet | Agent reads the packet. | Comparison dimensions are consistent. Zero auto-selection occurs. |
| 7. Generate selected plan | Agent routes the selected candidate to contract-first construction. | `TASK-*` and `CP-*` packets | Agent reads the selected plan. | Contract tasks precede dependent tasks. |
| 8. Check consumer readiness | Verify the published contract and identify any scenario requiring a substitute. | Publication evidence | Resolve the approved contract independently. | Consumers can compile without the provider service. |
| 9. Enable parallel development | Schedule eligible consumers and providers independently. | Task dependencies | Check published contract bindings. | Optional substitutes never gate service implementation. |
| 10. Run cutover planning | Agent routes selected work to cutover and migration harness skills. | `CUT-*` and `MIG-*` packets | Agent reads cutover packets. | Every migration wave maps to complete `UC-*` outcomes. |
| 11. Track program health | Agent routes scoring and actuals to portfolio tracking. | `PORT-*` packet | Agent reads the packet. | Variance, drift, and token burn are visible. |

## Parallel development

Follow [contract publication](../vbd-contract-first-construction/SKILL.md#contract-publication) before service implementation. Consumers can start against published contracts. Use an existing test substitute or optional simulator for known input and output pairs. Select a local emulator only when a realistic sequence is required. Preserve the same caller contract and select substitutes through explicit composition. Verify the actual integrated services independently before cutover.

## Output Contract

| Output | Minimum content |
|---|---|
| Baseline packet | Current quality and compatibility state |
| Evidence packet | Manifest plus `SYM-*` and `UC-*` references |
| Candidate set | `CAND-*`, `CMP-*`, `GAP-*`, `EST-*`, and comparison packet |
| Selected plan | `TASK-*` and `CP-*` packets |
| Migration packet | `CUT-*`, `MIG-*`, and drift evidence |
| Portfolio packet | `PORT-*` record and actuals trend |

## Verification

- [ ] Agent keeps evidence frozen before candidate comparison.
- [ ] Agent generates at least three independent candidates by default.
- [ ] Agent keeps client estimate as item 3.8 in candidate packets.
- [ ] Agent pauses for developer selection before construction planning.
- [ ] Agent keeps contract-first sequencing, migration waves, and portfolio tracking linked by stable IDs.

Test: Run `npm run vbd:artifacts -- validate <analysis-root> [--source-root <source-root>]`.
Pass: Exit code = 0. Required artifact kinds resolve. Comparison packets share identical evidence hashes.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| Agents infer undocumented behavior | Agent records uncertainty and conflict |
| Candidate packets share intermediate output | Agent freezes evidence and isolates candidate input |
| Infrastructure work is omitted | Agent writes Ifx, Aspire, analyzer, and migration work |
| Aggregate coverage hides weak critical scopes | Agent tracks aggregate and designated coverage separately |
