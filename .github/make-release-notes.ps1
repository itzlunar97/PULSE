# Builds a release's notes: the matching "## [x.y.z]" section of CHANGELOG.md, then the
# download instructions from .github/release-notes.md.
#   ./.github/make-release-notes.ps1 -Tag v1.0.0 -Out notes.md
param([Parameter(Mandatory)][string]$Tag, [string]$Out = "notes.md")

$root = Split-Path -Parent $PSScriptRoot
$version = $Tag.TrimStart("v")
$changelog = Get-Content (Join-Path $root "CHANGELOG.md") -Raw -Encoding UTF8
$pattern = "(?ms)^## \[" + [regex]::Escape($version) + "\][^\r\n]*\r?\n(.*?)(?=^## \[|^\[[^\]]+\]:|\z)"
$match = [regex]::Match($changelog, $pattern)
$notes = ""
if ($match.Success) {
    $section = $match.Groups[1].Value.Trim() -replace "(?m)^### ", "#### "
    $notes = "## What's new in $version`n`n$section`n`nFull history: [CHANGELOG.md](https://github.com/itzlunar97/PULSE/blob/main/CHANGELOG.md)`n`n"
} else {
    Write-Warning "No CHANGELOG.md section for $version"
}
$notes += Get-Content (Join-Path $root ".github/release-notes.md") -Raw -Encoding UTF8
# UTF-8 without a byte-order mark (Windows PowerShell 5.1's -Encoding UTF8 adds one, which breaks the first heading)
[IO.File]::WriteAllText((Join-Path (Get-Location) $Out), $notes, (New-Object System.Text.UTF8Encoding $false))
Write-Output "Wrote $Out ($($notes.Length) characters)"
