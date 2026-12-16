---
metadata-version: "1.0.0"
title: "Skill maintenance"
description: "Maintain consistent skill metadata, navigation, and package structure."
document-type: "index"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-16"
---

# Skill maintenance

## Instruction consistency

Run `python tests/test_instruction_consistency.py` for every change. Agentic CI
checks its own assignments, roles, and skill catalog.
[Framework coordinated compatibility](https://github.com/visionarycoder/vc.Framework/blob/main/docs/smoke-testing.md#coordinated-compatibility)
checks Governance links at the selected revisions. Run
`python tests/governance_links.py <Governance-checkout>` to verify those links
locally.

Use Python 3.10 or later. These tools use the standard library and do not execute
bundled skill helpers, contact cloud services, or change third-party license text.
Run commands from the repository root, or supply `--root` before the subcommand.

## Portable records

The [portable record checker](portable_records.py) is a reference implementation of the default shared directory format. Run it from an independently controlled environment against the protected candidate and previous trusted revision, not the worker's working tree.

```text
python tools/portable_records.py --repo <suite-checkout> --suite <suite-id> --revision <candidate-commit> --base <previous-protected-commit>
```

Capture stdout as UTF-8 bytes in an ignored local staging directory if a replay plan is needed; do not use a shell redirection that transcodes the bytes. A nonzero exit blocks acceptance. Omit the base only for reconstruction from an already authenticated revision, never to waive immutable-history checks. The suite owns the actual gate, permission checks, signing/provenance validation and artifact resolution. The checker cannot authenticate principals, verify external artifact bytes or establish a live runtime lease.

For the reference format, commit only these paths. JSON objects use UTF-8 without BOM, LF and a terminal LF. SHA-256 hashes the exact committed blob bytes, not parsed or reserialized JSON. The publisher must preserve those bytes. Add `/.agentic/local/` to the consuming repository's root `.gitignore`. The checker rejects any tracked runtime files, links or unsupported file types within the root regardless of ignore rules. Apply the approved security classification before publishing any content. The following file shapes are a reference design, not an extension of Governance's normative schema:

| Path (relative to `.agentic/shared/`) | Required fields in addition to `schemaVersion: 1` and `suiteId` |
| --- | --- |
| configuration.json | None (suite identity only) |
| agents/sa/manifest.json | address, role, authorityRef, status (registered or retired; not execution state) |
| events/UUID.json | eventId, address, eventType, authorRef, authorizerRef, authorityRef, expectedRevision, sequence, previousDigest, resultingRevision, causalEventIds, correlationId, payload, artifactRefs |
| proposals/UUID.json | proposalId, address, authorRef, expectedRevision, proposalType, payload, artifactRefs |
| checkpoints/UUID.json | checkpointId, heads, artifactRefs |

Identifiers are canonical nonzero lowercase UUIDs. Addresses use the Governance portable slug convention; the `agent/sa` manifest maps to `agents/sa/manifest.json`. Registration requires an authorized grant independently of this file. A complete portable payload is a record snapshot, not a command. The reference stream starts at expected revision 0 and advances sequence and revision together. Its first previousDigest is null; subsequent values are the exact predecessor blob's lowercase hexadecimal SHA-256. Each causalEventIds entry is an accepted event identifier. correlationId is null or a nonempty reference. A proposalType is proposal or disposition; a disposition payload refers to the original proposalId, decision, authorizerRef and authorityRef. Stale and competing proposals remain separate and do not become accepted events by merging Git branches. Each checkpoint head has address, eventId, sequence and sha256; artifactRefs entries have address, revision and sha256. All referenced artifacts and approvals still require independent verification.

The checker validates suite identity, canonical paths, immutable accepted history against the previous protected commit, unique identifiers, per-stream continuity, cross-stream causal order and checkpoint heads. It outputs a deterministic replay plan bound to the resolved candidate and base, including exact event bytes and hashes in causal order. On reconstruction, use the plan only after validating the current approved suite baseline and every external artifact and authority reference. Reconcile unpublished state and uncertain effects; never restore an activation from the plan. The [delivery sample](../samples/delivery/README.md) demonstrates reconstruction of an isolated Ifx SQLite projection.

## Lingua validator

`tools/lingua_validate` is the deterministic reference validator for Lingua v1 messages (MSG-08). It validates one message, a file of messages, or the bundled corpus against the vendored, pinned Lingua v1 specification package. See [tools/lingua_validate/README.md](lingua_validate/README.md) for usage, the spec pin, and the corpus cross-check.

Run the unit tests with `python -m unittest tests.test_lingua_validate`.

## Validate

```text
python tools/validate_frontmatter.py
python tools/skills.py check
python -m unittest discover -s tests -p "test_*.py"
```

The dedicated validator checks every skill entrypoint's extended header. The full
check adds directory/name parity, nested entrypoints, Markdown formatting, local
navigation, unwanted package artifacts, inventory consistency, and the stand-alone
purity scan ([check_purity.py](check_purity.py), vc.Governance invariant I-38: no
project-instance references, machine-specific paths, or denylisted names). Both
return a nonzero exit code on errors. `python tools/check_purity.py` also runs the
scan standalone. Validation does not prove semantic usefulness or runtime
compatibility.

## Extended skill header

```yaml
---
name: "example-skill"
description: "Describe the capability and when it applies."
metadata:
  metadata-version: "1.0.0"
  title: "Example Skill"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---
```

The required skill fields stay at the top level. Extended maintenance fields live
inside `metadata`, which keeps the package agent-neutral. `title` matches the first
H1 heading. `updated` records maintenance, not original authorship or source dates.
Collections are defined in the tool and shown in the generated catalog.

This profile uses a deliberately restricted YAML subset: JSON double-quoted string
values, unique kebab-case keys, and two-space indentation under `metadata`. It does
not accept YAML lists, aliases, tags, booleans, or multiline scalar syntax. Optional
standard scalar fields such as `license`, `compatibility`, and `allowed-tools` are
preserved. Do not set `license: MIT` on imported material without a basis for it.
Supporting references and source assets retain their own formats; the skill-header
profile applies to `SKILL.md`, not every Markdown example or third-party file.

## Add and normalize

```text
python tools/skills.py new example-skill --description "Describe the capability." --collection optional
python tools/skills.py new example-skill --description "Describe the capability." --collection optional --apply
python tools/skills.py normalize
python tools/skills.py normalize --apply
python tools/skills.py refresh
```

`new` and `normalize` preview changes unless `--apply` is present. A new entrypoint
is a draft scaffold; write its actual workflow before publication. Normalization
preserves names, descriptions, standard optional fields, and extra string metadata.
It updates the maintenance date, makes the title explicit, and normalizes header
and body formatting. It never invents a creation date or changes license files.
Use `--date YYYY-MM-DD` before the subcommand for an explicit maintenance date.

`refresh` rebuilds the inventory, both catalogs, and `vc.Agentic.slnx` (every
repository file listed under solution folders) from current files. `check` reports a
stale inventory or solution. It does not
scan the computer, recover deleted skills, rewrite skill instructions, or recreate
collection snapshots. Review and commit generated catalog changes with the skills. When adding, removing or renaming a skill, update the [topic index](../.agents/skills/skill-discovery-guide/references/inventory-by-category.md) once. The maintenance tests check membership, ownership conflicts and handoffs. The delivery fixture also resolves Governance references against the supplied checkout.

`tools/agent_entry.py` prints the "Start here" section of `AGENTS.md`. The Claude Code
(`.claude/settings.json`) and Codex (`.codex/hooks.json`) session-start hooks run it so
agents learn the repository purpose and entry point.

## Rename, remove, and clean links

```text
python tools/skills.py rename old-name new-name
python tools/skills.py rename old-name new-name --apply
python tools/skills.py remove obsolete-name
python tools/skills.py remove obsolete-name --apply
python tools/skills.py fix-links
python tools/skills.py fix-links --apply
```

Mutating commands validate package names and resolved boundaries before changing
files. Renames update current path references and invocation names, then refresh
the inventory. Removal previews targets, requires `--apply`, removes links to absent
files, and refreshes the catalogs. Link cleanup strips unavailable link targets while
retaining labels; it does not invent replacement files or inspect fenced examples.
Use the rename command before moving a skill so valid references can be updated.

## Review overlaps

```text
python tools/skills.py audit
```

The audit reports exact normalized-body duplicates and description-similarity
candidates. Similarity is a review aid, not permission to merge. Distinct provider,
framework, domain, authoring, and review modes can have similar descriptions.
Keep executable fixtures under `tests`, outside the discoverable skill directory.

## Measure skill novelty

```text
python .agents/skills/skill-novelty-audit/scripts/novelty.py scan .agents/skills
python .agents/skills/skill-novelty-audit/scripts/novelty.py items .agents/skills/<name>/SKILL.md --out items.jsonl
python .agents/skills/skill-novelty-audit/scripts/novelty.py score results.jsonl
```

`scan` ranks skills by generic-prose share as a review aid for knowledge skills;
it over-flags process skills. `items` and `score` support a two-arm
(with/without skill) evaluation graded outside this repository. The script makes
no model or network calls. See the `skill-novelty-audit` skill for the method.
Keep generated item and result files outside skill directories.
