$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:PATH = (($env:PATH -split ';' | Where-Object {
    $_ -notmatch 'anaconda3|\bminiconda\b|msys64|mingw'
}) -join ';')
if (!(Test-Path ".venv-tauri\Scripts\python.exe")) {
    throw "Python environment missing. Run .\setup_windows.ps1 first."
}
if (!(Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js/npm is missing. Install Node.js 20+ first."
}
if (!(Get-Command cargo -ErrorAction SilentlyContinue)) {
    throw "Rust/Cargo is missing. Install Rust stable with the MSVC toolchain first."
}
if (!(Test-Path "node_modules")) {
    npm install
    if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
}
npm run tauri dev
if ($LASTEXITCODE -ne 0) { throw "Nocturne did not start successfully. Check the terminal and nocturne-backend.log." }
