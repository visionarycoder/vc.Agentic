---
name: "vbd-project-ontology"
description: "Generate and maintain the PO-owned suite ontology alongside requirements, route term proposals and trace revised entries to affected work."
metadata:
  metadata-version: "1.0.0"
  title: "VBD project ontology"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "vbd"
---

# VBD project ontology

At launch register intake under the CEO grant. Dispatch substantive ontology work after readiness through the normal assignment lifecycle. A restart reuses the registered addresses.

Use the suite's adopted [project ontology procedure](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/the-method/ontology.md). Apply only the steps for the assigned role. The suite holds one authoritative document at `docs/business/ontology.md`.

## PM work package

On restart look up the suite, artifact address and existing work before creating anything. Link CEO direction, user input, requirements and use cases at their source revisions. Include the current document revision or expected absence, scope, consumers and open questions.

For later discoveries, link a matching open proposal or create a follow-up PO assignment. Capture the proposed wording, reason, evidence and affected consumers. The SA and other consumers can propose changes only. Continue unrelated work.

## PO generation

1. Read existing entries before extracting nouns, verbs, relationships, states and constraints. Compare conflicting usage against original sources. Keep distinct meanings separate.
2. Draft the [ontology template](assets/ontology.md) in memory. Reuse stable addresses and increment only changed entry revisions. Keep implementation details out unless they need a shared definition. Leave unsupported claims open.
3. Record approval, rejection or deferral with rationale. Keep unresolved proposals in their work records until accepted. Include a revisit trigger and identify any blocked uses. Preserve the prior approved definition while a proposal is pending.
4. Submit the authorized change to the suite Scribe with the expected revision and work reference. Verify the returned revision and receipt. The PM checks sources, dispositions, dependencies and receipt before closure.

## Consumers and verification

Pin each used entry's address, revision and SHA-256 in the Change Set inputs. Hash the stored UTF-8 bytes from its level-two heading up to the next level-two heading or EOF, including the final LF. Keep spacing of unchanged entries intact. Link requirements, designs, contracts and tests to the entries they use.

The PM traces changed entries to dependent work, invalidates affected checkpoints and evidence, and reassigns against the new baseline. The AA checks contract vocabulary and the TA checks expected behavior. Obtain fresh reviews and verification for affected work. An unrelated addition leaves existing entry hashes intact.
