$ErrorActionPreference = 'Continue'
$log = Join-Path $PSScriptRoot 'connect_blender_mcp.log'
Set-Content -Path $log -Value ("run " + (Get-Date -Format s)) -Encoding ASCII
function Log([string]$m) { Write-Host $m; Add-Content -Path $log -Value $m -Encoding UTF8 }

# 1) find uvx
$uvx = $null
$c = Get-Command uvx.exe -ErrorAction SilentlyContinue
if ($c) { $uvx = $c.Source }
if (-not $uvx) {
  $p = Join-Path $env:USERPROFILE '.local\bin\uvx.exe'
  if (Test-Path $p) { $uvx = $p }
}
if ($uvx) {
  $server = [pscustomobject]@{ command = $uvx; args = @('mcp-for-blender') }
  Log "uvx found: $uvx"
} else {
  $server = [pscustomobject]@{ command = 'cmd'; args = @('/c', 'uvx', 'mcp-for-blender') }
  Log 'WARNING: uvx.exe not found on PATH or in .local\bin'
}

# 2) add the blender server to every config file Claude may read
$pkg = Join-Path $env:LOCALAPPDATA 'Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude'
$targets = @(
  (Join-Path $pkg 'claude_desktop_config.json'),
  (Join-Path $env:APPDATA 'Claude\claude_desktop_config.json')
)
foreach ($t in $targets) {
  try {
    $dir = Split-Path $t
    if (-not (Test-Path $dir)) { Log "SKIP, folder does not exist: $dir"; continue }
    $j = $null
    if (Test-Path $t) {
      Copy-Item $t ($t + '.bak-blender') -Force
      $raw = Get-Content $t -Raw
      if ($raw -and $raw.Trim()) { $j = $raw | ConvertFrom-Json -ErrorAction Stop }
      Log "config exists: $t"
    } else {
      Log "config missing, creating: $t"
    }
    if ($null -eq $j) { $j = New-Object psobject }
    if ($null -eq $j.mcpServers) {
      $j | Add-Member -NotePropertyName mcpServers -NotePropertyValue (New-Object psobject) -Force
    }
    $before = @($j.mcpServers.PSObject.Properties | ForEach-Object { $_.Name }) -join ','
    Log "  servers before: [$before]"
    $j.mcpServers | Add-Member -NotePropertyName blender -NotePropertyValue $server -Force
    $json = $j | ConvertTo-Json -Depth 30
    [IO.File]::WriteAllText($t, $json, (New-Object Text.UTF8Encoding($false)))
    $after = @($j.mcpServers.PSObject.Properties | ForEach-Object { $_.Name }) -join ','
    Log "  servers after:  [$after]"
    Log "  OK written"
  } catch {
    Log ("  ERROR on " + $t + " : " + $_.Exception.Message)
  }
}

# 3) restart Claude desktop
Write-Host ''
Read-Host 'Press ENTER to restart Claude now (this window stays open)' | Out-Null
$procs = @(Get-Process -Name claude -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path -like '*WindowsApps*' })
Log ("claude desktop processes found: " + $procs.Count)
if ($procs.Count -gt 0) {
  $procs | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 4
  $app = Get-StartApps | Where-Object { $_.Name -eq 'Claude' } | Select-Object -First 1
  if ($app) {
    Start-Process ('shell:AppsFolder\' + $app.AppID)
    Log ("claude restarted: " + $app.AppID)
  } else {
    Log 'Claude was closed but could not be started automatically - start Claude yourself.'
  }
} else {
  Log 'Could not find the Claude desktop process - quit Claude from the tray icon and start it again yourself.'
}
Log 'done'
