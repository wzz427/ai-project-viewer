# Publish a new version to the experience channel (SPEC-INFRA-001).
# Usage:  powershell -File scripts\publish-experience.ps1 -Note "what changed"
#         powershell -File scripts\publish-experience.ps1 -CheckOnly
#           (source gate only: no build, no staging; exit 0 = a publish would
#            be allowed right now, non-zero = it would be refused, and why)
# Effect: builds the isolated experience exe and drops it + update.json
#         into %LOCALAPPDATA%\AIProjectViewer\updates\. The owner's client
#         lights up its Update button; nothing is disturbed until he clicks.
# Before publishing: COMMIT everything that goes into the build (source
#         tree + version bump); the source gate below refuses otherwise.
#         Ledgers may follow after the publish.

param(
    [string]$Note,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not $Note -and -not $CheckOnly) { throw "missing -Note (one line on what changed)" }

# Version tag comes from tauri.conf.json — bump it there before publishing
# (owner 2026-10-09 scheme: one requirement owns a 0.x0 decade, e.g. all
# builds of the PDF requirement are 0.4x; the next requirement starts at
# 0.50; 1.0.0 when everything is done).
$conf = Get-Content (Join-Path $root "src-tauri\tauri.conf.json") -Raw | ConvertFrom-Json
$version = $conf.version
if (-not $version) { throw "no version in tauri.conf.json" }

# Source gate (owner 2026-12-05): everything that goes into the build must
# be COMMITTED before a publish. 0.7.18 was published from a working tree
# whose scrollbar fix never reached git - that day's commit held only docs,
# the version bump and this script - so the fix was lost and the scrollbar
# came back two months later (lessons L54). The build reads the working
# tree, so that is what is checked: modified, staged and new files alike,
# build inputs only - docs are not checked, the ledgers record a publish
# after it happened. A new build-input location goes into this list.
$buildInputs = @("src", "src-tauri", "public", "index.html", "package.json",
    "pnpm-lock.yaml", "vite.config.ts", "svelte.config.js", "tsconfig.json")
$uncommitted = @(git -C $root status --porcelain -- $buildInputs)
if ($LASTEXITCODE -ne 0) { throw "git status failed (exit $LASTEXITCODE)" }
if ($uncommitted.Count -gt 0) {
    # Seen 2026-12-05: git also lists a file whose only difference is its
    # size (line endings rewritten by a tool) while `git diff <file>` comes
    # out empty. `git add <file>` clears that: it refreshes git's cache and
    # stages nothing.
    throw ("uncommitted changes in build inputs - commit or revert them first, " +
        "what is published must exist in git:`n" + ($uncommitted -join "`n") +
        "`n(a listed file with an empty 'git diff' differs in line endings only: " +
        "'git add' it, that stages nothing)")
}
$head = git -C $root rev-parse --short HEAD
if ($CheckOnly) {
    Write-Host "source gate: clean at commit $head (check only: not building, not publishing)."
    return
}
Write-Host "source gate: clean, building from commit $head"

# Owner isolation (2026-10-10 lesson): the experience build MUST NOT land
# in target\release — that file is the dev/e2e binary. An exp-identifier
# exe there single-instance hands off to the owner's RUNNING client (the
# test instance dies in ~100ms), or worse: e2e silently tests the wrong
# channel. A separate cargo target dir keeps both trees honest.
$env:CARGO_TARGET_DIR = Join-Path $root "src-tauri\target-exp"
Push-Location $root
pnpm tauri build --config src-tauri/experience.conf.json --no-bundle
if ($LASTEXITCODE -ne 0) { throw "tauri build failed" }
Pop-Location
Remove-Item Env:CARGO_TARGET_DIR -ErrorAction SilentlyContinue

$updates = Join-Path $env:LOCALAPPDATA "AIProjectViewer\updates"
New-Item -ItemType Directory -Force -Path $updates | Out-Null

# Same-version republish guard (2026-10-12 incident: a publish ran without
# bumping the version, staging a mislabeled build — the owner's client then
# read "up to date" against a fix it never got). The staged note carries the
# last published version; refuse to publish the same version again.
$stagedJson = Join-Path $updates "update.json"
$stagedV = $null
if (Test-Path $stagedJson) {
    try {
        $staged = Get-Content $stagedJson -Raw | ConvertFrom-Json
        if ($staged.note -match '^\[(?<v>[0-9.]+) ') { $stagedV = $Matches.v }
    } catch {
        Write-Host "staged note unreadable, publishing $version"
    }
}
if ($stagedV -eq $version) {
    throw "version $version was already published - bump the version in src-tauri/tauri.conf.json (and package.json / Cargo.toml) before publishing."
}
if ($stagedV) { Write-Host "staged version: $stagedV -> publishing $version" }

$expExe = Join-Path $root "src-tauri\target-exp\release\ai-project-viewer.exe"
if (-not (Test-Path $expExe)) { throw "experience exe not found at $expExe" }
# Atomic staging (spec-019 D3): the client now WATCHES this folder and may
# light its Update button (or answer a click) the instant files change.
# Copying straight to the final name would expose a half-written exe for
# the seconds the copy takes — write a temp name, then rename over. A
# mid-rename gap hits the client's exists-gate and reads as "nothing
# staged", never as a partial file. Order: exe first, note last (note =
# "publish complete" marker).
# Retry the rename: the client's md5 stream briefly holds the target open
# WITHOUT FILE_SHARE_DELETE, so a rename landing in that window is denied
# (caught live by the spec-019 suite). The read lasts milliseconds.
function Move-Atomic([string]$from, [string]$to) {
    for ($i = 0; $i -lt 20; $i++) {
        try { Move-Item $from $to -Force; return }
        catch { Start-Sleep -Milliseconds 250 }
    }
    throw "rename kept being denied: $from -> $to (target locked >5s)"
}
$stagedExe = Join-Path $updates "ai-project-viewer.exe.staging"
Copy-Item $expExe $stagedExe -Force
Move-Atomic $stagedExe (Join-Path $updates "ai-project-viewer.exe")

$stamp = Get-Date -Format "yyyy-MM-dd HH:mm"
$json = @{ note = "[$version | $stamp] $Note" } | ConvertTo-Json
# UTF-8 WITHOUT BOM: the client's JSON parser chokes on a BOM (lessons L2).
$stagedJson = Join-Path $updates "update.json.staging"
[System.IO.File]::WriteAllText($stagedJson, $json, (New-Object System.Text.UTF8Encoding($false)))
Move-Atomic $stagedJson (Join-Path $updates "update.json")
Write-Host "PUBLISHED. Running clients light up on their own now (spec-019)."
