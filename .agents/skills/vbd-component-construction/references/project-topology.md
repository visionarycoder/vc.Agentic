---
title: Project Topology
doc_type: reference
status: active
last_updated: 2027-01-01
---
# Project Topology

## Client placement

For new .NET clients, follow the adopted [client layout and registration check](../../vbd-solution-initialization/SKILL.md#add-a-net-client). Keep the client type and technology in separate directories. Use the approved product name for the executable.

## Illustrative physical layout

Use the accepted component design and repository conventions. This example does
not mandate project counts, hosting technology or a solution format.

```text
src/component/
  <access|engine|manager>/
    <Capability>/
      README.md
      <VaultType>.<Capability>.Contract/
      <VaultType>.<Capability>.Service/
      <VaultType>.<Capability>.Simulator/            # optional
      <VaultType>.<Capability>.Emulator/             # optional
      <VaultType>.<Capability>.Orm.<Resource>/       # Access only

src/hosting/<VaultType>.<Capability>.Host/          # optional

tests/unit/component/
  <access|engine|manager>/
    <Capability>/
      <VaultType>.<Capability>.Service.UnitTests/
tests/integration/
  <access|engine|manager>/
    <Capability>/
      <VaultType>.<Capability>.Service.IntegrationTests/
      <VaultType>.<Capability>.Orm.<Resource>.IntegrationTests/  # Access ORM only
```

## Project kinds

| Project | Kind |
|---|---|
| Contract | Class library |
| Service | Class library |
| ORM | Class library |
| Host | Worker Service by default |
| Simulator | Console app |
| Emulator | Console app |
| UnitTests | Repository-selected test project |
| IntegrationTests | Repository-selected test project |

## Required projects

Create or reuse only projects in the approved assignment. Reserve test project creation and changes for the independently assigned Test Developer.
The following are illustrative names:

```text
<VaultType>.<Capability>.Contract
<VaultType>.<Capability>.Service
<VaultType>.<Capability>.Service.UnitTests
<VaultType>.<Capability>.Service.IntegrationTests
```

## Solution

Use the repository's accepted solution format; use `.slnx` when selected there.

Mirror the physical paths above in solution folders. For a new suite use [VBD solution initialization](../../vbd-solution-initialization/SKILL.md). Coordinate edits through the assigned solution writer.

Add every generated or reused project if it is missing from the selected `.slnx`.

Do not create duplicate solution entries or duplicate project references on rerun.
