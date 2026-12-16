---
metadata-version: "1.0.0"
title: "Role modules"
description: "Select guidance for an assigned role and load the applicable aspects."
document-type: "index"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Role modules

A role module guides the work and handoffs for one assigned role. An aspect provides reusable guidance for a part of that work. A module links to existing skills as aspects. Suite-level rules, approved designs, and the registered assignment determine which steps apply.

## Use a module

1. Open the module for the role and scope in the current assignment. For example, use the Application Architect module with the owned component named in the assignment.
2. Resolve the project's adopted [assignment and authority rules](../../AGENTS.md#working-on-a-governed-assignment) and the referenced inputs. On an existing project, start with the current artifact revision, known behavior, and existing checks for the affected scope. Send missing inputs and decisions to the responsible owner through the Project Manager.
3. Select the workflow for the work and read the linked aspects that apply. Use the [Agent Lexicon](../../lexicons/README.md) for supported agent-to-agent messages and the project's adopted Lingua revision. Write human-facing records in plain language.
4. Submit the output and evidence through the project's approved handoff. Cite the exact revisions and required decisions. Use the project's existing PR, CI and work records where its rules recognize them.

Projects opt in by referencing a module in an assignment or project instructions. The adopted delivery lifecycle and readiness checks apply to new and existing projects. Existing skill entry points and their discovery path also work directly. A module cannot grant authority, replace an approval, or authorize a runtime action.

## Use one module in an existing project

Use the current work tracker, repository, and review process. A local checkout of the adopted Agentic revision and Python 3.10 or later are sufficient to prepare the instructions. Select the role from the assignment. Open only that role guide and the applicable skills. This use needs no protected runtime, Ifx package, or Lingua profile.

For a contained component change, record the work item, base revision, owned component, allowed paths, intended result, behavior to preserve, existing checks, and known failures in `instructions.txt`. Prepare the assignment before approval:

~~~text
python .agents/modules/prepare_assignment.py instructions.txt --module developer --role dev
~~~

Use the prepared text in the current work item. For an amendment, load the VBD coding skill. Load the Manager, Engine, or Accessor skill only when it applies. Use Prepare Task Handoff to record the exact candidate, checks, observed results, and unresolved findings. Give the Test Architect a separate verification assignment and identify the contributor and evidence requirements. Obtain acceptance through the project's existing authority records.

If Governance applies, cite only the skills permitted for the registered role. A link supplies guidance within that authorized scope. Ask the Project Manager to route work that needs a skill outside the assignee's capability map. For a protected assignment, retain the adopted readiness and evidence requirements.

## Prepare an assignment message

Use the [machine-readable catalog](catalog.json) with the role and specialty from the project's approved assignment or grant. The preparer selects guidance and cannot establish the role or specialty. Run it from the pinned Agentic checkout, before approval of the exact assignment message.

~~~text
python .agents/modules/prepare_assignment.py instructions.txt --module auto --role dev
python .agents/modules/prepare_assignment.py instructions.txt --module database-developer --role dev --specialty database
~~~

Capture standard output as UTF-8 bytes. Use the complete output as the assignment message for manual delivery or the managed runtime. Preserve its exact line endings and final newline when setting the approved `messageSha256` or serializing the message into a dispatch request. The message includes module IDs, the SHA-256 of each guide, and the guide text. A specialty includes its base role guide. The original assignment instructions follow the guidance. Changing the prepared message requires the ordinary assignment reconciliation and approval procedure.

The `--module auto` option selects the guide from the supplied role and specialty. An explicit module ID must match that selection. An unknown role or specialty stops preparation when a module is selected. Omit `--module` to copy the original message bytes through unchanged. Use the same approval and dispatch paths in both cases.

## Existing-project pilot

Use the project's current work item, authority records, pull request workflow, and verification checks. Record the base revision, approved outcome, existing contract and affected consumers, behaviors to preserve, known check failures, and required evidence. Start with a contained change and record the accepted candidate and independent evidence. For a follow-on public contract change, start from that accepted revision. Request the appropriate design decision, identify affected consumers and compatibility checks, and sequence them against the approved contract publication. Apply the project's adopted readiness and lifecycle rules throughout.

## Catalog

### Core delivery

- [Product Owner](product-owner/MODULE.md)
- [Solution Architect](solution-architect/MODULE.md)
- [Application Architect](application-architect/MODULE.md)
- [Developer](developer/MODULE.md)
- [Project Manager](project-manager/MODULE.md)
- [Test Architect](test-architect/MODULE.md)
- [Test Developer](test-developer/MODULE.md)

### Architecture and operations

- [Enterprise Architect](enterprise-architect/MODULE.md)
- [Security Architect](security-architect/MODULE.md)
- [DevOps Architect](devops-architect/MODULE.md)
- [DevOps Developer](devops-developer/MODULE.md)

### Authority and oversight

- [CEO](ceo/MODULE.md)
- [Scribe](scribe/MODULE.md)
- [Governance Auditor](governance-auditor/MODULE.md)
- [Independent Observer](independent-observer/MODULE.md)
- [Supervisor](supervisor/MODULE.md)

### Component specialists

- [Database Architect](database-architect/MODULE.md)
- [Database Developer](database-developer/MODULE.md)
- [Infrastructure Application Architect](infrastructure-application-architect/MODULE.md)
- [Infrastructure Developer](infrastructure-developer/MODULE.md)
- [Client Application Architect](client-application-architect/MODULE.md)
- [Client Developer](client-developer/MODULE.md)
- [Ifx Application Architect](ifx-application-architect/MODULE.md)
- [Ifx Developer](ifx-developer/MODULE.md)
