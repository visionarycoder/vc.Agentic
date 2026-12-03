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

## Known inputs and outputs

For an isolated consumer test, inject a substitute for the published provider interface. Keep it in the existing test project. Use an approved mocking library such as [NSubstitute](https://nsubstitute.github.io/help/return-for-args/) for .NET when appropriate. Keep the dependency and setup out of production, Contract and Service projects.

For a Manager calling Access, configure the expected request and response with `Returns`. Exercise the real Manager. Assert its result and verify the expected call arguments and any prohibited follow-up calls with [received call checks](https://nsubstitute.github.io/help/received-calls/). Do not let an unconfigured default response stand in for a specified failure. Include the case where a save succeeds with a logging fault and the case where a fault prevents the save. Use the approved flow for each outcome.

Use a separate [simulator or emulator](substitutes.md) only when an in-process substitute cannot meet the scenario. Preserve separate evidence from integration with the real Access service.

## Fakes in tests

Tests may explicitly register the Simulator or Emulator in an isolated `IServiceCollection` without using runtime `ModuleRegistry` discovery.

The real implementation remains the default outside explicit test/runtime substitution.
