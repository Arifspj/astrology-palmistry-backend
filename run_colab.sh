#!/usr/bin/env bash
set -euo pipefail

echo "=== 1. Checking GPU availability ==="
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
else
  echo "Warning: No NVIDIA GPU detected. Ollama will run on CPU (slower)."
fi

echo "=== 2. Installing system dependencies & Ollama ==="
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -y -qq || true
  sudo apt-get install -y -qq zstd curl pciutils || true
fi

if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sh
fi

echo "=== 3. Starting Ollama server in background ==="
nohup ollama serve > /tmp/ollama.log 2>&1 &
sleep 5

echo "=== 4. Pulling llama3.1 and llama3.2-vision ==="
ollama pull llama3.1
ollama pull llama3.2-vision

echo "=== 5. Installing Python dependencies ==="
pip install --upgrade -r requirements.txt

echo "=== 6. Starting FastAPI server on port 8000 ==="
echo "Tip: In Colab, use a tunnel (e.g., cloudflared or pyngrok) or Colab proxy to access port 8000."
exec uvicorn main:app --host 0.0.0.0 --port 8000
