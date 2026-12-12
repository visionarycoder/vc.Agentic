---
name: "vbd-solution-initialization"
description: "Initialize or reconcile a .NET application suite's .slnx, documentation project and VBD folders using the approved suite layout."
metadata:
  metadata-version: "1.0.0"
  title: "VBD solution initialization"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2026-12-12"
  collection: "vbd"
---

# VBD solution initialization

For Governance 2.13.0 and later use [project initialization](../project-initialization/SKILL.md) to resolve startup authority before scaffolding. Route governed Markdown through the Scribe.

Follow the adopted [solution organization standard](https://github.com/visionarycoder/vc.Governance/blob/59431e868ee9967fd72adbeab0d11f8a65637525/docs/implementation-standards/architecture/solution-and-project-organization.md). Confirm the PM assignment, SA layout, EA framework and target repository. Use the designated solution writer and check the expected revision before running. Stop for unapproved layout conflicts or a different existing solution name.

Run [Initialize-Solution.ps1](scripts/Initialize-Solution.ps1) from this skill directory with PowerShell 7. The framework below is illustrative.

```powershell
./scripts/Initialize-Solution.ps1 -SuiteName Example -RootPath <suite-root> -TargetFramework net11.0
dotnet sln <suite-root>\Example\Example.slnx list
```

The [solution template](assets/solution-template.slnx) defines the paths. Supply the framework for a missing [documentation project](assets/docs.csproj.template). Existing projects retain their settings. Rerun after adding projects to remove empty placeholders where direct content or additional directories now exist. Standard subfolders alone retain their parent's placeholder.

Check that every referenced path exists, existing projects remain and a second run produces no diff. Return the resulting revision to the PM. Route Markdown changes through the Scribe. Use [component construction](../vbd-component-construction/SKILL.md) for approved component projects.
