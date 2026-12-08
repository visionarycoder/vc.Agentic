---
name: "documentation-authoring"
description: "Compose well-formed documentation content for ADRs, designs, test plans, reviews, reports, diagrams, and Azure DevOps text sent to scribe."
metadata:
  metadata-version: "1.0.0"
  title: "Documentation Authoring"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-07"
  collection: "optional"
---

# Documentation Authoring

Agents draft documentation and prepare record updates for the application suite’s Scribe. The owner or its explicitly CEO-authorized delegate authorizes the content. The suite-hosted Scribe writes every Markdown file in the suite, including `status.md`, `fixes.md`, `surface.md`, and ADRs. For status updates, follow the suite’s adopted Governance status procedure below.

## When to Use

| Condition | Use |
|---|---|
| Agent drafts a document, ADR, or diagram for its suite | Use this skill |
| Agent prepares a request for `scribe` | Use this skill |
| `scribe` writes a work item, comment, wiki page, or message-board entry | Use this skill |
| Agent reviews a request before submitting | Use this skill |

## When Not to Use

| Condition | Route |
|---|---|
| Moving or renaming existing documents | `documentation-file-placement` |
| Repairing links | `documentation-link-repair` |
| Normalizing front matter only | [Markdown and front matter](#markdown-and-front-matter) |
| Tone and wording only | `documentation-style-collaboration` |

## Status updates

Resolve the logical address using the suite’s adopted [status record guidance](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/software-delivery-governance/artifacts/status-records.md). Read the current revision from the authoritative store. Markdown is the default. Consult the EA decision for an alternative and any required text view.

For example, request the transition of work/item-42 to Ready for Review through the PM. Send the Scribe the authorized change, record address, expected revision and request ID. Use the same request ID when retrying the same operation. On a stale revision, reconcile with the owner before submitting a new request. Verify the returned revision at the source. The Scribe regenerates any required text view from confirmed records. Report stale exports separately so the Scribe can refresh them without repeating the transition.

## Request Rules

Follow the [Governance Scribe procedure](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/software-delivery-governance/roles/scribe.md) at the revision adopted by the suite. Supply the request ID, target, expected revision, work item, author, actual authorizer and authorization reference, and proposed edit. Use the returned receipt to confirm the resulting revision. Reconcile stale requests with the owner.

| Rule | Test | Pass criteria |
|---|---|---|
| Requester owns meaning | Compare `intent` with `content`. | Content states the decision, finding, or plan in the requester's words. |
| One purpose per document | Count the questions the document answers. | The document answers one question. |
| Target resolves within the suite | Resolve the address to the selected store and check any applicable path. | The target is the authorized suite record. |
| Code is a sample | Look for code in `content`. | Code appears only inside a fenced block in a document. |
| No secrets | Search `content` for keys, tokens, and connection strings. | Zero matches. |
| Work item linked | Read `workitem_link`. | Value is present for every design, review, and test-plan document. |

## Markdown and front matter

Use the repository's document schema and the suite's adopted Governance Documentation Standards. Include YAML front matter in new Markdown and add it when editing a document that lacks it. On each edit, reconcile its properties with the changed content, refresh the schema's update date, and update the document version according to its versioning rules when the schema uses one. Preserve the stable address, authorizing owner and unrelated properties. Apply any identity change through its authorized procedure.

Use Obsidian-compatible Markdown. For links to files in the same repository, use Markdown paths relative to the containing document's directory so the links resolve in Obsidian, Git review and validators. Preview the changed headings, tables, code blocks, links and diagrams as applicable before handing the draft to the Scribe.

## Templates by `doc_type`

Use these sections where the repository uses this document profile. Apply the target repository's required metadata keys.

| `doc_type` | Required sections |
|---|---|
| `adr` | Context, Decision, Alternatives (at least two, with tradeoffs in cost, time, and effort), Consequences, Status |
| `design` | Purpose, Requirements covered, Components and contracts, Interactions, Open questions |
| `test-plan` | Requirement, Test cases (happy path, bad input, failure), Pass criteria, Coverage gaps |
| `review` | Subject, Standard applied, Verdict, Findings (evidence, root cause, at least two alternatives), Next step |
| `report` | Summary, Method, Results, Recommendations |
| `diagram` | Title, Purpose, Fenced Mermaid source when required, and legend when needed |

ADRs live in `docs/adr/`. Other placement follows `documentation-file-placement`.

## Diagrams

For Governance 2.18.8 or later, put a meaningful fenced Mermaid diagram of component boundaries and interactions directly in each System Design. Use [System Design diagram guidance](../vbd-system-design/SKILL.md#diagramming) for scope and verification.

Write each activity diagram as a fenced Mermaid flowchart in its owning Markdown document. Show its entry and exit, label decision branches and material failure paths, and include material loops, role handoffs, and explicit forks and joins where relevant. Match the approved activity and keep the diagram scoped to one workflow.

Inspect the rendered diagram in the target Markdown preview and resolve syntax errors before submission. Add a separately exported image with descriptive alt text if the publication requires an image.

## Work Items

| Field | Content |
|---|---|
| Title | Verb and object, under 80 characters |
| Description | Problem, scope, and the design document link |
| Acceptance criteria | Measurable test and pass criteria |
| Link | Parent requirement or feature |
| State change | Only a state the work-item flow allows, with a one-line reason |

A rejection comment names the root cause and at least two alternatives with tradeoffs.

## Wording

Use explicit subjects and zero modal verbs. State each rule as a test with a pass criterion. Apply `documentation-style-collaboration` for tone.

## Validation

| Step | Test | Pass criteria |
|---|---|---|
| Front matter | Run the repository's front matter validator. | Required fields pass and edited values match the document. |
| Links | Resolve relative links from the edited file. | Zero broken links. |
| Diagrams | Preview Mermaid and compare it with the design or activity. | The diagram renders and its boundaries, interactions or paths agree with the source. |
| Placement | Compare path with the canonical location | File sits in the correct folder |
| Template | Compare headings with the table above | Every required section present |
