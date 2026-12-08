---
name: "vbd-system-design"
description: "Design and review volatility-based decompositions using change evidence, owned authority, stable contracts, and repository manager-engine-access conventions."
metadata:
  metadata-version: "1.0.0"
  title: "VBD System Design"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-07"
  collection: "vbd"
---

# VBD System Design

For governed suites, consume the [PO-owned ontology](../vbd-project-ontology/SKILL.md) by approved entry revision. Submit gaps and proposed changes through the PM. The SA cannot edit or approve entries or maintain a parallel technical ontology.

Agent designs or reviews VBD scope from change evidence, owned authority, and stable contracts.

Under Governance 2.9.0 or later the SA submits the exact design revision for [independent approval](https://github.com/visionarycoder/vc.Governance/blob/48e1524cd3d00e098009e523972484b561f24868/docs/the-method/system-design/design-validation.md#completion). Record the EA decision or CEO-directed route, resolve affected security and operational findings and return rejections to the SA. A changed revision needs fresh approval. The PM confirms the decision before downstream use.

## Before submitting System Design

For Governance 2.18.6 and later, use the suite's adopted Design Validation checklist and Structure's boundary type inventory. Apply both to new designs and amendments.

1. Trace affected requirements and ontology entries to the exact source revisions. Flag any placement, component or dependency prescription. Preserve the business need and record the disposition from the applicable owner before affected design continues.
2. Inventory each affected business type crossing a component boundary. Record the defining owner, its volatility, the defining contract, approved consumers and call paths, and any boundary mapping. Assess each proposed IFX or Util type for a technical purpose and dependency direction.
3. Record each checklist result and its evidence against the candidate. Correct blocking findings or hold the affected design and route unresolved decisions. Request Scribe publication of the checked revision, then verify the PM can match the published revision to the check evidence. Repeat affected checks if the candidate changes.
4. The PM routes the published revision and evidence to the designated independent approver. Wait for the recorded decision before authorizing downstream use.

## Diagramming

Under Governance 2.18.8 or later, include at least one meaningful fenced Mermaid diagram in the System Design. Show the relevant component boundaries, collaborators and allowed interactions using the same component names and ownership as the design. Use a flowchart for structure or a sequence diagram for an important interaction. Use multiple views when topology and ordering need different levels of detail.

Use a fenced Mermaid flowchart for each activity diagram. Follow the [activity diagram procedure](../documentation-authoring/SKILL.md#diagrams). Before requesting publication, render the diagrams in the target preview and reconcile each component, dependency and material activity path against the design and approved inputs. Repeat the affected check when the design changes.

## When to Use

Use when the prompt asks for a new VBD decomposition.
Use when the prompt asks whether manager, engine, and access scopes reflect real change drivers.
Use when the prompt reports unstable contracts, cross-layer churn, or caller coupling.
Use when the prompt needs a logical design before packaging or hosting decisions.

## When Not to Use

Do not use when one DTO leak is the only defect. Use `vbd-boundary-contract-mapping`.
Do not use when the prompt is only about hosting, deployment, or process count.
Do not use when the prompt asks for template-driven layer generation.

## Inputs

| Input | Required | Description |
|---|---|---|
| Business activities | Yes | User-visible or system-visible outcomes with triggers and results |
| Change cases | Yes | Credible policy, workflow, integration, Schedule, or compliance changes |
| Current dependencies | Yes | Calls, state ownership, coupling, and current pain |
| Runtime constraints | No | Latency, reliability, throughput, and consistency limits |
| Repository context | No | Existing manager, engine, access projects and analyzer output |

## Workflow

| Step | Agent action | Output | Test | Pass |
|---|---|---|---|---|
| 1. Baseline activities | Agent groups activities by trigger, outcome, and change driver. | Activity map | Agent reads the map. | Every activity has one trigger, one outcome, and at least one change driver. |
| 2. Generate scope options | Agent groups logic into manager, engine, and access scopes. | Scope option table | Agent reads the option table. | Every scope owns one clear reason to change. |
| 3. Assign authority | Agent assigns orchestration to managers, policy to engines, and resource work to access scopes. | Authority matrix | Agent reads the authority matrix. | Zero scope owns mixed authority without written rationale. |
| 4. Define contracts | Agent identifies the component owning each exposed contract and any caller-side mapping. | Contract ownership table | Agent reads the contract table. | Every caller depends on the immediate contract only. |
| 5. Review communication | Agent reviews call count, payload ownership, and failure coupling. | Communication matrix | Agent reads the matrix. | Zero cyclic flow exists. Zero fine-grained chatty path lacks rationale. |
| 6. Map physical packaging | Agent maps the logical design to contract, service, and optional ORM projects after the logical design is stable. | Packaging summary | Agent reads the summary. | Physical packaging does not change logical authority. |

## Decision Matrix

| Decision | Use when | Do not use when |
|---|---|---|
| Split manager scope | One activity has independent triggers, outcomes, or orchestration change | Two activities always change together |
| Split engine scope | Shared policy changes independently from orchestration | Call flow becomes chatty |
| Split access scope | Resource technology or lifecycle changes independently | Split exists only for naming symmetry |
| Add proxy | A volatile integration needs a stable contract | Proxy takes business authority |
| Duplicate DTOs | Caller shape needs independent evolution without downstream churn | One shared type already has single-owner scope |

## Optional substitutes

Use the published contract alone for parallel development unless a consumer needs to run a specific scenario. Review the [substitute guidance](../vbd-component-construction/references/substitutes.md) before proposing a standalone project.

| Scenario | Recommendation |
|---|---|
| Compile consumers before provider completion | Contract only |
| Check known request and response pairs | Existing fixture or minimal simulator |
| Exercise a realistic sequence with dependencies offline | Resettable local emulator |
| Verify actual integration | Real services |

Identify cross-component constraints. Leave component design to the AA and verification design to the TA. Complexity alone does not justify another implementation.

## Output Contract

| Output | Minimum content |
|---|---|
| Design packet | Activity map, scope table, authority matrix, communication matrix, and Mermaid diagram when required by the adopted standard |
| Contract plan | Local DTO ownership, mapper points, caller dependencies |
| Rationale log | Split and merge decisions tied to change cases |
| Artifact links | `SYM-*`, `UC-*`, `GAP-*`, and candidate references when available |

## Verification

- [ ] Agent ties every scope to explicit change cases.
- [ ] Required Mermaid diagrams render and match the submitted System Design revision.
- [ ] Agent keeps orchestration in managers, shared policy in engines, and resource work in access scopes.
- [ ] Agent verifies each caller uses only the provider contracts permitted for its direct interactions.
- [ ] Agent keeps physical packaging after logical design.
- [ ] Agent records `SYM-*` and `UC-*` links when analysis artifacts exist.

Test: Run `npm run vbd:artifacts -- validate <analysis-root> [--source-root <source-root>]` when the design writes governed artifacts.
Pass: Exit code = 0. Zero unresolved required references.

## Common Pitfalls

| Pitfall | Fix |
|---|---|
| One deployable unit becomes one logical scope | Agent separates logical design from hosting |
| Engine split follows nouns, not change | Agent splits only on independent policy change |
| Caller exposes provider types through its own public contract | Agent checks approved ownership and maps data where the caller owns a separate representation |
| Ratio becomes a design target | Agent records ratio as a note only |
