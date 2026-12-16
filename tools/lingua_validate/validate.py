"""Lingua reference validator (MSG-08).

A deterministic reference validator for the Lingua v1 message language.
It answers one question mechanically: does this message conform to the
pinned Lingua v1 specification package?

Input: message text, a lexical profile (wire or human), and the path to a
pinned spec package (default: the vendored package in spec/).
Output: JSON on stdout:

    {"ok": true, "errors": [], "warnings": []}
    {"ok": false,
     "errors": [{"code": "E300", "message": "...", "position": 12}],
     "warnings": []}

Exit codes: 0 when the message is valid (or the corpus fully matches),
1 on validation failure, 2 on a tool or spec integrity error.

Deterministic: no randomness, no network, no language-model inference, no
wall-clock timestamps in any output. The same input always produces
byte-identical output.

Validation steps (vc.Lingua docs/semantic-validation.md):

    1. Lexical form            - implemented (gram.tokenize).
    2. Gram.v1 parse           - implemented (gram.Parser).
    3. Token resolution        - implemented (active Lex profile).
    4. Ontology concept        - implemented (Ont.Software.v1 concepts).
       resolution
    5. Artifact resolution     - pluggable; no-context default passes.
    6. Containment             - pluggable; no-context default passes.
    7. Relation validity       - pluggable; no-context default passes.
    8. Task and Workflow rules - implemented against the loaded lifecycle
                                 table for STATE-DECLARATION messages.

Steps 5-7 require an artifact context the validator does not hold. A
caller may pass a context resolver: a callable that takes the parsed
message and returns a list of error dicts. Without one, the report
records a warning that steps 5-7 were not evaluated.

Usage:

    python tools/lingua_validate --profile wire --message "<text>"
    python tools/lingua_validate --profile human --input messages.txt
    python tools/lingua_validate --corpus
    python tools/lingua_validate --profile wire --spec <path> --message "<text>"

One message per line in --input; blank lines are skipped.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

import gram

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SPEC = os.path.join(HERE, "spec")
DEFAULT_CORPUS = os.path.join(HERE, "corpus.json")

# Step 8: lifecycles that apply to a state declaration, by the concept of
# the last reference segment's token.
LIFECYCLE_BY_CONCEPT = {
    "work.task": "taskLifecycle",
    "work.attempt": "attemptLifecycle",
}


class SpecIntegrityError(Exception):
    """The vendored spec package does not match its PIN.json hashes."""


class Spec:
    """The loaded, hash-verified spec package."""

    def __init__(self, spec_dir):
        self.spec_dir = spec_dir
        with open(os.path.join(spec_dir, "PIN.json"), encoding="utf-8") as h:
            self.pin = json.load(h)
        self._verify_hashes()
        self.profiles = {
            "wire": gram.Profile("wire", spec_dir),
            "human": gram.Profile("human", spec_dir),
        }
        with open(os.path.join(spec_dir, "ontology.json"), encoding="utf-8") \
                as h:
            ontology = json.load(h)
        self.lifecycles = {
            "taskLifecycle": ontology.get("taskLifecycle", {}),
            "attemptLifecycle": ontology.get("attemptLifecycle", {}),
        }
        self.repository = self.pin.get("repository", "")
        self.commit = self.pin.get("commit", "")

    def _verify_hashes(self):
        for name, expected in sorted(self.pin.get("generated", {}).items()):
            path = os.path.join(self.spec_dir, name)
            if not os.path.exists(path):
                raise SpecIntegrityError("The spec package is missing "
                                         + name + ".")
            with open(path, "rb") as h:
                data = h.read()
            # Tolerate line-ending conversion on checkout: the pin is over
            # the LF content (see .gitattributes).
            actual = hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
            if actual != expected:
                raise SpecIntegrityError("The spec file " + name
                                         + " does not match its PIN.json "
                                         "hash.")

    def report_pin(self):
        return {"repository": self.repository, "commit": self.commit}


def _check_step8(ast, spec, profile):
    """Semantic-validation.md step 8, no-context default.

    For a STATE-DECLARATION whose reference ends in a lifecycle-tracked
    subject (work.task or work.attempt), the declared result state must be
    a state of that subject's lifecycle. Without a live task context the
    validator cannot check the current state; it checks the target state
    against the loaded lifecycle table.
    """
    if ast is None or ast.get("kind") != "declaration":
        return []
    body = ast.get("body", {})
    if body.get("kind") != "state":
        return []
    reference = body.get("reference", "")
    last_segment = reference.split("/")[-1]
    token = last_segment.split("#")[0]
    concept = profile.concept_of(token)
    if concept not in LIFECYCLE_BY_CONCEPT:
        return []
    lifecycle_name = LIFECYCLE_BY_CONCEPT[concept]
    # The loaded lifecycle table is a transitions map: {state: [targets]}.
    # Its keys are the lifecycle's states.
    states = spec.lifecycles.get(lifecycle_name, {})
    state_token = body.get("result")
    state_concept = profile.concept_of(state_token)
    state_name = profile.concept_names.get(state_concept, state_concept)
    if state_name in states:
        return []
    return [{
        "code": "E501",
        "message": "The state " + repr(state_token) + " is not a state of "
                   "the " + lifecycle_name + " lifecycle that applies to "
                   + repr(token) + ".",
        "position": body.get("result_position", 0),
    }]


def validate_message(text, profile_name, spec, context_resolver=None):
    """Validate one message. Return a deterministic report dict."""
    warnings = []
    if profile_name not in spec.profiles:
        return {"ok": False,
                "errors": [{"code": "E101",
                            "message": "Unknown profile " + repr(profile_name)
                                       + ". Expected wire or human.",
                            "position": 0}],
                "warnings": warnings}
    profile = spec.profiles[profile_name]
    ast, errors = gram.parse_message(text, profile)
    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings}
    # Step 8: task and workflow rules against the loaded lifecycle table.
    errors = errors + _check_step8(ast, spec, profile)
    if errors:
        return {"ok": False, "errors": errors, "warnings": warnings}
    # Steps 5-7: pluggable artifact context; no-context default passes.
    if context_resolver is None:
        warnings.append("Steps 5-7 were not evaluated: no artifact context "
                        "loaded (semantic-validation.md steps 5-7).")
    else:
        errors = errors + list(context_resolver(ast))
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def run_corpus(spec, corpus_path=DEFAULT_CORPUS, validator=validate_message):
    """Run the bundled corpus. Return a deterministic report dict."""
    with open(corpus_path, encoding="utf-8") as h:
        corpus = json.load(h)
    cases = []
    for case in corpus.get("positive", []):
        report = validator(case["text"], case["profile"], spec)
        passed = report["ok"]
        cases.append({"id": case["id"], "profile": case["profile"],
                      "expect": "accept", "passed": passed,
                      "provenance": case.get("provenance", ""),
                      "errors": report["errors"]})
    for case in corpus.get("negative", []):
        report = validator(case["text"], case["profile"], spec)
        actual_code = report["errors"][0]["code"] if report["errors"] else None
        passed = not report["ok"]
        if passed and case.get("expectCode") is not None:
            passed = actual_code == case["expectCode"]
        cases.append({"id": case["id"], "profile": case["profile"],
                      "expect": "reject" + (
                          ":" + case["expectCode"]
                          if case.get("expectCode") else ""),
                      "passed": passed,
                      "provenance": case.get("provenance", ""),
                      "actualCode": actual_code,
                      "errors": report["errors"]})
    passed_count = sum(1 for c in cases if c["passed"])
    return {"ok": passed_count == len(cases),
            "spec": spec.report_pin(),
            "total": len(cases),
            "passed": passed_count,
            "failed": len(cases) - passed_count,
            "cases": cases}


def _dump(obj):
    """Deterministic JSON: sorted keys, fixed separators, terminal newline."""
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


class ExportAdapter:
    """Load the conformance implementation from an exact trusted checkout."""

    def __init__(self, checkout, revision, spec_dir, manifest_digest):
        checkout = Path(checkout).resolve()
        current = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout).decode("ascii").strip()
        if current != revision:
            raise SpecIntegrityError("Lingua checkout revision differs from the selected revision")
        tool_paths = ["tools/validate_message.py", "tools/lingua_grammar.py"]
        if subprocess.run(["git", "diff", "--quiet", revision, "--", *tool_paths], cwd=checkout).returncode:
            raise SpecIntegrityError("Lingua validator files differ from the selected revision")
        manifest = Path(spec_dir) / "export-manifest.json"
        if hashlib.sha256(manifest.read_bytes()).hexdigest() != manifest_digest:
            raise SpecIntegrityError("Lingua export manifest digest mismatch")
        sys.path.insert(0, str(checkout / "tools"))
        try:
            api = runpy.run_path(str(checkout / tool_paths[0]))
            try:
                self.spec = api["Specification"](spec_dir)
            except api["yaml"].YAMLError as error:
                raise SpecIntegrityError("invalid Lingua specification data") from error
        finally:
            sys.path.pop(0)
        if self.spec.revision != revision:
            raise SpecIntegrityError("Lingua checkout and export revisions differ")
        self.validator = api["validate_message"]

    def report_pin(self):
        return {"repository": "vc.Lingua", "commit": self.spec.revision}

    def validate(self, message, profile, _spec):
        return self.validator(message, profile, self.spec)


def main(argv):
    parser = argparse.ArgumentParser(
        prog="lingua_validate",
        description="Deterministic reference validator for Lingua v1 "
                    "messages (MSG-08).")
    parser.add_argument("--profile", default="wire",
                        choices=["wire", "human"],
                        help="Lexical profile (default: wire).")
    parser.add_argument("--message", help="One message text to validate.")
    parser.add_argument("--input", help="File with one message per line.")
    parser.add_argument("--corpus", nargs="?", const=DEFAULT_CORPUS,
                        default=None,
                        help="Run the corpus (default: the bundled corpus).")
    parser.add_argument("--spec", default=DEFAULT_SPEC,
                        help="Path to the pinned spec package.")
    parser.add_argument("--lingua-checkout", help="trusted Lingua checkout for the selected export")
    parser.add_argument("--lingua-revision", help="exact adopted Lingua commit")
    parser.add_argument("--manifest-sha256", help="approved SHA-256 of export-manifest.json")
    args = parser.parse_args(argv[1:])
    selected = (args.lingua_checkout, args.lingua_revision, args.manifest_sha256)
    if any(selected) and (not all(selected) or args.spec == DEFAULT_SPEC):
        parser.error("Select --lingua-checkout, --lingua-revision, --manifest-sha256 and --spec together.")

    if args.message is None and args.input is None and args.corpus is None:
        parser.error("Provide --message, --input, or --corpus.")

    validator = validate_message
    try:
        if args.lingua_checkout:
            spec = ExportAdapter(args.lingua_checkout, args.lingua_revision, args.spec, args.manifest_sha256)
            validator = spec.validate
        else:
            spec = Spec(args.spec)
    except (SpecIntegrityError, OSError, KeyError, ValueError, ImportError, subprocess.CalledProcessError) as e:
        print("Spec integrity error: " + str(e), file=sys.stderr)
        return 2

    if args.corpus is not None:
        report = run_corpus(spec, args.corpus, validator)
        sys.stdout.write(_dump(report))
        return 0 if report["ok"] else 1

    if args.message is not None:
        report = validator(args.message, args.profile, spec)
        sys.stdout.write(_dump(report))
        return 0 if report["ok"] else 1

    # --input: one JSON result per line, one per input line.
    failures = 0
    with open(args.input, encoding="utf-8") as h:
        for line in h:
            line = line.strip()
            if not line:
                continue
            report = validator(line, args.profile, spec)
            sys.stdout.write(json.dumps(report, sort_keys=True,
                                        ensure_ascii=True) + "\n")
            if not report["ok"]:
                failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
