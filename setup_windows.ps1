$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
Set-Location $Root

function Invoke-Python {
    & $Python @args
    if ($LASTEXITCODE -ne 0) {
        throw "Python command failed: $args"
    }
}

# Require official CPython 3.12 x64
py -3.12 -c "import sys; print(sys.version)"
if ($LASTEXITCODE -ne 0) {
    throw "Python 3.12 x64 is required. Install it from python.org."
}

# Avoid conflicting Conda/MSYS2 DLLs
$env:PATH = (($env:PATH -split ';' | Where-Object {
    $_ -notmatch 'anaconda3|\bminiconda\b|msys64|mingw'
}) -join ';')

# Create isolated environment
if (!(Test-Path ".venv-tauri\Scripts\python.exe")) {
    py -3.12 -m venv .venv-tauri
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create .venv-tauri"
    }
}

$Python = Join-Path $Root ".venv-tauri\Scripts\python.exe"

Invoke-Python -m pip install --upgrade pip

# Backend dependencies
Invoke-Python -m pip install -r requirements-backend.txt

# Always install CPU-only PyTorch.
# No CUDA toolkit or NVIDIA GPU is required.
Write-Host "Installing CPU-only PyTorch..." -ForegroundColor Cyan

Invoke-Python -m pip install --force-reinstall torch==2.9.0 torchvision==0.24.0 --index-url https://download.pytorch.org/whl/cpu

# Verify CPU-only runtime
Invoke-Python -c "import torch; print('PyTorch:', torch.__version__); print('CUDA build:', torch.version.cuda); print('GPU available:', torch.cuda.is_available()); assert torch.version.cuda is None, 'Expected CPU-only PyTorch'"

Invoke-Python -m pip check

Write-Host "Nocturne Python dependencies are ready (CPU-only)." -ForegroundColor Green
Write-Host "Next: install Node.js 20+ and Rust MSVC, then run .\run_nocturne.ps1"