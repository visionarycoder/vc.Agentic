---
name: "vbd-component-construction"
description: "Scaffold an accepted VBD Manager, Engine, or Access boundary with contracts, services, tests, and explicitly requested hosting or persistence projects."
metadata:
  metadata-version: "1.0.0"
  title: "VBD component construction"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-07"
  collection: "vbd"
---

# VBD component construction

Use to create one component's structural skeleton from an assigned scope and accepted design. Do not invent component boundaries, domain behavior, operations, entities, or deployment authority.

Use the project's adopted reuse and publication process. For Governance 2.11.0 and later, read the AA's capability assessment in the accepted Detailed Design. Search the owning component, live Surface Area, suite-local IFX and approved universal Ifx package before scaffolding. Record exact matches, unsuitable alternatives, minimal additions and possible removals in the implementation plan. Obtain plan approval before generation. Send design gaps to the AA. Apply the adopted IFX reuse workflow ([2.11.0 reference](https://github.com/visionarycoder/vc.Governance/blob/2a359839d77b51e38364fc02069ec4313c4cd7b9/docs/software-delivery-governance/workflows/ifx-reuse-escalation.md)). Wait for accepted IFX code to be visible in the Surface Area and for SA guidance before migrating a caller.

Reuse suitable existing mechanisms before creating infrastructure. Coordinate separate PM assignments. The production Developer builds the component.
An independent Test Developer builds the white-box test client and test projects
under a TA-approved plan. Never generate test assets from the production assignment. Verify exact design inputs and expected
dependencies through the consuming project's independently controlled integration
checks. A self-generated snapshot cannot establish the approved baseline.

For Governance 2.11.0 and later follow the [contract publication sequence](../vbd-contract-first-construction/SKILL.md#contract-publication). On a contract assignment create only the assigned contract project. Before service generation, confirm the approved publication receipts for the component and all consumed contracts. Keep provider services out of consumer references.

1. Read the target repository's governing instructions, accepted component design, actual Ifx API, SDK/package baseline, and testing conventions. Apply the [governed assignment checks](../../../AGENTS.md#working-on-a-governed-assignment) to the accepted contract and ownership before scaffolding. Record conflicts and hold affected generation through the prescribed owner route.
2. Identify capability, approved Manager/Engine/Access classification, contract surface, namespaces, collaborators, and resource boundaries. Reuse supplied answers instead of repeatedly interviewing the user.
3. Read [repository discovery](references/repository-discovery.md), [naming](references/naming.md), and [project topology](references/project-topology.md). Adapt examples to the accepted graph rather than treating historical defaults as new architecture policy.
4. Follow [component initialization](references/component-base.md), [registration](references/module-registration.md), and [testing](references/testing.md). Preserve the requested ILoggerFactory constructor and verified base-class signature, separate top-level type files, and unprefixed fields.
5. Include a host, substitutes, or Access ORM projects only when assigned. Use the matching bundled references for that selected scope. Follow the consuming project's mandatory proxy policy; do not introduce reflection proxies or direct caller-to-target bypasses.
6. Validate the skeleton under the existing project checks and reconcile references using [reconciliation guidance](references/reconciliation.md). Report generated structure, tests, placeholders, and incomplete design inputs. A scaffold does not establish lifecycle acceptance or permission to deploy.
