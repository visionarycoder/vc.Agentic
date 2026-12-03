---
metadata-version: "1.0.0"
title: "Code Smell Detection"
description: "Preserve scoped source guidance for code-smell-detection."
document-type: "reference"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-03"
---

# Code Smell Detection

Use these signals to identify potential problems. Numeric examples are investigation aids. Never use line counts or percentage reductions as acceptance gates or productivity goals.

## When to Use

| Condition | Use |
|---|---|
| Code review for quality issues | Use this skill |
| Refactoring existing codebase | Use this skill |
| Generating new code | Use this skill (prevention) |
| Complexity or maintainability concerns | Use this skill |

## When Not to Use

| Condition | Alternative |
|---|---|
| Architecture-level design issues | Use `design-smell-detection` |

## Code Smell Catalog

Agent detects these code smells:

| Smell | Detection Signal | Impact | Reference |
|---|---|---|---|
| Duplicated Code | Repeated behavior or structurally similar implementations | Maintenance burden | [Reference](../../duplicated-code.md) |
| Long Method | Method >50 lines or cyclomatic complexity >10 | Difficult to understand | [Reference](../../long-method.md) |
| Large Class | Class >500 lines or >10 public methods | Too many responsibilities | [Reference](../../large-class.md) |
| Too Many Parameters | Method >5 parameters | Hard to call and test | [Reference](../../too-many-parameters.md) |
| Data Clump | Same group of variables passed together | Missing abstraction | [Reference](../../data-clump.md) |
| Shotgun Surgery | Single change affects many classes | Poor cohesion | [Reference](../../shotgun-surgery.md) |
| Feature Envy | Method uses another class's data heavily | Misplaced responsibility | [Reference](../../feature-envy.md) |
| Magic Numbers | Unexplained numeric or string literals | Reduced readability | [Reference](../../magic-numbers.md) |
| Primitive Obsession | Primitives instead of value objects | Weak domain model | [Reference](../../primitive-obsession.md) |
| Refused Bequest | Derived class violates base contract | Liskov violation | [Reference](../../refused-bequest.md) |

## Workflow

1. Agent scans code for smell detection signals.
2. Agent reports suspected impact and refactoring effort to the responsible architect for governed work or the designated reviewer for other projects.
3. Agent references detailed remediation guidance.
4. Agent proposes specific refactoring steps.
5. Agent validates refactoring preserves behavior.

Test: Run existing tests after refactoring.
Pass when independent checks confirm required behavior and the authorized change addresses the finding.

## Detection Rules

| Rule | Pattern | Refactoring |
|---|---|---|
| SMELL-001 | Possible duplicate across two or more locations | Compare responsibilities and request architectural review |
| SMELL-002 | Method >50 lines | Extract Method (compose method pattern) |
| SMELL-003 | Class >500 lines or >10 public methods | Extract Class or Extract Subclass |
| SMELL-004 | Method >5 parameters | Introduce Parameter Object or Builder |
| SMELL-005 | Same 3+ variables passed together | Introduce Value Object |
| SMELL-006 | Change requires edits to >5 classes | Move Method or Move Field |
| SMELL-007 | Method uses >3 fields from another class | Move Method to owner class |
| SMELL-008 | Unexplained numeric literal | Replace Magic Number with Symbolic Constant |
| SMELL-009 | Primitive for domain concept | Replace Data Value with Object |
| SMELL-010 | Derived class doesn't use base members | Replace Inheritance with Delegation |

## Integration with Static Analysis

**Tools:**
- SonarQube — Comprehensive code smell detection
- Roslyn analyzers — C#-specific smell detection
- ESLint — JavaScript/TypeScript smell detection
- PMD/CheckStyle — Java smell detection

**Metrics:**
- Cyclomatic complexity (>10 indicates Long Method)
- Lines of code per method/class
- Coupling metrics (afferent/efferent coupling)
- Maintainability index

## Verification Matrix

| Test | Run | Pass |
|---|---|---|
| Existing tests | `dotnet test` | All tests pass (behavior preserved) |
| Code metrics | Static analyzer | Review confirms maintainable implementation |
| Code duplication | Duplication detector | Verify agreed migrations and dispositions |
| Build verification | `dotnet build` | Zero compile errors |

## Prevention Guidance

Agent prevents smells when generating code:

- Keep methods focused on a single level of abstraction
- Keep classes focused on one responsibility
- Group parameters only when they form a meaningful concept
- Extract constants for domain-meaningful literals
- Introduce value objects for domain concepts
- Favor composition over inheritance

## Verification Checklist

Agent verifies:
- [ ] Code smell catalog scanned
- [ ] Responsible architect or designated project reviewer recorded the disposition
- [ ] Refactoring approach selected
- [ ] Behavior preservation validated via tests
- [ ] Authorized changes address the stated problem
- [ ] No new smells introduced
