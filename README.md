# Dynamic OMR Evaluation System

Windows desktop OMR generation/evaluation system (Electron + React + TypeScript + Python FastAPI).

## Current Scope

Implemented foundation through Phase 6 plus UI workflow pages:
- Electron desktop shell with secure preload bridge and local backend lifecycle
- FastAPI backend (localhost-only) with app-token + session auth, RBAC, audit logs
- Exam/student/template/generation/scan/evaluation/backup APIs
- React UI: Dashboard, Examinations, Students, Templates, Generate OMR, Answer Keys, Scan Management, OMR Evaluation, Manual Verification, Results, Reports, Users, Backup & Restore, Settings
- OMR PDF generation, scan preprocessing/alignment/QR + bubble detection, scoring, analytics, exports, backup/restore

## Dev Prerequisites
- Node.js 20+
- Python 3.11+ (project currently uses Python 3.14 venv on this machine)
- Windows 10/11

## Setup
```powershell
npm install
py -3.14 -m venv python-engine\.venv
python-engine\.venv\Scripts\python.exe -m pip install -r python-engine\requirements.txt
Copy-Item .env.example .env
```

## Run (development)
```powershell
npm run dev
```
This starts the Vite renderer and Electron. Electron starts the local FastAPI backend.

Optional backend-only run:
```powershell
npm run dev:backend
```

## Build / Package
```powershell
npm run lint
npm run build
npm run dist   # builds renderer/electron, bundles Python engine via PyInstaller, then electron-builder
```

## Tests
```powershell
cd python-engine
..\\python-engine\.venv\Scripts\python.exe -m pytest -q
```

## Data Directory
Default runtime data directory:
`%LOCALAPPDATA%\\OMREvaluation\\`

Contains database, exams, backups, logs, temp, config.

## Notes
- Backend binds to `127.0.0.1` and requires internal app token + user session token.
- Dev bootstrap admin is created only when no admin exists: `admin` / `admin123` (development only).
- Full installer/desktop smoke should be run on a Windows machine with packaging dependencies.
