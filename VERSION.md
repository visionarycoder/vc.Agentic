---
title: "VERSION"
description: "Version and change history of the vc.Agentic skill library."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
version: "0.5.1"
updated: "2027-01-02"
---

# VERSION

0.5.1

This is the version of the **vc.Agentic** repository: the agent skill library, its templates and samples, and the maintenance tooling. It is the value shown in the [README](README.md).

## Versioning rules

- The version follows `MAJOR.MINOR.PATCH`.
- **MAJOR** – a change to repository purpose, skill layout, or metadata profile that breaks existing consumers.
- **MINOR** – skills added, removed, or consolidated, or new tooling and agent entry points.
- **PATCH** – corrections, clarifications, and link or formatting fixes.
- When the version changes, update this file and the `updated` date of every changed document, then run `python tools/skills.py refresh`.

## Change history

| Version | Date | Summary |
|---------|------|---------|
| 0.5.1 | 2027-01-02 | Indexed the role modules, skill packages and references. Added a task-based table of contents, aligned document metadata and repaired links to the teaching formats. |
| 0.5.0 | 2026-12-29 | Added the Hermes session handoff and defined cross-harness code reuse, index maintenance, protected write and qualification requirements. Runtime behavior is unchanged. |
| 0.4.0 | 2026-12-15 | Added GitHub Copilot startup support and aligned the Claude Code and Gemini CLI launchers with repository discovery. |
| 0.3.1 | 2026-12-15 | Updated `tools/lingua_validate` for the MSG-02 resolution: re-pinned the vendored spec to vc.Lingua a204820 (InReview state; extended taskLifecycle). Corpus update: the acceptance cases (former n11/n12) are now positive cases p21/p22; review-cycle cases p23-p27 added; the review-ready workaround uses rev/InReview. 37 cases, all pass. |
| 0.3.0 | 2026-12-15 | Added `tools/lingua_validate`, the deterministic reference validator for Lingua v1 messages (MSG-08): vendored pinned spec package with hash verification, Err.v1 error codes, lifecycle step-8 checks, a 32-case corpus, and unit tests. The corpus records the MSG-02 state-vocabulary finding: the acceptance state is absent from the workflow lifecycle table. |
| 0.2.1 | 2026-12-13 | Added four versioned Agent Lexicons for private Scribe work notifications and documented how agents read, write, and adopt them alongside existing records. |
| 0.2.0 | 2026-12-12 | Stated the stand-alone governance framework principle in the purity enforcement tooling and removed finance-domain content: generalized the HTML and workbook artifact standards, deleted the credit-instrument section and its dead reference, and replaced the machine-specific example path. Added `tools/check_purity.py` with a documented allowlist and denylist, wired into `skills.py check` and CI. |
| 0.1.10 | 2026-12-08 | Reset the repository version to the 0.x development series and clarified historical Governance thresholds. |
| 1.10.7 | 2026-12-07 | Clarified that Markdown navigation links resolve from the containing document's directory. |
| 1.10.6 | 2026-12-07 | Aligned authoring and design guidance with Obsidian-compatible Markdown, maintained YAML front matter, and fenced Mermaid for System Design and activity diagrams. |
| 1.10.5 | 2026-12-07 | Added System Design pre-submission checks, business type inventory and early routing of architecture prescriptions. |
| 1.10.4 | 2026-12-07 | Applied component ownership, contract placement and IFX scope checks before governed design and scaffolding. Routed conflicting inputs back to the responsible owners. |
| 1.10.3 | 2026-12-05 | Bound worker confirmation and owner clarification to the approved assignment. Verified exact contract publication and artifact inputs before dependent service work. |
| 1.10.2 | 2026-12-05 | Bound mailbox dispatch and worker start to the protected journal assignment, required exact component architect routing, and fenced document writes and retries. |
| 1.10.1 | 2026-12-05 | Enforced the current PO-approved ontology and Scribe publication before design and implementation dispatch with Governance 2.18.1. |
| 1.10.0 | 2026-12-04 | Added read-only development readiness verification independent of application release and acceptance. |
| 1.9.0 | 2026-12-04 | Added resumable guided and automated qualification exercises and independent trace review. |
| 1.8.0 | 2026-12-04 | Added bounded planning dispatch, role provisioning, continuous services, CEO decisions and protected qualification capture. Requalify against the revised onboarding table. |
| 1.7.0 | 2026-12-04 | Added the local operator runtime, protected delivery bridge, qualification checks, provider adapters and isolated runtime tests. |
| 1.6.0 | 2026-12-04 | Aligned virtual actor, suite initialization and qualification skills with Governance 2.16.0 coordinated runtime and portable context. |
| 1.5.0 | 2026-12-04 | Added an instruction acceptance job with pinned Governance checks and made solution ordering consistent across operating systems. |
| 1.4.1 | 2026-12-04 | Reconciled governed assignments, test independence, component boundaries and adopted guidance. Added regression checks. |
| 1.4.0 | 2026-12-04 | Added specialist assignment routing, environment and database handoffs, client plan approval and PO journey acceptance for Governance 2.14. Added five project delivery skills, qualification updates and a reference adapter for Governance 2.13 and Ifx revision storage. |
| 1.3.0 | 2026-12-04 | Added the virtual actor lifecycle and sleep-aware recovery guidance and checks for Governance 2.12.0. |
| 1.2.1 | 2026-12-03 | Aligned contract publication, component planning, duplicate analysis and qualification instructions with Governance 2.11.0. |
| 1.2.0 | 2026-12-03 | Added harness qualification, recovery policy checks and evidence review for governed suites. |
| 1.1.0 | 2026-11-24 | Removed technology-specific and creative-production skills (225 to 208 skills), removed empty collections, normalized line endings to LF, and repaired stale cross-references. |
| 1.0.0 | 2026-11-24 | Technology-neutral library of 225 skills after novelty audits and removal of licensed, vendor, bio, trading, and technology-specific skills; added `vc.Agentic.slnx`, session-start hooks for Codex and Claude Code, and entry files for Copilot, Gemini, and Cursor. |
