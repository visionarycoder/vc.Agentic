#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9._-]*$')][string]$SuiteName,
    [Parameter(Mandatory)][string]$RootPath,
    [ValidatePattern('^net\d+\.\d+$')][string]$TargetFramework,
    [ValidateNotNullOrEmpty()][string]$CheckClientProject
)
$ErrorActionPreference = 'Stop'
$root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($RootPath)
$path = Join-Path $root "$SuiteName.slnx"
$docs = Join-Path $root 'docs/docs.csproj'
$assets = Join-Path $PSScriptRoot '../assets'
[xml]$template = Get-Content -Raw -LiteralPath "$assets/solution-template.slnx"
$solution = [xml]'<Solution />'
if ([IO.File]::Exists($path)) {
    $solution.Load($path)
    if ($solution.DocumentElement.Name -cne 'Solution') { throw "Invalid solution: $path" }
}
if ($PSBoundParameters.ContainsKey('CheckClientProject')) {
    # Validate only the requested client before any reconciliation writes.
    $project = $CheckClientProject.Replace('\', '/')
    if ($project -cnotmatch '^src/client/([a-z][a-z0-9]*)/([a-z][a-z0-9]*)/Client\.([A-Z][A-Za-z0-9]*)\.([A-Z][A-Za-z0-9]*)\.csproj$' -or
        $Matches[1] -ne $Matches[3] -or $Matches[2] -ne $Matches[4]) {
        throw "Expected src/client/<type>/<technology>/Client.<Type>.<Technology>.csproj. Found $project"
    }
    $expected = "/src/client/$($Matches[1])/$($Matches[2])/"
    if (![IO.File]::Exists((Join-Path $root $project))) { throw "Missing client project: $project" }
    $entries = $solution.SelectNodes("//Project[translate(@Path,'\','/')='$project']")
    if ($entries.Count -ne 1 -or $entries[0].ParentNode.GetAttribute('Name') -cne $expected) {
        throw "Register $project exactly once in solution folder $expected"
    }
    return $project
}
if (![IO.File]::Exists($docs) -and !$TargetFramework) {
    throw 'Supply the EA-approved -TargetFramework to create docs/docs.csproj.'
}
$defaultDirs = $template.SelectNodes('/Solution/Folder') | ForEach-Object { $_.GetAttribute('Name').Trim('/') }
$changed = $false
$remove = @()
foreach ($item in $template.SelectNodes('/Solution/Folder')) {
    $name = $item.GetAttribute('Name')
    $relative = $name.Trim('/')
    $dir = Join-Path $root $relative
    [void][IO.Directory]::CreateDirectory($dir)
    $folder = $solution.SelectSingleNode("/Solution/Folder[@Name='$name']")
    if (!$folder) {
        $folder = $solution.DocumentElement.AppendChild($solution.ImportNode($item, $false))
        $changed = $true
    }
    if ($item.Project) {
        if (![IO.File]::Exists($docs)) {
            $project = Get-Content -LiteralPath "$assets/docs.csproj.template" -Raw
            [IO.File]::WriteAllText($docs, $project.Replace('__TargetFramework__', $TargetFramework))
        }
        if (!$solution.SelectSingleNode("//Project[translate(@Path,'\','/')='docs/docs.csproj']")) {
            [void]$folder.AppendChild($solution.ImportNode($item.Project, $true))
            $changed = $true
        }
        continue
    }
    if (!$item.File) { continue }
    $marker = Join-Path $dir '.gitkeep'
    if ($relative -eq 'src/client/desktop') {
        foreach ($obsolete in $folder.SelectNodes("File[translate(@Path,'\','/')='src/$relative/.gitkeep']")) {
            [void]$folder.RemoveChild($obsolete)
            $changed = $true
        }
    }
    $entry = $folder.SelectSingleNode("File[translate(@Path,'\','/')='$relative/.gitkeep']")
    $content = Get-ChildItem -LiteralPath $dir -Force | Where-Object { $_.Name -ne '.gitkeep' -and (!$_.PSIsContainer -or "$relative/$($_.Name)" -notin $defaultDirs) }
    if ($content) {
        if ([IO.File]::Exists($marker) -and (Get-Item -Force -LiteralPath $marker).Length -ne 0) { continue }
        if ($entry) {
            [void]$folder.RemoveChild($entry)
            $changed = $true
        }
        if ([IO.File]::Exists($marker)) { $remove += $marker }
    } else {
        if (![IO.File]::Exists($marker)) { [IO.File]::Create($marker).Dispose() }
        if (!$entry) {
            [void]$folder.AppendChild($solution.ImportNode($item.File, $true))
            $changed = $true
        }
    }
}
if ($changed) {
    $temp = "$path.$([guid]::NewGuid()).tmp"
    try {
        $solution.Save($temp)
        [IO.File]::Move($temp, $path, $true)
    } finally {
        [IO.File]::Delete($temp)
    }
}
foreach ($marker in $remove) { [IO.File]::Delete($marker) }
$path
