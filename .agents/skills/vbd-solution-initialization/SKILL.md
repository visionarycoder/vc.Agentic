---
name: "vbd-solution-initialization"
description: "Initialize or reconcile a .NET application suite's .slnx, documentation project and VBD folders using the approved suite layout."
metadata:
  metadata-version: "1.0.0"
  title: "VBD solution initialization"
  document-type: "skill"
  repository: "vc.Agentic"
  language: "Standard Technical English"
  updated: "2027-01-01"
  collection: "vbd"
---

# VBD solution initialization

For Governance 2.13.0 and later use [project initialization](../project-initialization/SKILL.md) to resolve startup authority before scaffolding. Route governed Markdown through the Scribe.

Follow the adopted [solution organization standard](https://github.com/visionarycoder/vc.Governance/blob/44d0325ed9ba54463f1525462bc7ad770a19d875/docs/implementation-standards/architecture/solution-and-project-organization.md). Confirm the PM assignment, SA layout, EA framework and target repository. Use the designated solution writer and check the expected revision before running. Stop for unapproved layout conflicts or a different existing solution name.

Run [Initialize-Solution.ps1](scripts/Initialize-Solution.ps1) from this skill directory with PowerShell 7. The framework below is illustrative.

```powershell
./scripts/Initialize-Solution.ps1 -SuiteName Example -RootPath <suite-root> -TargetFramework net11.0
dotnet sln <suite-root>\Example.slnx list
```

The [solution template](assets/solution-template.slnx) defines the paths. Supply the framework for a missing [documentation project](assets/docs.csproj.template). Existing projects retain their settings. Rerun after adding projects to remove empty placeholders where direct content or additional directories now exist. Standard subfolders alone retain their parent's placeholder.

## Add a .NET client

Keep the template technology-neutral. For a new client under the revised convention, create `src/client/<client-type>/<technology>/Client.<ClientType>.<Technology>.csproj`. Use lowercase directories and mirror both levels in the solution. For example, add `src/client/desktop/maui/Client.Desktop.Maui.csproj` under `/src/client/desktop/maui/`. Set the product executable name independently through `AssemblyName`. Check the root namespace, references, host registration, launch instructions and built executable.

After registering the project, run this read-only check with the project path relative to the suite root. Check each new or migrated client. Preserve existing approved layouts until migration is authorized.

```powershell
./scripts/Initialize-Solution.ps1 -SuiteName Example -RootPath <suite-root> -CheckClientProject src/client/desktop/maui/Client.Desktop.Maui.csproj
```

## Verify the solution

Check that every referenced path exists, existing projects remain and a second run produces no diff. Return the resulting revision to the PM. Route Markdown changes through the Scribe. Use [component construction](../vbd-component-construction/SKILL.md) for approved component projects.
