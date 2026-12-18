# System Architecture (Phase 1 Foundation)

## Layers
- **Electron shell (`electron/`)**: window lifecycle, secure preload bridge, local backend process manager, native OS integration.
- **React renderer (`src/`)**: UI (dashboard/navigation/module placeholders), calls desktop API only.
- **Python backend (`python-engine/app/`)**: FastAPI local API, DB access, future OMR/PDF/evaluation services.

## Runtime flow
1. Electron starts, creates `%LOCALAPPDATA%\OMREvaluation\` structure.
2. Electron generates a random local API token and launches FastAPI on `127.0.0.1:8000` with `OMR_*` env vars.
3. Renderer requests health via preload (`window.omrApi.getBackendHealth()`).
4. Electron main process calls backend `/api/health` with `X-App-Token`.
5. Backend validates token (required in production mode) and returns DB/service status.

## Security (foundation)
- `contextIsolation: true`, `nodeIntegration: false`, limited preload API.
- Backend bound to localhost only.
- Token-based local API access.
- No secrets logged; backend logs stored under data dir.

## Data
- SQLite DB: `%LOCALAPPDATA%\OMREvaluation\database\omr.db`
- Alembic configured for migrations (`python-engine/alembic`).
- Runtime dirs: database/Exams/Backups/Logs/Temp/Config.

## Status
Foundation only. Business modules and OMR CV pipeline are not implemented yet.
