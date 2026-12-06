$ErrorActionPreference = 'Continue'
$log = Join-Path $PSScriptRoot 'fix_blender_port.log'
Set-Content -Path $log -Value ("run " + (Get-Date -Format s)) -Encoding ASCII
function Log([string]$m) { Write-Host $m; Add-Content -Path $log -Value $m -Encoding UTF8 }
function Test-Bind([int]$p) {
  try {
    $l = New-Object System.Net.Sockets.TcpListener -ArgumentList ([System.Net.IPAddress]::Loopback), $p
    $l.Start(); $l.Stop(); return 'OK'
  } catch { return $_.Exception.Message }
}

# 1) why is 9876 blocked?
Log '--- who holds 9876'
try {
  $c = @(Get-NetTCPConnection -LocalPort 9876 -ErrorAction SilentlyContinue)
  if ($c.Count -eq 0) { Log 'no TCP connection/listener on 9876' }
  foreach ($x in $c) {
    $pn = (Get-Process -Id $x.OwningProcess -ErrorAction SilentlyContinue).ProcessName
    Log ("  " + $x.LocalAddress + ":" + $x.LocalPort + " state=" + $x.State + " pid=" + $x.OwningProcess + " proc=" + $pn)
  }
} catch { Log ("  Get-NetTCPConnection error: " + $_.Exception.Message) }
Log '--- excluded port ranges (tcp)'
try { (netsh int ipv4 show excludedportrange protocol=tcp) | ForEach-Object { Log ("  " + $_) } } catch { Log ("  netsh error: " + $_.Exception.Message) }
Log ('--- bind test 9876: ' + (Test-Bind 9876))

# 2) pick a port that really binds
$port = $null
foreach ($p in 9877, 9878, 9879, 19876, 29876, 39876, 8765, 7654) {
  $r = Test-Bind $p
  Log ("bind test " + $p + ": " + $r)
  if ($r -eq 'OK') { $port = $p; break }
}
if (-not $port) { Log 'ERROR: no candidate port could be bound. Nothing changed.'; exit 1 }
Log ("CHOSEN PORT: " + $port)

# 3) tell the Claude-side MCP server to use that port
$t = Join-Path $env:LOCALAPPDATA 'Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json'
try {
  $j = Get-Content $t -Raw | ConvertFrom-Json -ErrorAction Stop
  Copy-Item $t ($t + '.bak-port') -Force
  $b = $j.mcpServers.blender
  if ($null -eq $b) { throw 'no blender server entry in config' }
  if ($null -eq $b.env) { $b | Add-Member -NotePropertyName env -NotePropertyValue (New-Object psobject) -Force }
  $b.env | Add-Member -NotePropertyName BLENDER_PORT -NotePropertyValue ([string]$port) -Force
  [IO.File]::WriteAllText($t, ($j | ConvertTo-Json -Depth 30), (New-Object Text.UTF8Encoding($false)))
  Log ("config updated: BLENDER_PORT=" + $port + "  command=" + $b.command)
} catch { Log ("ERROR updating config: " + $_.Exception.Message); exit 1 }

# 4) restart Claude desktop so it picks up the port
Write-Host ''
Write-Host ('==== In Blender: set Port to ' + $port + ' then click Connect to MCP server ====')
Write-Host ''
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
Write-Host ''
Write-Host ('==== In Blender: set Port to ' + $port + ' then click Connect to MCP server ====')
