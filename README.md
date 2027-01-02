---
metadata-version: "1.0.0"
title: "vc.Agentic"
description: "Reusable agent skills, runtime adoption guidance, supporting resources, task templates, and illustrative component scaffolds."
document-type: "index"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2027-01-02"
---

# vc.Agentic

[![Validate](https://github.com/visionarycoder/vc.Agentic/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/visionarycoder/vc.Agentic/actions/workflows/validate.yml)

vc.Agentic is a reusable library of agent skills, supporting references, scripts and assets, task templates, and illustrative component scaffolds. It helps agents carry out assigned work through discovery, planning, implementation, review, and verification within the consuming project's accepted requirements and designs.

The library is technology-neutral by design: it keeps process, quality, and decision guidance and leaves product- and framework-specific how-to to the model and the project. Main areas are planning and execution workflow, debugging and verification, testing and test quality, code review and refactoring, security scanning and hardening, volatility-based decomposition (VBD), documentation and writing, data analysis and visualization, and skill authoring and maintenance. Its maintenance tools validate skill packaging and keep the catalogs, inventory, and solution aligned with the library.

For execution, install the [local operator runtime](runtime/README.md) from the pinned Framework bundle. Use [provisioning and continuous service roles](runtime/service.md) to bind the approved launch and schedule assignments. The host records decisions and audit holds. A ready decision permits explicitly granted planning work. Implementation still requires planned evidence. Read the [provider limits](runtime/providers.md) and [qualification procedure](runtime/qualification.md) before activation. Skills supply guidance and grant no authority.

[Table of contents](docs/toc.md) · [Documentation index](docs/index.md) · [Skill catalog](.agents/README.md)

## How to use it

For an assignment that uses role-based guidance, open the selected [role module](.agents/modules/README.md) for the current assignment. Each module uses existing skills for the work and handoff.

1. Point your agent harness at this repository (see [agent harnesses](#agent-harnesses)). Agents are directed to [AGENTS.md](AGENTS.md), which is the entry point.
2. Let the agent read [skill-discovery-guide](.agents/skills/skill-discovery-guide/SKILL.md) when the right skill is unclear, then [skill-selection](.agents/skills/skill-selection/SKILL.md) to choose the smallest relevant set.
3. Read only the skills the task needs. Each package has one `SKILL.md` and may include references, scripts, or assets.

You can also browse the [catalog](.agents/README.md) or [inventory CSV](.agents/inventory.csv) yourself, or start from the [recommended core and optional collections](.agents/collections.md). Client discovery and tool availability depend on the consuming environment; this repository does not imply global installation.

## Agent harnesses

The proposed [code reuse procedure](runtime/code-reuse.md) coordinates Codex, Hermes, GitHub Copilot, Claude Code and OpenCode through one protected host. See [index maintenance](runtime/index-maintenance.md) for startup and recovery and [qualification](runtime/code-reuse-qualification.md) for the required evidence. Entry instructions alone cannot enforce protected writes. This release documents the requirements. Runtime enforcement remains pending.

Use the suite's adopted Governance revision to resolve which rules apply. The [version reset guidance](AGENTS.md#working-on-a-governed-assignment) maps historical 2.x thresholds to the 0.x development baseline.

Start governed suites with [project initialization](.agents/skills/project-initialization/SKILL.md). Use [delivery validation](.agents/skills/delivery-validation/SKILL.md) at each decision. The optional [suite delivery adapter](samples/delivery/README.md) exercises the adopted Governance rules with Ifx SQLite storage.

When the adopted Governance revision requires a coordinated runtime, use the [agent runtime directory](https://github.com/visionarycoder/vc.Governance/blob/a1e1bd9e6ff30780262e404ad6dc3d7c02a14ade/docs/software-delivery-governance/infrastructure/durable-context-and-rehydration.md#agent-runtime-directory) through project initialization. The consuming suite hosts one coordinated runtime across humans, worktrees and platforms. Git carries approved portable records; local SQLite carries operational state. The [portable record checker](tools/README.md#portable-records) validates the reference format and supplies an ordered reconstruction plan. Use the runtime only behind an operator-controlled boundary. Schedule supervision independently of workers.

When the adopted Governance revision defines virtual actors, follow the [virtual actor lifecycle](.agents/skills/virtual-actor-lifecycle/SKILL.md) to route messages, put workers to sleep and restore them by address.

When the adopted Governance revision requires harness qualification, use [harness qualification](.agents/skills/harness-qualification/SKILL.md) with the suite's approved policy and independently collected observations. The scripts help check evidence and recovery decisions. The application suite hosts its agents, enforces permissions and retains the evidence.

When the adopted Governance revision defines specialist handoffs, use [specialist assignments](.agents/skills/specialist-assignments/SKILL.md) to prepare schema, environment and client handoffs and collect PO journey decisions.

| Harness | Entry mechanism |
| --- | --- |
| Codex | [AGENTS.md](AGENTS.md) (read natively) and a `SessionStart` hook in [.codex/hooks.json](.codex/hooks.json); Codex asks you to review and trust the hook on first use |
| Claude Code | [CLAUDE.md](CLAUDE.md) (imports `AGENTS.md`) and a `SessionStart` hook in [.claude/settings.json](.claude/settings.json) |
| GitHub Copilot | [.github/copilot-instructions.md](.github/copilot-instructions.md); [Copilot sessionStart hook](.github/hooks/entry.json) |
| Gemini CLI | [GEMINI.md](GEMINI.md) (imports `AGENTS.md`) and a `SessionStart` hook in [.gemini/settings.json](.gemini/settings.json) |
| OpenCode | [AGENTS.md](AGENTS.md), loaded natively by OpenCode |
| Hermes Agent | The operator supplies the adopted [AGENTS.md](AGENTS.md) and assignment reference in trusted session instructions. Repeat the handoff after a reset. |
| Cursor | [.cursor/rules/vc-agentic.mdc](.cursor/rules/vc-agentic.mdc) |

The startup hooks run [tools/agent_entry.py](tools/agent_entry.py), which prints the "Start here" section of `AGENTS.md`. Gemini CLI and GitHub Copilot consume the JSON output of the same entry point. OpenCode loads `AGENTS.md` natively. The session hooks need Python on the path.

## Version

Current development version is **0.5.1**. See [VERSION.md](VERSION.md) for versioning rules and change history.

## Skills

All skills live in [.agents/skills](.agents/README.md). Skills for volatility-based decomposition use the `vbd-` prefix.

## Solution

[vc.Agentic.slnx](vc.Agentic.slnx) lists every repository file under solution folders so the library can be browsed and searched in Visual Studio. It contains no buildable projects; the component samples are illustrative. `python tools/skills.py refresh` regenerates it and `check` reports when it is stale.

## Repository boundaries

| Repository | Owns |
| --- | --- |
| vc.Agentic | Reusable skills, supporting task templates, illustrative initialization examples |
| vc.Governance | Method rules, roles, required constraints, approval routes, lifecycle and artifact contracts |
| vc.Ifx | Production libraries, generators, analyzers, code fixes, proxies, and their executable tests |
| vc.Lingua | The agent communication language: the Human and Wire profiles, the software ontology, and lexicons |
| Consuming application | Its requirements, accepted design, implementation, tests, and operational evidence |

Governance catalogs its own administrative and documentation skills. Governing specifications stay in their owning repository instead of being copied into skill instructions. Consuming projects select applicable skills and reusable Ifx capabilities under their approved designs; collection membership does not select an application architecture or technology baseline.

## Templates and examples

- [Task and initialization templates](templates/README.md)
- [Component initialization samples](samples/components/README.md)
- [Package verification](.agents/verification.md)
- [Project and host prerequisites](.agents/host-requirements.md)

The component examples illustrate the requested ILoggerFactory constructor, separate interface and class files, and adaptation to the verified Ifx base API. They are starting structures, not production implementations or accepted component designs.

## License

Original repository material uses the [MIT License](LICENSE). Imported skills and other third-party material retain their existing licenses and notices. The repository license does not replace those terms or establish permission for imported material whose original terms are unverified.

## Maintenance

The [instruction consistency check](tools/README.md#instruction-consistency) must pass for every candidate before acceptance. It verifies local assignment rules and resolves Governance references before the Windows validation matrix runs.

Every skill uses the [extended metadata profile](tools/README.md). Run `python tools/skills.py check` to validate the library and `python tools/skills.py refresh` after changes (it also regenerates the solution). The GitHub Actions validation workflow runs the frontmatter validator, repository check, and maintenance unit tests on pushes and pull requests across Python 3.10, 3.11, and 3.12.

See [third-party notices](THIRD_PARTY_NOTICES.md) for bundled license evidence.
