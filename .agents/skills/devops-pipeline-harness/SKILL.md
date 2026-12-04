---
name: "devops-pipeline-harness"
description: "Verify the CI/CD harnesses and pipeline rules when the developer layer is devops."
metadata:
  metadata-version: "1.0.0"
  title: "DevOps Pipeline Harness"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-04"
  collection: "optional"
---

# DevOps Pipeline Harness

Use under a DevOps Developer assignment for the approved pipeline paths. The table gives Azure DevOps examples. Use the adopted provider, artifact types, release approvals and target environments. Never infer release authority from a trigger.

## Harnesses To Verify

| Harness | Pass criteria |
|---|---|
| Restore and build | Solution builds with zero analyzer warnings |
| Tests | Unit, integration, and chaos suites run and publish results |
| Coverage | Coverage report published |
| PR scope check | Script from the `tooling` layer runs on every pull request |
| Security | Dependency and secret scanning run and fail the build on findings |
| Database | Verify the approved migration artifact and its digest when a database is managed |
| Artifacts | Versioned artifacts publish on tags |
| Compile stage | Build checks for security vulnerabilities, runs unit tests, then creates artifacts stored in Azure DevOps (release standard) |
| QA stage | Release deploys to the accepted QA target under the authorized release plan and integration tests run there |
| Production approval | Pre-deployment approver exists and has no write permission to the code repository |
| Merge to main | Final branch merges into `main` only after production deployment completes |
| Hot fix | Expedited path uses the same stages and approvals |
| Environments | Deployment stages use environments with approvals |
| Branch policy | `development` requires PR build and review approval; `main` updates only through the release pipeline |

## Process

1. The DevOps Developer obtains DevOps Architect approval for stages, triggers and deployment connections. Check the [Infrastructure AA accepted target and database handoff](../specialist-assignments/SKILL.md) before deployment. Return drift to the Infrastructure AA.
2. Implement the pipelines using templates in `.devops/pipelines/` to avoid duplication.
3. Validate with the Azure DevOps YAML validation API or a dry-run, and confirm a run succeeds.

## Rules

- Use approved tooling for pipeline bindings. The Infrastructure Developer provisions managed environments under the Infrastructure AA plan.
- Use the approved provisioning handoff for connection references. Secrets never appear in files, logs, commits, or work items. Prefer workload identity federation and managed identity over stored secrets.
- Pin task and template versions.
- Keep production deployment behind an approval gate.
