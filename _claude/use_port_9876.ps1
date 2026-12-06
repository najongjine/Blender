$ErrorActionPreference = 'Continue'
$log = Join-Path $PSScriptRoot 'use_port_9876.log'
Set-Content -Path $log -Value ("run " + (Get-Date -Format s)) -Encoding ASCII
function Log([string]$m) { Write-Host $m; Add-Content -Path $log -Value $m -Encoding UTF8 }
try {
  $l = New-Object System.Net.Sockets.TcpListener -ArgumentList ([System.Net.IPAddress]::Loopback), 9876
  $l.Start(); $l.Stop(); Log 'bind test 9876: OK'
} catch {
  Log ('bind test 9876 FAILED: ' + $_.Exception.Message)
  Log 'Port 9876 is still blocked. Nothing changed - keep using 29876.'
  exit 1
}
$t = Join-Path $env:LOCALAPPDATA 'Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json'
try {
  $j = Get-Content $t -Raw | ConvertFrom-Json -ErrorAction Stop
  Copy-Item $t ($t + '.bak-port9876') -Force
  $b = $j.mcpServers.blender
  if ($null -eq $b) { throw 'no blender server entry in config' }
  if ($null -eq $b.env) { $b | Add-Member -NotePropertyName env -NotePropertyValue (New-Object psobject) -Force }
  $b.env | Add-Member -NotePropertyName BLENDER_PORT -NotePropertyValue '9876' -Force
  [IO.File]::WriteAllText($t, ($j | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding($false)))
  Log 'config updated: BLENDER_PORT=9876'
} catch { Log ('ERROR updating config: ' + $_.Exception.Message); exit 1 }
Write-Host ''
Write-Host '==== In Blender: set Port back to 9876 then click Connect to MCP server ===='
Read-Host 'Press ENTER to restart Claude now' | Out-Null
$procs = @(Get-Process -Name claude -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path -like '*WindowsApps*' })
Log ("claude desktop processes found: " + $procs.Count)
if ($procs.Count -gt 0) {
  $procs | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 4
  $app = Get-StartApps | Where-Object { $_.Name -eq 'Claude' } | Select-Object -First 1
  if ($app) { Start-Process ('shell:AppsFolder\' + $app.AppID); Log ("claude restarted: " + $app.AppID) }
  else { Log 'Claude closed but not restarted automatically - start it yourself.' }
} else { Log 'Claude desktop process not found - restart Claude yourself.' }
Log 'done'
