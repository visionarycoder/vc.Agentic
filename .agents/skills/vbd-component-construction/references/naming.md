---
title: Naming Rules
doc_type: reference
status: active
last_updated: 2026-12-07
---
# Naming Rules

## C# files and namespaces

Use the exact project RootNamespace followed by the case-sensitive directory segments below the project. When moving a file, update its namespace, imports, qualified references, generators and metadata lookups in the same change. Start owned namespaces with `vc.`. Use one file-scoped namespace and one top-level type per C# file. Nested declarations stay with their owner. Name the file after the type, ignoring generic parameters when it is the only type of that name in its namespace. If different arities coexist, keep the non-generic name and suffix each generic filename. Use `Identity.cs` and `IdentityOfT.cs` for `Identity` and `Identity<T>`. For multiple parameters use their declared names joined by `And`, as in `QuerySpecOfTAndTResult.cs`. Re-evaluate siblings on addition or removal. Only actual partial declarations may use a descriptive suffix such as `Identity.Serialization.cs`. Keep a primary file for the type. Compiler-generated sources and pure top-level executable statements are exempt. Files that contain only global imports or assembly attributes declare no type. Run `pwsh -NoProfile -File tools/Test-CSharpLayout.ps1` from the repository root before submitting changes. For standalone examples below `samples/components`, use `vc.Agentic.Samples.Components` followed by the component folder.

Organize production files by the capability that owns their behavior. Place value objects and extension methods with that capability. Place business contracts and their public types in the owning component's contract project. Use `Internal` for private implementation details and `Interceptors` for interception boundaries. Interceptors consume capability contracts. Keep provider SDKs in their implementations and keep values independent of I/O. Keep a canonical representation within each owning boundary. Distinguish independently changing behaviors by name. Avoid catch-all folders named `Primitives`, `Helpers`, `Utilities`, `Providers`, `Extensions` or `Abstractions`. Test fixture groupings and compiler tooling with dedicated roles are separate from runtime layout. Update references, registration, converters, generators, tests and documentation with each move.

## Projects

```text
<VaultType>.<Capability>.Contract
<VaultType>.<Capability>.Service
<VaultType>.<Capability>.Host
<VaultType>.<Capability>.Simulator
<VaultType>.<Capability>.Emulator
Access.<Capability>.Orm.<SymbolicResource>
```

## Public interface

```text
I<Capability><VaultType>
```

Examples:

```text
IPortalManager
ITransformingEngine
IAdvantageAccess
```

## Real implementation

```text
<Capability><VaultType>
```

## Module

Always use the `Module` suffix:

```text
<Capability><VaultType>Module
<Capability><VaultType>SimulatorModule
<Capability><VaultType>EmulatorModule
```

## Engine gerund rule

Only Engine capabilities are normalized to gerunds.

Examples:

```text
Validation      -> Validating
Transformation  -> Transforming
Calculation     -> Calculating
Comparison      -> Comparing
Mapping         -> Mapping
Filtering       -> Filtering
```

Normalize obvious cases internally. Do not reject the developer's noun and make them learn the naming rule.

Ask only when multiple valid gerund forms would materially alter the capability meaning.

Manager and Access capabilities are not forced into gerund form.

## Resource contexts

Use the symbolic resource name and hide the current technology:

```text
<SymbolicResource>Context
```

Examples:

```text
FinancialContext
AdministrationContext
AccountingContext
```

Do not use `DbContext` in the context class name. The class may inherit `DbContext`, but its name represents the logical resource context.

## Constructor ordering

For Service, Simulator, and Emulator implementations:

1. `ILogger<T>` first
2. component/vault dependencies
3. framework/infrastructure dependencies

Use deterministic alphabetical ordering within a group when no semantic order is required.

## Identifier rule

Never generate underscore-prefixed identifiers.

Correct:

```csharp
protected internal readonly ILogger<T> logger;
```

Incorrect:

```csharp
private readonly ILogger<T> _logger;
```
