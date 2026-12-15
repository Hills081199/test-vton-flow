# VON try-on core + ComfyUI on Windows 11 + NVIDIA GPU (tested design: RTX 50-series needs CUDA >= 12.8 PyTorch).
# Run in a normal PowerShell window (RDP session is fine):
#   Set-ExecutionPolicy -Scope Process Bypass -Force
#   .\scripts\setup_windows_gpu.ps1 -RepoUrl https://github.com/<you>/test-vton-flow.git
# or, if the repo folder is already at <Workspace>\test-vton-flow, run it without -RepoUrl.
# Everything is logged to <Workspace>\setup.log - send that file back if a step fails.
# ComfyUI listens on 127.0.0.1 only. No credentials are stored by this script.
param(
  [string]$RepoUrl = "",
  [string]$Workspace = "$HOME\von",
  [string]$CudaTag = "cu128",          # PyTorch wheel index (RTX 50xx: cu128 or newer)
  [switch]$SkipTest
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $Workspace | Out-Null
Start-Transcript -Path "$Workspace\setup.log" -Append | Out-Null
function Step($m) { Write-Host "`n=== $m ===" -ForegroundColor Cyan }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") }
function Has($c) { return [bool](Get-Command $c -ErrorAction SilentlyContinue) }

Step "1. GPU / driver"
if (-not (Has nvidia-smi)) { throw "nvidia-smi not found: install the NVIDIA driver first (RTX 50-series needs driver >= 570)." }
nvidia-smi
Write-Host "RAM (GB):" ([math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)) " | free disk C: (GB):" ([math]::Round((Get-PSDrive C).Free / 1GB))

Step "2. Git + Python 3.11"
if (-not (Has git)) {
  if (-not (Has winget)) { throw "winget missing: install Git for Windows manually (https://git-scm.com/download/win), then rerun." }
  winget install -e --id Git.Git --accept-package-agreements --accept-source-agreements
  Refresh-Path
}
$py = $null
if (Has py) { try { $py = (& py -3.11 -c "import sys;print(sys.executable)" 2>$null) } catch { $py = $null } }
if (-not $py) {
  if (-not (Has winget)) { throw "winget missing: install Python 3.11 manually (https://www.python.org/downloads/), then rerun." }
  winget install -e --id Python.Python.3.11 --accept-package-agreements --accept-source-agreements
  Refresh-Path
  $py = (& py -3.11 -c "import sys;print(sys.executable)")
}
Write-Host "python: $py"

Step "3. Repo"
$Repo = "$Workspace\test-vton-flow"
if (-not (Test-Path $Repo)) {
  if (-not $RepoUrl) { throw "Repo not found at $Repo. Pass -RepoUrl <git url> or copy the folder there." }
  git clone $RepoUrl $Repo
}

Step "4. ComfyUI + venv + PyTorch ($CudaTag)"
$Comfy = "$Workspace\ComfyUI"
if (-not (Test-Path $Comfy)) { git clone --depth 1 https://github.com/comfyanonymous/ComfyUI.git $Comfy }
if (-not (Test-Path "$Comfy\.venv")) { & $py -m venv "$Comfy\.venv" }
$vpy = "$Comfy\.venv\Scripts\python.exe"
& $vpy -m pip install --upgrade pip
& $vpy -m pip install torch torchvision torchaudio --index-url "https://download.pytorch.org/whl/$CudaTag"
& $vpy -m pip install -r "$Comfy\requirements.txt"
& $vpy -m pip install -r "$Repo\requirements.txt"

Step "5. FASHN node + speed patch (D-013)"
$Nodes = "$Comfy\custom_nodes"
if (-not (Test-Path "$Nodes\ComfyUI-FASHN-VTON")) { git clone --depth 1 https://github.com/drphero/ComfyUI-FASHN-VTON.git "$Nodes\ComfyUI-FASHN-VTON" }
# DWPose on GPU: onnxruntime-gpu 1.22 is built for CUDA 12 and reuses the CUDA/cuDNN DLLs of the cu128 PyTorch
# (newer onnxruntime-gpu needs CUDA 13 DLLs). On CPU onnxruntime DWPose costs ~1.4 s per try-on.
$req = Get-Content "$Nodes\ComfyUI-FASHN-VTON\requirements.txt" | Where-Object { $_ -notmatch "^onnxruntime" }
$req += "onnxruntime-gpu==1.22.0"
Set-Content -Path "$Workspace\fashn_req.txt" -Value $req
& $vpy -m pip uninstall -y onnxruntime
& $vpy -m pip install -r "$Workspace\fashn_req.txt"
Push-Location "$Nodes\ComfyUI-FASHN-VTON"
git apply --check "$Repo\scripts\patches\fashn_gpu_speed.patch" 2>$null
if ($LASTEXITCODE -eq 0) { git apply "$Repo\scripts\patches\fashn_gpu_speed.patch"; Write-Host "applied fashn_gpu_speed.patch" }
else { Write-Host "fashn_gpu_speed.patch not applied (already applied, or node source changed: check git diff)" }
Pop-Location
if (-not (Test-Path "$Nodes\ComfyUI-VON")) {
  try { New-Item -ItemType Junction -Path "$Nodes\ComfyUI-VON" -Target "$Repo\comfyui_nodes\ComfyUI-VON" | Out-Null } catch { Write-Host "skip ComfyUI-VON junction (optional): $_" }
}

Step "6. Check PyTorch sees the GPU and has kernels for it"
& $vpy -c "import torch; print('torch', torch.__version__, 'cuda', torch.version.cuda, 'available', torch.cuda.is_available()); print(torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0)); print('arch list', torch.cuda.get_arch_list()); x=torch.randn(2048,2048,device='cuda'); print('matmul ok', float((x@x).sum()) == float((x@x).sum()))"
if ($LASTEXITCODE -ne 0) { throw "PyTorch cannot use this GPU. Try a newer index: .\scripts\setup_windows_gpu.ps1 -CudaTag cu130 (see https://pytorch.org/get-started/locally/)" }

Step "7. Start ComfyUI (127.0.0.1:8188)"
$running = $false
try { Invoke-RestMethod http://127.0.0.1:8188/system_stats | Out-Null; $running = $true } catch { }
if (-not $running) {
  Start-Process -FilePath $vpy -ArgumentList "main.py --listen 127.0.0.1 --port 8188" -WorkingDirectory $Comfy -WindowStyle Hidden `
    -RedirectStandardOutput "$Workspace\comfy.out.log" -RedirectStandardError "$Workspace\comfy.err.log"
  for ($i = 0; $i -lt 90; $i++) { Start-Sleep -Seconds 2; try { Invoke-RestMethod http://127.0.0.1:8188/system_stats | Out-Null; $running = $true; break } catch { } }
}
if (-not $running) { throw "ComfyUI did not start. See $Workspace\comfy.err.log" }
Write-Host "ComfyUI is up."

if (-not $SkipTest) {
  Step "8. Test: gate + real clothes try-on (public CC0 sample photos only)"
  Set-Location $Repo
  & $vpy -m pytest
  & $vpy scripts\fetch_samples.py
  $sw = [Diagnostics.Stopwatch]::StartNew()
  # First run also downloads FASHN weights (~2 GB) through ComfyUI: be patient.
  & $vpy scripts\run_tryon.py --person data\samples\polo_wp_cc0.jpg --top data\samples\top_hoodie_cc0.jpg --photo-type flat_lay --profile gpu_clothes | Tee-Object -FilePath "$Workspace\first_run.json"
  Write-Host ("first run seconds: " + [math]::Round($sw.Elapsed.TotalSeconds))
  Write-Host "Outputs: $Repo\runs\<run_id>\ (result.png, trace.json). Debug UI: python scripts\serve_demo.py --port 8765"
}
Step "Done"
Stop-Transcript | Out-Null
