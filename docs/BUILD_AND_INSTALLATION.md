# Build and Installation (Phase 1)

## Dev
1. `npm install`
2. `py -3.14 -m venv python-engine\.venv`
3. `python-engine\.venv\Scripts\python.exe -m pip install -r python-engine\requirements.txt`
4. `npm run dev`

## Build (planned/partial)
- `npm run build` builds renderer + electron TS.
- `scripts/build-python.ps1` builds backend via PyInstaller (requires deps).
- `scripts/build-electron.ps1` packages Windows installer via electron-builder.

## Runtime data
`%LOCALAPPDATA%\OMREvaluation\` (database/Exams/Backups/Logs/Temp/Config). Configurable later.
