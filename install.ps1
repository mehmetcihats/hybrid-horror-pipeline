# Install Hybrid Horror Pipeline as a Global Antigravity Plugin (persists across Gemini accounts on this PC)
$ErrorActionPreference = "Stop"
$srcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$destDir = Join-Path $env:USERPROFILE ".gemini\config\plugins\hybrid-horror-pipeline"

New-Item -ItemType Directory -Force -Path $destDir | Out-Null
Copy-Item -Path (Join-Path $srcDir "plugin.json") -Destination $destDir -Force
Copy-Item -Path (Join-Path $srcDir "README.md") -Destination $destDir -Force
Copy-Item -Path (Join-Path $srcDir "skills") -Destination $destDir -Recurse -Force

Write-Output "Installed Antigravity plugin to: $destDir"
Write-Output "Skill 'hybrid-horror-pipeline' is now active globally across all workspaces & accounts on this machine!"
