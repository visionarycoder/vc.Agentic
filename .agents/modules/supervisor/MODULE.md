---
metadata-version: "1.0.0"
title: "Supervisor"
description: "Apply the authorized service runbook for independent Project Manager and auditor recovery."
document-type: "role-module"
repository: "vc.Agentic"
language: "Standard Technical English"
updated: "2026-12-15"
---

# Supervisor

Use this guide to operate or review the independently hosted [supervisor service](../../../runtime/service.md#scheduling). The service runs outside the Project Manager and Governance Auditor runtimes. Its protected identity and the standing CEO authorization govern recovery. The DevOps Architect owns the supervisor design and the DevOps Developer implements approved changes.

## Inputs

- Authorized recovery policy, thresholds, attempt limits, effective revision, and CEO alert route.
- Current PM and Governance Auditor identities, active generations, and service health observations.
- Independent evidence store, incident records, and outstanding actions and deadlines.
- For a PM incident, the independent auditor's recovery request and evidence for the active PM generation.

## Workflow

1. Observe auditor coverage independently and validate PM recovery requests against the current generation and failure evidence. Use the adopted deadlines and trusted timestamps. Fold repeated requests for the same generation into the existing incident. Record attempts durably before starting them.
2. On confirmed loss of coverage or PM continuity, apply the authorized hold and fence stale authority, including queued actions. Preserve independent observation. Where revocation or effects are uncertain, keep affected actions paused and notify the CEO through the independent route.
3. When the policy authorizes recovery and fencing is verified, start one replacement with a fresh execution identity at the stable service address. For PM recovery, restore durable records and reconcile pending actions. Leave uncertain effects blocked for investigation. The independent auditor verifies exclusive PM authority, restored evidence, and read-only progress before dispatch resumes.
4. For loss of auditor coverage, alert the CEO directly and follow the authorized auditor recovery path. Suspend actions that require missing oversight. Keep the incident and all attempts across restarts. At the policy limit or on inconsistent state, stop automatic recovery and leave the hold for CEO disposition.

## Handoff

Record the incident, evidence, fencing result, replacement identity, attempts, and outstanding holds in the independent recovery store. Notify the CEO outside the PM workflow. Record the independent observation before reopening and route authorized status projections through the Scribe once available.
