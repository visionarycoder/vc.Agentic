---
title: Simulator and Emulator
doc_type: reference
status: active
last_updated: 2026-12-03
---
# Simulator and Emulator

Simulator and Emulator are optional executable substitutes that look like the real implementation from the consumer's perspective.

For known input and output pairs in a test, first use an [in-process substitute](testing.md#known-inputs-and-outputs) in the existing test project. The project requirements below apply only to separately runnable substitutes.

## Shared requirements

Each substitute:

- references the component Contract
- implements the same VBD interface as the real Service
- implements `IHealthCheck`
- inherits `ComponentBase<T>`
- receives logger first
- has its own `Module` class

## Simulator

Match only known request values to their expected outputs. For example, return a specified record for a known ID and the agreed error for a missing ID. Include `Success`, `ErrorsCollection` and `FaultsCollection` exactly as specified. A successful operation may still include a fault. Report unexpected input as an unsupported scenario. Avoid production algorithms, storage and downstream calls.

Naming:

```text
<VaultType>.<Capability>.Simulator
<Capability><VaultType>Simulator
<Capability><VaultType>SimulatorModule
```

## Emulator

Model only the realistic behavior required by the approved scenario. An emulator can keep resettable local state so that saving a record affects subsequent reads and deletes. It must be able to run with downstream components unavailable. Verify consumer-visible behavior against the published contract.

Naming:

```text
<VaultType>.<Capability>.Emulator
<Capability><VaultType>Emulator
<Capability><VaultType>EmulatorModule
```

## Runtime composition

The real Service is the default.

Simulator or Emulator requires explicit runtime/test composition.

Do not put implementation-selection conditionals into consumers.

Do not depend on DI registration order to choose an implementation.

## Simultaneous cloud exposure

When Service, Simulator, and Emulator must all be available simultaneously, expose them through explicit runtime/hosting topology so the caller can intentionally select an endpoint/instance that implements the same logical Contract.

That selection is a deployment/composition concern, not a Contract concern.
