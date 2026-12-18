$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$engine = Join-Path $root "python-engine"
$venv = Join-Path $engine ".venv"
if (!(Test-Path $venv)) { py -3.14 -m venv $venv }
& "$venv\Scripts\python.exe" -m pip install --upgrade pip
& "$venv\Scripts\python.exe" -m pip install -r (Join-Path $engine "requirements.txt")
& "$venv\Scripts\python.exe" -m pip install pyinstaller
Push-Location $engine
& "$venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --name omr-engine app/main.py
Pop-Location
Write-Host "Python engine built."
