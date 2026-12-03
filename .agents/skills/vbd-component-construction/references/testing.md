---
title: Testing
doc_type: reference
status: active
last_updated: 2026-12-03
---
# Testing

Only the independently assigned Test Developer creates or changes test projects, tests and infrastructure. Follow the TA-approved plan for unit and integration coverage. Production Developers may run existing tests and report gaps to the TA through the PM.

## Service test projects

```text
<VaultType>.<Capability>.Service.UnitTests
<VaultType>.<Capability>.Service.IntegrationTests
```

References:

```text
Service.UnitTests
    -> Service
    -> Contract

Service.IntegrationTests
    -> Service
    -> Contract
```

Do not generate meaningless placeholder tests such as `Test1`.

## ORM integration tests

For each Access ORM project:

```text
Access.<Capability>.Orm.<Resource>.IntegrationTests
    -> Access.<Capability>.Orm.<Resource>
```

Do not reference the Service project from ORM integration tests.

## Framework choice

Follow repository convention when it is clear.

Route conflicting conventions to the TA. Escalate undecided technologies through the SA to the EA.

## Fakes in tests

Tests may explicitly register the Simulator or Emulator in an isolated `IServiceCollection` without using runtime `ModuleRegistry` discovery.

The real implementation remains the default outside explicit test/runtime substitution.
