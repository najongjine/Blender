$ErrorActionPreference = 'Continue'
$log = Join-Path $PSScriptRoot 'setup_claude_code.log'
Set-Content -Path $log -Value ("run " + (Get-Date -Format s)) -Encoding ASCII
function Log([string]$m) { Write-Host $m; Add-Content -Path $log -Value $m -Encoding UTF8 }
function Run([string]$label, [scriptblock]$sb) {
  Log ("--- " + $label)
  try { & $sb 2>&1 | ForEach-Object { Log ("  " + $_) } } catch { Log ("  EXCEPTION: " + $_.Exception.Message) }
}
function Find-Claude {
  $c = Get-Command claude -ErrorAction SilentlyContinue
  if ($c) { return $c.Source }
  foreach ($p in @("$env:USERPROFILE\.local\bin\claude.exe", "$env:LOCALAPPDATA\Microsoft\WinGet\Links\claude.exe", "$env:APPDATA\npm\claude.cmd")) {
    if (Test-Path $p) { return $p }
  }
  return $null
}
$bin = "$env:USERPROFILE\.local\bin"
$env:Path = $env:Path + ";$bin;$env:LOCALAPPDATA\Microsoft\WinGet\Links"

$claude = Find-Claude
Log ("claude before: " + $claude)
if (-not $claude) {
  Run 'install via claude.ai/install.ps1' { Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression }
  $claude = Find-Claude
}
if (-not $claude) {
  Run 'install via winget' { winget install --id Anthropic.ClaudeCode -e --accept-source-agreements --accept-package-agreements }
  $claude = Find-Claude
}
Log ("claude after: " + $claude)
if (-not $claude) { Log 'ERROR: claude still not found. Stop.'; exit 1 }

$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($userPath -notlike "*$bin*") { [Environment]::SetEnvironmentVariable('Path', $userPath + ";$bin", 'User'); Log 'added .local\bin to user PATH' }

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  Run 'install git' { winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements }
} else { Log 'git present' }

$uvx = "$env:LOCALAPPDATA\Microsoft\WinGet\Links\uvx.exe"
if (-not (Test-Path $uvx)) { $uvx = (Get-Command uvx -ErrorAction SilentlyContinue).Source }
Log ("uvx: " + $uvx)

Run 'claude --version' { & $claude --version }
Run 'remove old blender entry' { & $claude mcp remove blender --scope user }
Run 'mcp add' { & $claude mcp add blender --scope user -- $uvx mcp-for-blender }
Run 'mcp list' { & $claude mcp list }
Log 'done'
Start-Process powershell -WorkingDirectory 'E:\Blender' -ArgumentList '-NoExit', '-Command', ('& "' + $claude + '"')
