# Lists the Unreal Engines installed on this computer. Needs no Python and changes nothing.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File list_engines.ps1
#
# Prints one line for each engine folder that really holds an engine:
#   ENGINE | <version> | <folder> | <python inside the engine, or "no python">
# and always ends with one line:
#   ENGINES_FOUND <count>
# No ENGINES_FOUND line means the listing itself failed: treat the result as unknown, not as "none".

$ErrorActionPreference = 'SilentlyContinue'
$folders = @()

$launcher = Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'
if (Test-Path -LiteralPath $launcher) {
    $data = Get-Content -LiteralPath $launcher -Raw | ConvertFrom-Json
    foreach ($entry in $data.InstallationList) {
        if ($entry.AppName -match '^UE_\d' -and $entry.InstallLocation) { $folders += [string]$entry.InstallLocation }
    }
}
foreach ($key in Get-ChildItem 'HKLM:\SOFTWARE\EpicGames\Unreal Engine') {
    $folder = (Get-ItemProperty -LiteralPath $key.PSPath).InstalledDirectory
    if ($folder) { $folders += [string]$folder }
}
$builds = Get-ItemProperty -LiteralPath 'HKCU:\Software\Epic Games\Unreal Engine\Builds'
if ($builds) {
    foreach ($property in $builds.PSObject.Properties) {
        if ($property.Name -notlike 'PS*' -and $property.Value) { $folders += [string]$property.Value }
    }
}

$count = 0
$seen = @{}
foreach ($folder in $folders) {
    $folder = $folder.TrimEnd('\', '/')
    $id = $folder.ToLowerInvariant().Replace('/', '\')
    if ($seen.ContainsKey($id)) { continue }
    $seen[$id] = $true
    $versionFile = Join-Path $folder 'Engine\Build\Build.version'
    if (-not (Test-Path -LiteralPath $versionFile)) { continue }  # listed, but no longer on disk
    $build = Get-Content -LiteralPath $versionFile -Raw | ConvertFrom-Json
    if (-not $build) { continue }
    $version = '{0}.{1}.{2}' -f $build.MajorVersion, $build.MinorVersion, $build.PatchVersion
    $python = Join-Path $folder 'Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
    if (-not (Test-Path -LiteralPath $python)) { $python = 'no python' }
    Write-Output ("ENGINE | {0} | {1} | {2}" -f $version, $folder, $python)
    $count++
}
Write-Output ("ENGINES_FOUND {0}" -f $count)
