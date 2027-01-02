---
metadata-version: "1.0.0"
title: "Lingua reference validator (MSG-08)"
description: "Deterministic reference validator for Lingua v1 messages against a pinned specification package."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2027-01-02"
---

# Lingua reference validator (MSG-08)

This tool answers one question mechanically: does a Lingua v1 message
conform to the pinned Lingua v1 specification package?

It is deterministic: no randomness, no network, no language-model
inference, and no wall-clock timestamps in any output. The same input
always produces byte-identical output.

## Usage

```
python tools/lingua_validate --profile wire --message "<text>"
python tools/lingua_validate --profile human --input messages.txt
python tools/lingua_validate --corpus
python tools/lingua_validate --profile wire --spec <path> --message "<text>"
```

Output is JSON:

```
{"ok": true, "errors": [], "warnings": []}
{"ok": false,
 "errors": [{"code": "E300", "message": "...", "position": 12}],
 "warnings": []}
```

Exit codes: `0` when the message is valid (or the corpus fully matches),
`1` on validation failure, `2` on a tool or spec integrity error.

`--input` reads one message per line and prints one JSON result per line.

## Select the Lingua validator

Retain the existing command for the historical pinned specification. To validate new messages through Lingua, export the selected specification and use its exact source checkout. Install PyYAML in the environment that runs the selected validator.

```text
python tools/lingua_validate --lingua-checkout <checkout> --lingua-revision <commit> --manifest-sha256 <digest> --spec <export-directory> --profile wire --input messages.txt
```

Use the approved SHA-256 of the Lingua `export-manifest.json`. Agentic checks that the checkout and export match the selected revision. The Lingua implementation verifies the exported assets. The command retains its message, file, and corpus modes and exit code conventions. The old vendored JSON files serve the historical command path.

## Validation steps

The tool implements vc.Lingua `docs/semantic-validation.md`:

| Step | Check | Implementation |
| --- | --- | --- |
| 1 | Lexical form | `gram.py` tokenizer (Err.v1 E101) |
| 2 | Gram.v1 parse | `gram.py` recursive-descent parser (E100–E104) |
| 3 | Token resolution | active Lex profile (E300/E301) |
| 4 | Ontology concept resolution | Ont.Software.v1 concepts (E300) |
| 5–7 | Artifact resolution, containment, relation validity | pluggable; no-context default passes with a recorded warning |
| 8 | Task and Workflow rules | lifecycle table check for STATE-DECLARATION messages (E501) |

Steps 5–7 require an artifact context the validator does not hold. A
caller can pass a context resolver (a callable that takes the parsed
message and returns error dicts). Without one, the report records a
warning.

Step 8, no-context default: for a state declaration whose reference ends
in a lifecycle-tracked subject (`work.task` or `work.attempt`), the
declared result state must be a state of that subject's lifecycle in the
loaded workflow table. The validator cannot check the current state
without a live task context; it checks the target state.

## Spec package pin

The spec package in `spec/` is a vendored, pinned copy of the Lingua v1
specification package:

- Repository: vc.Lingua
- Commit: `a2048202e7978543052f0b67074a290a15dd743e`
- Pinned date: 2026-12-15

`spec/PIN.json` records the SHA-256 of every source file and every
generated file. The validator verifies the generated hashes at load and
refuses to run on a tampered package (exit code 2). The vendored files
are JSON (standard library only, per the vc.Agentic tools convention);
`spec/GRAMMAR.ebnf` is a verbatim copy of the grammar for reference.

`gram.py` is ported from the vc.Lingua reference parser
(`tests/gram_reference.py`) at commit `0f3ea54`; the grammar is unchanged
in `a204820` (MSG-02 adds concepts, lexicon tokens, and lifecycle states,
not grammar productions). Both implementations follow the same lexical
analysis contract and must agree on acceptance for any input.

## Corpus and cross-check

`corpus.json` holds 37 cases: 27 positive (every fixed documented
example plus the canonical call-and-response cycle plus the MSG-02
review-cycle cases) and 10 negative (every probe-rejected form plus
undefined-symbol, malformed-envelope, mixed-profile, and lifecycle
cases).

The 22-probe cross-check from the framework messaging gap review
reproduces as follows:

- 14 probe forms reproduce their original disposition verbatim
  (A1–A4, B1–B4, B6, C1–C4, C6).
- 2 probe forms (D1, D2) flipped from accept to reject per the MSG-10
  grammar amendment. The flip is the proof that the amendment works:
  cases n03 and n04.
- 2 probe forms (B5, C5, the canonical acceptance message) parsed but
  were rejected by the strict step-8 check at the original pin, because
  the loaded workflow table had no Approved state. This was the MSG-02
  state-vocabulary gap (cases n11 and n12). MSG-02 resolved the gap
  (vc.Lingua a204820): the acceptance message is now accepted
  (cases p21 and p22), and the review cycle is covered by cases p23 to
  p27.
- 4 probe forms (A5–A8) were documentation fragment lines. MSG-04
  replaced them with complete messages (cases p04, p05, p06, p12); the
  undefined-symbol defect class is retained as case n02.

## Known limitations

- Resolution errors (E300, E301) surface as the root cause inside an E100
  envelope for DECLARATION-BODY and REQUEST-BODY alternatives. The
  acceptance decision is correct; the top-level code reflects the
  alternative that failed first.
- Steps 5–7 are not evaluated without an artifact context.
- MSG-02 was resolved 2026-12-15 (vc.Lingua a204820, v0.5.0): the review
  states are dedicated tokens (rev/InReview, sap/Approved, rej/Rejected)
  and the taskLifecycle table carries them. The acceptance message is
  accepted (cases p21, p22).
