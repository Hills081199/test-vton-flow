# Start everything for local testing on the Windows GPU server: ComfyUI (127.0.0.1:8188) + VON test page (127.0.0.1:8765).
#   powershell -ExecutionPolicy Bypass -File scripts\start_all.ps1          # start (skips what is already running) + open browser
#   powershell -ExecutionPolicy Bypass -File scripts\start_all.ps1 -Stop    # stop both
# Layout from scripts\setup_windows_gpu.ps1: <Workspace>\ComfyUI and <Workspace>\test-vton-flow. Logs: <Workspace>\*.log
# Both servers listen on 127.0.0.1 only.
param(
  [string]$Workspace = (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)),
  [int]$ComfyPort = 8188,
  [int]$DemoPort = 8765,
  [switch]$Stop,
  [switch]$NoBrowser
)
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$Comfy = Join-Path $Workspace "ComfyUI"
$py = Join-Path $Comfy ".venv\Scripts\python.exe"

function Find-Server($pattern) {
  Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match $pattern }
}
function Test-Url($url) { try { Invoke-RestMethod $url -TimeoutSec 3 | Out-Null; return $true } catch { return $false } }
function Wait-Url($url, $seconds, $name) {
  for ($i = 0; $i -lt $seconds; $i++) { if (Test-Url $url) { return } ; Start-Sleep -Seconds 1 }
  throw "$name did not start in $seconds s. See logs in $Workspace"
}

$comfyPattern = "main\.py --listen 127\.0\.0\.1 --port $ComfyPort"
$demoPattern = "serve_demo\.py --port $DemoPort"

if ($Stop) {
  foreach ($p in @(Find-Server $demoPattern) + @(Find-Server $comfyPattern)) {
    Stop-Process -Id $p.ProcessId -Force; Write-Host "stopped pid $($p.ProcessId)"
  }
  return
}

if (-not (Test-Path $py)) { throw "ComfyUI venv not found at $py. Run scripts\setup_windows_gpu.ps1 first (or pass -Workspace)." }

if (Test-Url "http://127.0.0.1:$ComfyPort/system_stats") {
  Write-Host "ComfyUI already running on 127.0.0.1:$ComfyPort"
} else {
  Write-Host "starting ComfyUI..."
  Start-Process -FilePath $py -ArgumentList "main.py --listen 127.0.0.1 --port $ComfyPort" -WorkingDirectory $Comfy -WindowStyle Hidden `
    -RedirectStandardOutput "$Workspace\comfy.out.log" -RedirectStandardError "$Workspace\comfy.err.log" | Out-Null
  Wait-Url "http://127.0.0.1:$ComfyPort/system_stats" 180 "ComfyUI"
  Write-Host "ComfyUI is up"
}
$info = Invoke-RestMethod "http://127.0.0.1:$ComfyPort/object_info/VONGarmentComposite"
if (-not $info.VONGarmentComposite) { Write-Warning "VON Garment Composite node not loaded: check $Workspace\comfy.err.log (ComfyUI-VON junction in custom_nodes)" }

if (Test-Url "http://127.0.0.1:$DemoPort/api/profiles") {
  Write-Host "test page already running on 127.0.0.1:$DemoPort"
} else {
  Write-Host "starting test page (loads the pose model)..."
  Start-Process -FilePath $py -ArgumentList "scripts\serve_demo.py --port $DemoPort" -WorkingDirectory $Repo -WindowStyle Hidden `
    -RedirectStandardOutput "$Workspace\demo.out.log" -RedirectStandardError "$Workspace\demo.err.log" | Out-Null
  Wait-Url "http://127.0.0.1:$DemoPort/api/profiles" 120 "Test page"
}
Write-Host "ready: http://127.0.0.1:$DemoPort  (first try-on after a ComfyUI start also loads FASHN, ~15 s)"
Write-Host "stop: powershell -ExecutionPolicy Bypass -File scripts\start_all.ps1 -Stop"
if (-not $NoBrowser) { Start-Process "http://127.0.0.1:$DemoPort" }
