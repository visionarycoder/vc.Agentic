---
name: "unit-test-hardening"
description: "Harden .NET unit tests, deterministic assertions and analyzer or generator coverage against the approved test plan and repository thresholds."
metadata:
  metadata-version: "1.0.0"
  title: "Unit Test Hardening"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# Unit Test Hardening

For governed delivery, the TA owns verification design and accepts independent evidence. Only an independent Test Developer on a separate PM assignment with a TA-approved plan may change tests, test projects or fixtures. Production contributors may run the tests and correct production code. Route Markdown and status through the Scribe.

## Purpose

Use this skill to build and maintain high-quality unit tests that are stable, readable, and aligned with Microsoft guidance.

## Primary Sources

Apply guidance in this order:

1. Microsoft unit testing best practices:
- https://learn.microsoft.com/dotnet/core/testing/unit-testing-best-practices

2. Microsoft code coverage guidance:
- https://learn.microsoft.com/dotnet/core/testing/unit-testing-code-coverage
- https://learn.microsoft.com/dotnet/core/additional-tools/dotnet-coverage

3. Microsoft Roslyn/source generator references (when applicable):
- https://learn.microsoft.com/dotnet/api/microsoft.codeanalysis.generatordriver.rungeneratorsandupdatecompilation
- https://learn.microsoft.com/dotnet/api/microsoft.codeanalysis.csharp.csharpgeneratordriver.create
- https://learn.microsoft.com/dotnet/csharp/language-reference/compiler-messages/source-generator-errors

4. Repository guidance:
- docs/test-coverage-plan.md
- docs/roadmap.md
- docs/ref/dotnet-csharp.pdf
- docs/ref/dotnet-fundamentals.pdf

## When To Use

Use when tasks include:

- adding tests for new behavior,
- fixing brittle tests after expected output drift,
- improving branch/line coverage,
- implementing deterministic test patterns for generators/analyzers/code fixes,
- validating coverage thresholds for release readiness.

## Core Rules

### UTH0001: AAA + Single Concern

Each test must follow Arrange-Act-Assert and verify one concern.

### UTH0002: Naming Standard

Use `MethodName_Scenario_ExpectedBehavior` naming.

### UTH0003: Required Test Matrix

For each changed behavior, include:

- happy path,
- boundary cases,
- invalid input cases,
- failure/exception paths,
- deterministic output checks where applicable.

### UTH0004: Avoid Overspecified Assertions

Assert behavior and contracts, not incidental formatting unless formatting is the contract.

### UTH0005: Isolate Unit Tests

Avoid infrastructure dependencies; use mock/fake dependencies for deterministic and fast execution.

### UTH0006: Roslyn Test Expectations

For generators/analyzers/code fixes, validate:

- expected diagnostics and IDs,
- generated source shape/contracts,
- absent-attribute/unsupported-context behavior,
- deterministic outputs across repeated runs.

### UTH0007: Coverage Gate

Use the target repository runner, required metrics, scope, exclusions and thresholds. Capture the actual report. Report missing coverage as unverified and never lower an approved threshold.

### UTH0008: Defect Logging

Route production defects to the PM with the symptom, repro, impact and evidence. Use the designated corrective work store through the Scribe.

## Execution Workflow

1. Identify test gaps and brittle assertions.
2. Add/update tests with AAA and theory/data-driven patterns.
3. Run targeted tests, then full solution tests.
4. Collect coverage and report line-rate.
5. Document confirmed out-of-scope production defects.

For vc.Ifx repository maintenance use its serialized runner and coverage report. For application suites use the suite’s assigned test entry point.

## Output Contract

For each run, provide:

1. Tests added/updated and rationale.
2. Test summary (total/passed/failed).
3. Coverage result (line-rate and report path).
4. Confirmed production defects, or explicit none-found statement.
