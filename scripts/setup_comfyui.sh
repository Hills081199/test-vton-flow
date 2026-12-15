#!/usr/bin/env bash
# Installs ComfyUI + the FASHN custom node next to this repo (default ../ComfyUI) and links ComfyUI-VON.
# Works on macOS (Apple Silicon, MPS) and Linux (NVIDIA). Read it before running.
# Model weights: FASHN + DWPose download themselves on first run (~2 GB); Qwen etc. see docs/06-models-and-licenses.md.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="${1:-$ROOT/../ComfyUI}"

PY="${PYTHON:-}"
if [ -z "$PY" ]; then
  for c in python3.12 python3.11 python3.10; do command -v "$c" >/dev/null 2>&1 && PY="$c" && break; done
fi
[ -n "$PY" ] || { echo "Need Python >= 3.10 (set PYTHON=/path/to/python3.x)"; exit 1; }

[ -d "$TARGET" ] || git clone --depth 1 https://github.com/comfyanonymous/ComfyUI.git "$TARGET"
cd "$TARGET"
[ -d .venv ] || "$PY" -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
# Default PyPI wheels: MPS on macOS, CUDA on Linux. Pick another CUDA build manually if your driver needs it.
pip install torch torchvision torchaudio
pip install -r requirements.txt
pip install -r "$ROOT/requirements.txt"      # VON core deps (rtmlib, onnxruntime, ...)

mkdir -p custom_nodes && cd custom_nodes
NODE=ComfyUI-FASHN-VTON
[ -d "$NODE" ] || git clone --depth 1 https://github.com/drphero/ComfyUI-FASHN-VTON.git
if [ "$(uname -s)" = "Darwin" ]; then
  # The node asks for onnxruntime-gpu (no macOS wheel): use CPU onnxruntime instead.
  grep -v "onnxruntime-gpu" "$NODE/requirements.txt" > /tmp/von_fashn_req.txt
  echo "onnxruntime" >> /tmp/von_fashn_req.txt
  pip install -r /tmp/von_fashn_req.txt
  # MPS has no float64: patch the rope table (see scripts/patches/fashn_mps_rope.patch). Idempotent.
  if git -C "$NODE" apply --check "$ROOT/scripts/patches/fashn_mps_rope.patch" 2>/dev/null; then
    git -C "$NODE" apply "$ROOT/scripts/patches/fashn_mps_rope.patch" && echo "applied MPS patch to $NODE"
  else
    echo "MPS patch already applied or not applicable (check git -C $NODE diff)"
  fi
else
  pip install -r "$NODE/requirements.txt"
fi
[ -e ComfyUI-VON ] || ln -s "$ROOT/comfyui_nodes/ComfyUI-VON" ComfyUI-VON

echo "Done. Start with (localhost only):"
echo "  cd $TARGET && source .venv/bin/activate && python main.py --listen 127.0.0.1 --port 8188"
