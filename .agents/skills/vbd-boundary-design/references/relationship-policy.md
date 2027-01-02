---
title: "VBD relationship policy"
doc_type: reference
status: active
last_updated: "2027-01-02"
---

# VBD relationship policy

## Policy status

Apply the [governed matrix](../SKILL.md#team-relationship-policy). Review the actual dependency and the runtime route. Async syntax alone changes no permissions.

| Finding | Required disposition |
| --- | --- |
| Client calls Engine or Access | Reject the direct call. Route the use case through a Manager. |
| Manager calls Manager | Reject direct calls. Require the approved message bus and the receiving Manager’s public contract. |
| Engine calls Engine | Reject the lateral dependency. Move sequencing to the Manager. |
| Access calls another component | Reject calls to Client, Manager, Engine or sibling Access. Retain resource operations within Access. |
| Dependency cycle | Stop affected work and route the design to the SA. |
| Utility or shared IFX | Verify cross-cutting scope and reject any bypass of the call hierarchy. |
