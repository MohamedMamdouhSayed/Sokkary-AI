$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& .\.venv\Scripts\python.exe -m pip install --upgrade pip --no-cache-dir
& .\.venv\Scripts\python.exe -m pip install --no-cache-dir --no-compile -r requirements.txt
& .\.venv\Scripts\python.exe verify_setup.py

Write-Host "Setup complete. Run python build_index.py, then python query_cli.py <question>."
