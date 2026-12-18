# Development Progress

## 2026-03-13 - Phase 1 (Foundation) - In progress

### Completed
- Inspected workspace: empty project directory (`D:\Projects\Inprocess\OMR_Evaluation`).
- Confirmed tools: Node v24.21.0, npm, Git 2.55.0.3, Python launcher `py -3.14` (Python 3.14.3). Windows `python` alias is a non-usable stub; use `py -3.14`/venv.
- Created modular project structure (electron/src/python-engine/docs/resources/scripts/tests/database).
- Added configs: `package.json`, Vite/TS/Tailwind/PostCSS, Electron TS config, `electron-builder.yml`, `.gitignore`, `README.md`.
- Implemented Electron main/preload secure bridge (`window.omrApi` only), localhost backend process manager (random `X-App-Token`), health IPC, graceful backend stop on quit.
- Implemented React shell: sidebar/header/dashboard/navigation placeholders and backend health polling.
- Implemented FastAPI backend skeleton: config, SQLite SQLAlchemy engine/session, token-protected `/api/health`, lifespan startup DB init/dir creation.
- Added Alembic base config and initial migration `0001_initial_foundation` (app_settings, users skeleton).
- Added Phase 1 docs (architecture/DB/API/testing/build/user guide).
- Installed dependencies (Node + Python venv). Adjusted Python dependency pins for Python 3.14 compatibility (original pinned pandas/pydantic-core wheels failed on 3.14).

### Files created
- Root/config: `package.json`, `vite.config.ts`, `tsconfig.json`, `tsconfig.electron.json`, `tailwind.config.js`, `postcss.config.js`, `index.html`, `electron-builder.yml`, `.gitignore`, `README.md`
- Electron: `electron/main.ts`, `electron/preload.ts`, `electron/ipc/index.ts`
- Frontend: `src/main.tsx`, `src/App.tsx`, `src/index.css`, `src/types/app.ts`, `src/services/api.ts`, `src/layouts/AppLayout.tsx`, `src/components/PagePlaceholder.tsx`, `src/pages/dashboard/DashboardPage.tsx`
- Backend: `python-engine/requirements.txt`, `python-engine/app/__init__.py`, `python-engine/app/main.py`, `python-engine/app/core/config.py`, `python-engine/app/core/security.py`, `python-engine/app/database/db.py`, `python-engine/app/api/health.py`, `python-engine/app/models/__init__.py`, `python-engine/app/models/base_models.py`, `python-engine/tests/test_health.py`
- Alembic: `python-engine/alembic.ini`, `python-engine/alembic/env.py`, `python-engine/alembic/versions/0001_initial_foundation.py`
- Scripts/docs: `scripts/build-python.ps1`, `scripts/build-electron.ps1`, `docs/*.md`

### Files modified
- `python-engine/requirements.txt` (compatibility adjustments for Python 3.14 during install verification)
- `python-engine/app/main.py` (startup -> FastAPI lifespan)
- `electron/main.ts` (TS fixes for path/process typing)
- `vite.config.ts`, `postcss.config.js`, `tailwind.config.js` (ESM/config + BOM normalization)
- Text files normalized to UTF-8 no BOM (fixed Vite/PostCSS parse failure caused by PowerShell BOM)

### Commands executed (key)
- Workspace/tool inspection: `Get-ChildItem`, `Get-Command node/npm/python/py/git`, `py -0p`
- Scaffolding: directory creation + config/source file writes
- Install: `npm install`; `py -3.14 -m venv python-engine\.venv`; venv pip upgrade; `pip install -r python-engine\requirements.txt` (initial pinned failure), then compatible installs (core + imaging/pdf/omr libs + pandas)
- Tests/build: `python -m pytest -q` (python-engine), `npm run lint`, `npm run build:renderer`, `npm run build:electron`
- Smoke: started uvicorn on 127.0.0.1:8000 and queried `/api/health`; token-auth smoke on port 8001 (authorized 200 / unauthorized 401)

### Tests performed / results
- `pytest -q` (python-engine): PASS (`1 passed, 1 warning` after lifespan fix; warning: Starlette/httpx testclient deprecation)
- `npm run lint` (tsc noEmit frontend + electron): PASS
- `npm run build:renderer`: PASS
- `npm run build:electron`: PASS
- Backend health smoke (`uvicorn` + `Invoke-WebRequest /api/health`): PASS (`status=ok`, `database=ok`)
- Token auth smoke: PASS (`X-App-Token` valid => 200, missing => 401)

### Known issues / risks
- Electron GUI end-to-end launch not smoke-tested in this session (builds and backend contract verified; GUI window launch not executed).
- Python packages installed are Python 3.14-compatible newer versions than the original pins; `requirements.txt` was updated accordingly but should be reviewed/locked after full feature validation.
- FastAPI testclient deprecation warning remains (non-blocking).
- Auth/RBAC flows, business modules, OMR pipeline, backup/restore, packaging runtime validation are not implemented yet (planned phases).

### Next recommended task
- Run an end-to-end Electron dev smoke (start app, confirm backend auto-start + dashboard health shows OK, confirm clean shutdown) and fix any runtime issues; then begin Phase 2 foundation (DB models/migrations for exams/students/users RBAC + auth endpoints).
## 2026-03-13 - Phase 2 (Database & core management) - Started

### Completed (backend foundation slice)
- Extended SQLAlchemy models: `users` (full_name/role/active), `exams` (soft delete), `students`, `exam_registrations` (unique exam+student), `audit_logs`, `app_settings`.
- Added startup schema bootstrap: `create_all` + lightweight SQLite `users.full_name` patch for existing Phase 1 DB; default admin bootstrap (`admin` / `admin123`) only when no admin exists (dev bootstrap).
- Added security foundation: bcrypt password hashing (passlib), in-memory session tokens, app-token check retained for desktop bridge, `get_current_user`, role guard dependency.
- Added API routers/schemas:
  - Auth: `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `GET/POST /api/auth/users` (admin)
  - Exams: list/create/get/update/soft-delete (`/api/exams`)
  - Students: list/create/update/delete, XLSX export (`/api/students/export.xlsx`), XLSX import with validation/duplicate reporting (`/api/students/import`), exam registration (`/api/students/{exam_id}/register/{student_id}`)
- Added tests for health/auth/exam/student create-list flows.

### Files created
- `python-engine/app/api/auth.py`, `python-engine/app/api/exams.py`, `python-engine/app/api/students.py`
- `python-engine/app/schemas/auth.py`, `python-engine/app/schemas/exam.py`, `python-engine/app/schemas/student.py`
- `python-engine/tests/test_api_phase2.py`

### Files modified
- `python-engine/app/models/base_models.py`, `python-engine/app/models/__init__.py` (model exports already present)
- `python-engine/app/core/security.py`
- `python-engine/app/main.py`
- `python-engine/tests/test_health.py` (kept), added phase2 test

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`

### Test results
- PASS: `4 passed, 1 warning` (Starlette/httpx testclient deprecation warning)

### Known issues / gaps
- Frontend Phase 2 screens not wired to new APIs yet (still placeholders).
- Session store is in-memory (resets on backend restart); acceptable for local single-process foundation, needs persistence/hardening later.
- Default admin bootstrap password is development-only and must be changed/managed via proper setup flow.
- Alembic migration for new Phase 2 tables not authored yet (currently `create_all` + small patch); needs proper migration versioning before release.
- No audit-log API/read UI, no user edit/disable endpoints, no student deactivation policy/UI, no exam registration UI.

### Next recommended task
- Add Alembic migration for Phase 2 schema and wire basic frontend auth/login + Exams/Students CRUD screens to APIs (role-aware), then test end-to-end.
## 2026-03-13 - Phase 2 (continued) - UI + migration/auth wiring

### Completed
- Added Alembic migration `0002_phase2_core` for users.full_name/exams/students/exam_registrations/audit_logs; stamped existing local DB to `0002_phase2_core` (DB already had tables from `create_all`).
- Added Electron IPC bridge method for backend requests (`backend:request`) and file picker (`dialog:open-file`) with constrained API path/method; exposed in preload.
- Added frontend API service/session token handling and login flow.
- Added functional Phase 2 screens:
  - Login page (`admin/admin123` dev bootstrap)
  - Examinations CRUD (list/create/update/delete)
  - Students CRUD + search + XLSX import (base64 bridge endpoint)
- Added backend `POST /api/students/import-base64` for Electron file-picker import flow.

### Files created
- `python-engine/alembic/versions/0002_phase2_core.py`
- `src/pages/auth/LoginPage.tsx`
- `src/pages/examinations/ExamsPage.tsx`
- `src/pages/students/StudentsPage.tsx`

### Files modified
- `electron/main.ts`, `electron/preload.ts`
- `src/types/app.ts`, `src/services/api.ts`, `src/App.tsx`, `src/layouts/AppLayout.tsx`
- `python-engine/app/api/students.py`
- `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`

### Test results
- Pytest: PASS (`4 passed, 1 warning`)
- Lint/TS: PASS
- Build (renderer + electron): PASS

### Known issues / gaps
- UI role enforcement is minimal (backend enforces roles); Users/RBAC management UI not implemented.
- Student import preview UI not implemented (imports directly and returns summary).
- No exam registration UI, no student export button in UI, no pagination.
- Session stored in localStorage + in-memory backend sessions (local-only foundation).
- Default dev admin credentials exist for bootstrap; must be replaced with secure first-run setup.

### Next recommended task
- End-to-end smoke in Electron (login, create exam, add/import student), then add Users management + student import preview and exam-student registration UI.
## 2026-03-13 - Phase 2 (continued) - runtime fixes

### Completed
- Fixed Electron login/API failure (`fetch failed`) by switching main-process backend requests to Node `http.request`.
- Added preload-error logging in Electron main for easier diagnosis.
- Added student XLSX export bridge: backend `GET /api/students/export-base64`, Electron save dialog IPC, frontend Export button.
- Confirmed dev startup issue was caused by launching renderer in browser / stale preload; Electron dev flow now waits/retries and compiles electron.

### Tests executed
- `npm run build:electron` PASS
- `npm run lint` PASS
- `python-engine pytest -q` PASS (`4 passed, 1 warning`)

### Known issues / gaps
- UI still minimal for Phase 2 (no import preview, no users management UI, no exam registration UI, no pagination).
- Backend session store in-memory; dev default admin bootstrap remains.

### Next recommended task
- Add Users management (admin), import preview/validation report UI, and exam-student registration screen; then do full Electron smoke.
## 2026-03-13 - Phase 3 (OMR Template foundation) - Started

### Completed
- Added template data models: `omr_templates`, `template_versions` (immutable version number, lock/publish status, A4 portrait config, question/option/column/bubble settings, layout_json).
- Added Alembic migration `0003_templates`; local DB stamped to `0003_templates`.
- Added template API: list/create templates, list/create versions, publish/lock version (role-protected + audit logs).
- Added Templates UI page: exam selection, create template v1, add version, publish/lock latest, version list, schematic A4 preview.
- Wired frontend API/types/routes for templates.

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q` (includes template versioning test) PASS: 5 passed, 1 warning.
- `npm run lint` PASS
- `npm run build` PASS

### Known issues / gaps
- Preview is schematic only (not print-accurate PDF geometry).
- No drag/drop designer, no registration marks/QR placement editor, no collision/overflow engine yet.
- Template version layout_json not fully specified/validated against a schema.
- No PDF generation endpoint/UI yet (Phase 4).

### Next recommended task
- Define template geometry JSON schema and implement Phase 4 PDF generation (ReportLab) using locked template version + QR sheet IDs; add print-calibration sheet.
## 2026-03-13 - Phase 4 (OMR PDF generation foundation) - Started

### Completed
- Added `generated_sheets` model + Alembic migration `0004_generated_sheets` (stamped on existing dev DB where tables already existed).
- Implemented ReportLab A4 portrait OMR sheet PDF service (`python-engine/app/services/omr_pdf.py`) with:
  - registration marks, border, header/student blocks
  - QR containing unique sheet code (UUID hex; non-sensitive)
  - bubble grid based on template version (questions/options/columns/radius)
  - calibration sheet generation path
- Added generation API (`/api/generate`): list sheets, generate sheets for registered/selected students (requires locked template version), generate calibration sheet, fetch sheet/calibration PDF as base64.
- Added Generate OMR UI page: exam/template/version selection, generate sheets, generate/save calibration PDF, list generated sheets, save generated PDF.
- Tightened template layout validation to prevent dense A4 overflow.

### Files created
- `python-engine/app/services/omr_pdf.py`
- `python-engine/app/api/generation.py`
- `python-engine/alembic/versions/0004_generated_sheets.py`
- `python-engine/tests/test_generation.py`
- `src/pages/generator/GeneratePage.tsx`

### Files modified
- `python-engine/app/models/base_models.py`, `python-engine/app/models/__init__.py`, `python-engine/app/main.py`
- `python-engine/app/api/templates.py` (layout validation)
- `src/App.tsx`, `src/services/api.ts`, `src/types/app.ts`
- `python-engine/tests/test_templates.py` (aligned with stricter layout validation)

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`

### Test results
- Pytest: PASS (`6 passed, 1 warning`)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- PDF geometry is functional but not yet calibrated/validated on physical printer+scanner (required before production).
- No combined/bulk PDF merge, no print dialog integration, no per-sheet preview in UI.
- QR encodes sheet code only (good) but no signed payload/versioning metadata beyond DB lookup.
- Generation currently targets registered students; no UI selection by class/group yet.
- No automatic print-scale warning/checklist in UI.

### Next recommended task
- Add sheet preview/download-all/combined PDF, then begin Phase 5 scan import + OpenCV preprocessing/alignment/QR detection pipeline.
## 2026-03-13 - Phase 5 (Scan/import + OMR preprocessing foundation) - Started

### Completed
- Added scan models/migration: `scan_batches`, `scan_pages` (`0005_scan_batches`, stamped on existing dev DB where needed).
- Added scan upload/process API (`/api/scans`):
  - upload PDF/JPG/PNG as base64 (Electron bridge friendly)
  - PDF pages rendered to images via PyMuPDF
  - originals stored under `%LOCALAPPDATA%/OMREvaluation/Exams/<ExamCode>/Scans/Original/<batchId>/`
  - processing stores warped output under `.../Scans/Processed/<batchId>/`
  - batch/page status tracking, QR detection result, error messages
- Added OpenCV processor foundation (`python-engine/app/omr/processor.py`): grayscale/threshold, registration-mark detection, perspective warp to A4 canvas, QR detection (zxingcpp/OpenCV fallback), blur heuristic, needs_review/failed statuses.
- Added Scan Management UI page (exam select, upload scan, process batch, batch/page tables).

### Files created
- `python-engine/app/omr/processor.py`
- `python-engine/app/api/scans.py`
- `python-engine/alembic/versions/0005_scan_batches.py`
- `python-engine/tests/test_scans.py`
- `src/pages/scanner/ScanPage.tsx`

### Files modified
- `python-engine/app/models/base_models.py`, `python-engine/app/models/__init__.py`, `python-engine/app/main.py`
- `src/App.tsx`, `src/services/api.ts`, `src/types/app.ts`
- `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`

### Test results
- Pytest: PASS (`7 passed, 2 warnings` - testclient deprecation, PyMuPDF `fitz` future warning)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- Bubble detection/classification/evaluation not implemented yet (Phase 5/6 remaining).
- QR decode depends on image quality/library availability; fallback exists but real-sheet validation needed.
- No scan preview image viewer in UI; no reprocess single page action.
- Uses PyMuPDF `fitz` import (warning) should migrate to `pymupdf` import.
- No background job queue/progress events; processing is synchronous request.

### Next recommended task
- Implement bubble mapping + answer extraction using template version geometry and generated sheet QR linkage; then answer-key/scoring/evaluation (Phase 6).
## 2026-03-13 - Phase 6 (Answer key + bubble detection + scoring) - Foundation

### Completed
- Added shared template bubble geometry (`app/services/template_geometry.py`) reused by PDF generation and detection.
- Extended OMR processor with bubble fill detection (`detect_bubbles`) using adaptive threshold + fill ratio per bubble; returns selected option/confidence/blank/multiple flags.
- Added models/migration `0006_answers_evaluation`: `answer_keys`, `answer_key_items`, `scan_page_responses`, `evaluation_results`.
- Added evaluation API (`/api/evaluation`): create/list/get answer keys, score scan page, list results; audit log entries added.
- Scan processing now detects QR first, selects template geometry (QR-linked `GeneratedSheet`/`TemplateVersion` or latest active exam template), detects bubbles, persists responses, links generated sheet status.
- Added scan page responses API (`/api/scans/pages/{id}/responses`).
- Extended Scan Management UI: create answer key from text (e.g. `A B C D`), select key, score selected page, view detected responses and evaluation results.

### Files created
- `python-engine/app/services/template_geometry.py`
- `python-engine/app/api/evaluation.py`
- `python-engine/alembic/versions/0006_answers_evaluation.py`
- `python-engine/tests/test_evaluation.py`

### Files modified
- `python-engine/app/services/omr_pdf.py`, `python-engine/app/omr/processor.py`, `python-engine/app/api/scans.py`, `python-engine/app/models/base_models.py`, `python-engine/app/main.py`
- `src/services/api.ts`, `src/pages/scanner/ScanPage.tsx`
- `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`
- `npm run build:electron`

### Test results
- Pytest: PASS (`9 passed, 2 warnings`: testclient deprecation, PyMuPDF `fitz` future warning)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- Bubble thresholds are heuristic; must be calibrated against printed+scanned sheets and per template/device.
- No manual correction UI for responses (verify/edit selected option, blank/multiple resolution, rescore).
- No per-student result/report generation (PDF/CSV/XLSX), no analytics dashboard.
- PDF generation imports `fitz` (future warning) in scan upload; should switch to `pymupdf`.
- Multi-piece logic (Q1 option A detection in unit test uses synthetic fill; real scan geometry alignment must be validated).
- No negative-marking configuration; score uses per-item marks only.

### Next recommended task
- Manual review/correction UI + API (PATCH responses, re-score), then result reporting/export and calibration workflow.
## 2026-03-13 - Phase 6 follow-up (Manual response review)

### Completed
- Added scan review API (`/api/scans`): fetch full response records (`responses-full`) and patch a response (`selected_option`/blank/multiple/confidence) with audit logging.
- Added response correction controls to Scan Management UI (per-question dropdown: A-E / MULTI / BLANK).
- Fixed/validated evaluation test setup to create a valid template version so scan processing persists responses.

### Files created
- `python-engine/app/api/scan_review.py`

### Files modified
- `python-engine/app/main.py`, `python-engine/tests/test_evaluation.py`, `src/services/api.ts`, `src/pages/scanner/ScanPage.tsx`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`
- `npm run build:electron`

### Test results
- Pytest: PASS (`9 passed, 2 warnings`)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- Manual review triggers response update but not automatic rescore; user must click Score Selected Page after corrections.
- No image preview in review UI; reviewer cannot visually verify bubble fills.
- Bubble fills/confidence are not shown beyond percentage; no per-bubble debug overlay.
- Pytest warnings (httpx/Starlette testclient, PyMuPDF `fitz`) remain.

### Next recommended task
- Results export/reporting (per-student result PDF/CSV/XLSX, summary analytics) and scanner calibration workflow; optionally auto-rescore after manual correction.
## 2026-03-13 - Phase 6 follow-up (Result reporting/export)

### Completed
- Added result export APIs:
  - `GET /api/evaluation/results/export-base64` (XLSX via openpyxl)
  - `GET /api/evaluation/results/report-base64` (PDF via ReportLab)
- Joined `EvaluationResult -> ScanPage -> GeneratedSheet -> Student` to include registration no, hall ticket, name, sheet code, score/max, counts, evaluated timestamp.
- Added UI buttons to export results as XLSX/PDF using Electron save dialog.
- Extended evaluation test to verify both export endpoints return base64 payloads.

### Files modified
- `python-engine/app/api/evaluation.py`, `python-engine/tests/test_evaluation.py`, `src/services/api.ts`, `src/pages/scanner/ScanPage.tsx`
- `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`

### Test results
- Pytest: PASS (`9 passed, 2 warnings`)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- No analytics dashboard/charts yet.
- Result XLSX/PDF uses latest evaluation per page; no per-student deduplication/multiple-page aggregation.
- Manual review correction does not auto-rescore.
- No image preview in review UI.
- `fitz` PyMuPDF future warning remains.

### Next recommended task
- Analytics dashboard + aggregate reports; calibration helper workflow; auto-rescore after manual correction.
## 2026-12-15 - Phase 6 follow-up (Auto-rescore, analytics, calibration summary)

### Completed
- Refactored scoring into `app/services/scoring.py::score_scan_page`; `/api/evaluation/score-page` now delegates to it.
- Manual response correction (`PATCH /api/scans/responses/{id}`) now automatically rescored the page using the latest evaluation answer key when one exists; response payload includes `rescore` details.
- Added analytics API (`GET /api/evaluation/analytics`) with evaluated pages, average/highest/lowest percentage, pass count, grade bands, and per-question accuracy/confidence/flags.
- Added calibration summary API (`GET /api/evaluation/calibration`) with scanned pages, pages needing review, pages without sheet code, low-confidence responses, and practical suggestions.
- Extended Scan Management UI with analytics cards, grade distribution bars, question-performance table, calibration hints, and messages showing automatic rescoring after manual correction.

### Files created
- `python-engine/app/services/scoring.py`

### Files modified
- `python-engine/app/api/evaluation.py`, `python-engine/app/api/scan_review.py`, `python-engine/tests/test_evaluation.py`
- `src/services/api.ts`, `src/pages/scanner/ScanPage.tsx`
- `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`

### Test results
- Pytest: PASS (`9 passed, 2 warnings`: Starlette/httpx testclient deprecation, PyMuPDF `fitz` future warning)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- Analytics uses the answer key from the latest result; multiple different answer keys for the same exam are not modeled as separate versions for comparison.
- Grade bands are fixed at 40/60/80; pass percentage is configurable via query parameter but not exposed in UI.
- Calibration summary is heuristic and does not adjust internal thresholds automatically.
- Manual review still lacks image preview and per-bubble debug overlay.
- No backup/restore or end-user settings yet.

### Next recommended task
- Image preview for manual verification and automatic calibration threshold tuning from a known calibration sheet, then backup/restore and packaging/runtime validation.
## 2026-12-15 - Phase 6 follow-up (Image preview + calibration tuning)

### Completed
- Added scan page preview API (`GET /api/scans/pages/{id}/image?variant=processed|original`) returning a downscaled JPEG base64 payload; UI shows processed/original preview for the selected page.
- Calibration sheets now render a known filled pattern (all option A bubbles filled) so thresholds can be derived from a scanned calibration sheet.
- Added threshold persistence in `app_settings` (`omr_thresholds`) via `app/services/calibration.py`, with default fallback values.
- Added APIs:
  - `GET /api/evaluation/calibration/thresholds`
  - `POST /api/evaluation/calibration/analyze` using a calibration scan page, expected option, and detected/provided calibration code
- Scan processing now loads persisted thresholds and passes them into bubble detection; `detect_bubbles` accepts configurable `filled_thr`/`second_thr`.
- Added Scan Management controls to calibrate from the selected page and display active thresholds.

### Files created
- `python-engine/app/services/calibration.py`
- `python-engine/app/services/layout.py`

### Files modified
- `python-engine/app/omr/processor.py`, `python-engine/app/services/omr_pdf.py`, `python-engine/app/api/scans.py`, `python-engine/app/api/evaluation.py`
- `src/services/api.ts`, `src/pages/scanner/ScanPage.tsx`, `python-engine/tests/test_evaluation.py`
- `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q`
- `npm run lint`
- `npm run build`

### Test results
- Pytest: PASS (`9 passed, 2 warnings`)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- Calibration assumes the filled pattern is option A for every question; no custom expected-pattern editor.
- Threshold derivation uses min filled vs max blank with averaging fallback; no per-template or per-scanner profiles.
- Image preview is downscaled to 1000px for payload size; no zoom/pan or overlay of detected bubbles.
- QR detection on calibration sheets can still fail, but calibration analysis accepts an explicit calibration code from generation output.
- Backup/restore, packaging runtime validation, and final installer smoke remain outstanding.

### Next recommended task
- Backup/restore APIs + UI (validated database and exam-file archives), then packaging/runtime validation and a full desktop smoke test.
## 2026-12-15 - Backup/Restore + packaging/runtime validation (in progress)

### Completed
- Added backup service (`app/services/backup.py`): SQLite-safe backup copy (`sqlite3.Connection.backup`), ZIP archive with manifest (`omr-backup-v1`), includes DB/Exams/Config, backup listing, validation (manifest/db/unsafe path checks), restore with automatic pre-restore backup.
- Added backup APIs (`/api/backups`): list, create, validate, restore existing path, restore-upload ZIP, download backup as base64 (path restricted to Backups dir), audit logging for create/restore.
- Registered backup router in FastAPI app.
- Added Backup & Restore UI page (`src/pages/settings/BackupPage.tsx`) with create/validate/download/restore actions and restore-from-ZIP upload.
- Wired UI/API: `src/services/api.ts`, `src/App.tsx` route.

### Files created
- `python-engine/app/services/backup.py`
- `python-engine/app/api/backups.py`
- `python-engine/tests/test_backups.py`
- `src/pages/settings/BackupPage.tsx`

### Files modified
- `python-engine/app/main.py`, `src/services/api.ts`, `src/App.tsx`, `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q tests/test_backups.py`
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q` (full)
- `npm run lint`
- `npm run build`

### Test results
- Pytest (backup): PASS (`1 passed, 2 warnings`)
- Pytest (full): PASS (`10 passed, 2 warnings`)
- Lint/TS: PASS
- Build: PASS

### Known issues / gaps
- Packaging scripts exist but full PyInstaller+electron-builder packaging not executed in this session (can be long/heavy on this machine).
- Desktop GUI end-to-end smoke (including restore + restart behavior) not automated.
- Restore now rebinds the SQLAlchemy engine in-process; still recommend app restart for full safety because sessions are in-memory and background services may hold state.
- Existing warnings remain: Starlette/httpx testclient deprecation, PyMuPDF `fitz` future warning.

### Next recommended task
- Run packaging build (`scripts/build-python.ps1`, `npm run dist`) in a controlled environment and perform manual desktop smoke: login, template, generate, scan/process, score/export, backup/restore+restart.

## 2026-12-15 - Backup/Restore validation follow-up

### Completed
- Hardened restore path for running backend: added `rebind_engine()` in `app/database/db.py` and called it after restore/restore-upload so subsequent DB operations use the restored database.
- Revalidated backup test after engine rebind change.

### Files modified
- `python-engine/app/database/db.py`
- `python-engine/app/api/backups.py`
- `docs/DEVELOPMENT_PROGRESS.md`

### Tests executed
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q tests/test_backups.py`

### Test results
- PASS (`1 passed, 2 warnings`)

### Known issues / gaps
- Packaging/runtime manual smoke still not executed (`scripts/build-python.ps1`, `npm run dist`, install/run EXE).
- In-memory auth sessions are still cleared only by restart/login flow; restoring can invalidate active assumptions.

## 2026-12-15 - Packaging/runtime smoke checks

### Completed
- Validated backend packaged-runtime command path by starting uvicorn from `python-engine` with env vars (`OMR_APP_TOKEN/PORT/DATA_DIR`) and confirmed `/api/health` returned `ok`.
- Reviewed packaging scripts/config: `scripts/build-python.ps1` (PyInstaller onefile `omr-engine`), `scripts/build-electron.ps1` (`npm run build` + `electron-builder --win`), `electron-builder.yml` includes `dist-renderer`, `dist-electron`, and extraResources `python-engine/dist/omr-engine`.
- Switched scan PDF import from deprecated `fitz` to `pymupdf` in `app/api/scans.py` (removed one warning source).

### Tests executed
- Runtime smoke: uvicorn on port 8011 + `GET /api/health` with `X-App-Token` => OK JSON.
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest -q tests/test_scans.py`

### Test results
- Backend smoke: PASS
- Pytest scans: PASS (`1 passed, 1 warning` - remaining Starlette/httpx testclient deprecation)

### Known issues / gaps
- Full installer packaging (`build-python.ps1`, `npm run dist`) not executed here (long/heavy; may download/signing/toolchain prerequisites).
- No automated GUI/Electron smoke for backup/restore restart flow.

## Phase 3 Layout Fix (2026-12-16)
- Root cause: template validation used hardcoded usable_h_mm=173.0 and min_row_h=max(5.5, bubble_diameter+1.5) (python-engine/app/api/templates.py), rejecting 100Q/4opt/4col/3mm as 
ows/col=25, required 7.5mm, available 6.92mm. Geometry was also hardcoded/split between validator, PDF, and scanner.
- Fix: added geometry-based layout engine (python-engine/app/services/template_geometry.py) computing A4 margins/header/student/instructions/footer/question-area, row/option pitch, per-page positions, registration marks, QR position; supports standard|compact|multi_page; stores computed layout JSON (schema v2) in template versions.
- API/schema: python-engine/app/schemas/template.py adds layout_mode, questions_per_page (total up to 300, bubble radius min 2.2mm). python-engine/app/api/templates.py validates via engine, stores computed layout, adds POST /api/templates/validate-layout with metrics/suggestions.
- PDF/scanner consistency: python-engine/app/services/omr_pdf.py renders from stored layout positions/pages (multi-page supported, QR includes page suffix). python-engine/app/services/layout.py passes stored layout_json. python-engine/app/omr/processor.py reads QR page suffix and detects bubbles from stored positions (legacy fallback only when no stored layout). python-engine/app/api/generation.py passes layout_json.
- UI: src/pages/templates/TemplatesPage.tsx adds layout mode/questions-per-page/Validate action and shows metrics/suggestions; src/services/api.ts adds alidateTemplateLayout().
- Electron localhost fix: electron/main.ts retries backend requests on ECONNREFUSED/ECONNRESET (startup race).
- Tests (real): 
pm run lint PASS; python-engine pytest -q PASS (10 passed, 1 warning existing Starlette/httpx testclient deprecation). Geometry+PDF script (PyMuPDF page size check): A 50/4/2 std r3 OK 1pg 210x297mm; B 100/4/4 std r3 OK 1pg (row req/avail 7.2/7.48mm, opt width 38.5/42.0mm, no overlap, unique); B 100/4/4 compact r2.5 OK; C 150/4/4 multi-page r2.5 OK 2pg; D 200/4/4 multi-page r2.5 OK 2pg; E 100/5/4 compact r2.5 OK; F 100/6/4 compact r2.2 OK 1pg. No overlaps/duplicates; stored positions count matched generated metadata.
- Remaining limitations: 6-option/4-column standard r3 is width-constrained (needs compact/r2.2 or different config); scanner multi-page flow assumes page QR suffix and one image per page; no GUI end-to-end smoke/packaging run in this pass.
## Rightmost OMR Bubble / Vertical Boundary Fix (2026-12-16)

### Root cause
- The old horizontal geometry filled each question column to its full width:
  `col_w = (question_area_w - column_gap*(cols-1))/cols` and `option_pitch = (col_w - question_label_w - bubble_diameter)/(options-1)`.
- For 100Q/4-option/4-column A4 standard layout this gave `col_w=42.0mm`, `option_pitch=9.1667mm`, last D bubble center at `195.0mm`, rightmost bubble edge at `198.0mm`, exactly equal to the page/content right boundary at `198.0mm`.
- The ReportLab border/vertical boundary was also drawn at `198.0mm`, so the last option outline touched/overlapped the line. The problem was geometric, not a stroke-thickness artifact.

### Fix
- Added a single shared right-side safe-zone calculation in `python-engine/app/services/template_geometry.py`:
  - minimum bubble-to-line clearance: `2.0mm`
  - assumed border line width: `0.35mm` (~1pt)
  - reserved column-right safe zone: `2.175mm = 2.0 + 0.35/2`
  - option pitch now uses `col_w - question_label_w - bubble_diameter - right_safe`; all stored bubble positions are generated from this reduced safe width.
- Exposed `right_edge_clearance_mm`, `right_safe_mm`, `actual_option_pitch_mm`, `column_right_safe_mm`, `border_line_width_mm`, and `min_bubble_to_line_clearance_mm` in stored layout JSON/metrics.
- `python-engine/app/services/omr_pdf.py` now draws option headers and boundaries from stored geometry; column separator positions and the right-side boundary line use the shared layout, not a separate horizontal calculation.
- `python-engine/app/api/templates.py` validate-layout response now includes the complete `layout`, allowing the designer preview to use the exact stored positions.
- `src/pages/templates/TemplatesPage.tsx` preview now renders exact validated bubble positions, column separators, right-side boundary, margins, and a right-clearance warning when below 2mm.
- Existing published/locked template versions are preserved: they continue to use their stored `layout_json`. Corrected geometry is stored in newly created versions; old generated sheets are not silently altered.

### Old vs new coordinates (100Q / 4 options / 4 columns / A4 standard / r=3mm)
- Old: `col_w=42.000mm`, `option_pitch=9.167mm`, last D center in final column `x=195.000mm`, right bubble edge `198.000mm`, page right boundary `198.000mm`, geometric clearance `0.000mm`.
- New: `col_w=42.000mm`, `option_pitch=8.442mm`, last D center in final column `x=192.825mm`, right bubble edge `195.825mm`, page right boundary `198.000mm`, line half-width `0.175mm`, actual clearance `198.0 - 195.825 - 0.175 = 2.000mm` (safe zone `2.175mm`).
- Minimum calculated clearance across required matrix after fix: `2.000mm`.

### Configurations tested
- A: 50 questions, 4 options, 2 columns, standard, r=3.0mm: PASS.
- B: 100 questions, 4 options, 4 columns, standard, r=3.0mm: PASS.
- C: 100 questions, 5 options, 4 columns, compact, r=2.5mm: PASS.
- D: 150 questions, 4 options, 4 columns, compact/multi-page, r=2.5mm: PASS.
- E: 200 questions, 4 options, 4 columns, compact/multi-page, r=2.5mm: PASS.
- Automated tests assert A4 dimensions, all questions/options present, all bubbles inside printable area, and every final bubble in every column has >=2mm clearance after subtracting line half-width.

### PDF validation / visual check
- Generated corrected 100Q PDF: `C:\Users\manik\AppData\Local\Temp\opencode\omr_100q_fixed.pdf`.
- Rendered full-page image: `C:\Users\manik\AppData\Local\Temp\opencode\omr_100q_fixed_full.png`.
- Rendered right-column crop: `C:\Users\manik\AppData\Local\Temp\opencode\omr_100q_fixed_right.png`.
- PyMuPDF rendering measured the last D bubble outline in the right column at approximately `195.91mm`, followed by a clear gap, then the vertical boundary line at approximately `197.85-198.16mm`; geometric clearance including line half-width is exactly `2.000mm`. First and last rows in the rightmost column show the same consistent gap.
- Note: this environment cannot display image input to the model, so visual verification was performed via rendered-image pixel-coordinate inspection; the rendered screenshots are retained for user review.

### Automated tests
- `cd python-engine; ..\python-engine\.venv\Scripts\python.exe -m pytest tests/test_templates.py -q`: PASS (`3 passed, 1 warning` existing Starlette/httpx deprecation).

### Remaining limitations
- Full GUI end-to-end screenshot comparison against the supplied reference image was not available in this environment.
- Existing template versions intentionally keep their stored geometry; use a new template version to apply the corrected safe-zone layout.
- Full suite/lint/build verification is recorded in the session verification step outside this section.

## 2026-04-06 - OMR Dynamic Page Layout / Text Collision Fix (in progress)
- Root causes addressed in code:
  - fixed header/instruction heights left no safe vertical room for dense grids; row-pitch math ignored option-label row and bottom bubble radius.
  - instructions were drawn with fixed lines and could overflow into question area.
  - sheet ID/calibration text was drawn inside question grid area.
  - footer text was drawn too close to registration marks.
- Geometry engine (`python-engine/app/services/template_geometry.py`):
  - added explicit dynamic zones (`header`, `student_info`, `instructions`, `question_grid`, `footer`, `qr`) + `collisions`.
  - fixed row-pitch/vertical fit (`OPTION_LABEL_H_MM + 2*radius` reserved); clamps bubble positions inside question zone.
  - QR clamped to header/student-safe area; footer safe baseline reserved above registration marks.
  - added `ultra_compact` layout mode and lowered min radius to `1.5mm` for dense validated layouts.
  - added zone-overlap/overflow collision checks and clearer fit metrics.
- PDF renderer (`python-engine/app/services/omr_pdf.py`):
  - instruction text wrapped/confined to instructions zone.
  - sheet ID/calibration metadata moved out of question grid (footer/QR-safe placement).
  - footer drawn above registration marks with bounded text.
- Schema/UI/tests:
  - `template.py` accepts `ultra_compact` and radius >= 1.5.
  - Templates UI includes Ultra-compact mode (`src/pages/templates/TemplatesPage.tsx`).
  - Added dense-layout no-collision/zone regression matrix in `python-engine/tests/test_templates.py` (100/150/160/200/200x5/100x6).
- Rendered geometry verification (PyMuPDF): generated `C:\Users\manik\AppData\Local\Temp\opencode\omr_100q_fixed2.pdf`, `omr_150q_fixed2.pdf`, `omr_160q_fixed2.pdf`, `omr_200q_fixed2.pdf` and top/bottom PNGs (`*_top2.png`, `*_bottom2.png`). Metrics confirm no zone/bubble overflow for tested 100/150/160/200 A4 single-page cases.
- Verification (real): `python-engine` py_compile PASS; `npm run lint` PASS; `pytest tests/test_templates.py tests/test_generation.py -q` PASS (`5 passed, 1 warning`).

### Remaining / Risks
- I cannot visually inspect rendered PNGs in this environment; user should confirm top/bottom PNGs/PDFs look correct in print preview.
- Running backend/Electron process must be restarted to load updated schema/geometry.
- Existing saved template versions keep stored geometry until regenerated (by design).
- Full pytest suite and `npm run build` were not rerun after this final collision-fix pass (targeted tests/lint passed).

## Reference Image Layout Mode (2026-12-18)
- Source sample identified: `sample/50.JPG` (only file in sample folder), `500x438` pixels, JFIF/EXIF DPI `96x96`.
- Extracted grid geometry from the sample with OpenCV line/circle analysis:
  - grid crop: `x=4..490`, `y=21..431` (`486x410` px), aspect `1.18537`.
  - four panels: `117px` wide with `6px` gaps; question-number strip `23px`.
  - option centers (relative to panel): `37.75, 59.25, 80.75, 102.25px`; option pitch `21.5px`.
  - 13 row centers: `19, 50, 81, 112, 143, 173, 204, 235, 266, 297, 327, 358, 389px`; row pitch `31px`.
  - measured bubble radius approx `7.5px`.
  - sample question distribution: `1-13`, `14-26`, `27-39`, `40-50` (last column has 11 questions).
- Physical scale chosen from the requested half-A4 base region: grid height `148.5mm`, therefore `0.362195mm/px`, grid width `176.0268mm`, side margins `16.9866mm`.
- Derived physical geometry stored in every reference layout:
  - panel width `42.377mm`, panel gap `2.173mm`, number strip `8.331mm`, side gap `2.626mm`.
  - bubble radius `2.7165mm` (diameter `5.433mm`), option pitch `7.7872mm`, row pitch `11.228mm`, top pad `6.882mm`, bottom pad `7.244mm`.
  - 50 questions per page/section; pages/sections added by repeating the identical fixed geometry for `51-200`; no compression and no per-count special cases.
- Files modified:
  - `python-engine/app/services/template_geometry.py`: added `reference` mode, shared constants, reference layout builder, stored `reference` metadata, and exact bubble positions.
  - `python-engine/app/services/omr_pdf.py`: renders panel rectangles/number separators, keeps option labels inside bubbles, suppresses external option headers in reference mode, and removes printed version/page text.
  - `python-engine/app/omr/processor.py`: ignores bubble-center text when measuring fill for layouts with `option_labels_inside_bubbles`.
  - `python-engine/app/schemas/template.py`: accepts `reference` layout mode and forces 4 columns, 4 options, `2.7165mm` radius, and 50 questions/page.
  - `python-engine/app/api/templates.py`: unchanged code path now stores the reference `layout_json` through the existing template-version create endpoint.
  - `src/pages/templates/TemplatesPage.tsx`: added Reference layout mode and an exact stored-geometry preview (including page selector, panels, registration marks, and in-bubble option labels).
  - `python-engine/tests/test_templates.py`: added API reference-version test, all-counts geometry test for `20-200`, and required-count PDF render test.
  - `python-engine/tests/test_evaluation.py`: added reference bubble-detection regression test proving in-bubble option letters are ignored while a marked bubble is still detected.
- Automated verification:
  - `py_compile` PASS for changed Python modules.
  - `python-engine\.venv\Scripts\python.exe -m pytest -q`: PASS (`19 passed, 1 warning`; existing Starlette/httpx TestClient deprecation warning).
  - `npm run lint`: PASS, `npm run build`: PASS.
  - Reference API validation/version creation PASS: stored version reports 4 columns, 4 options, radius `2.7165`, questions/page `50`, 2 pages for 100 questions, 400 bubble positions.
  - All integer counts `20-200` PASS: fixed panel/row/option geometry, correct page count, question/option completeness, no collisions, all bubbles inside reference grid.
  - PDF generation/render PASS for `20, 30, 40, 50, 60, 100, 150, 160, 200`: page counts `1,1,1,1,2,2,3,4,4`; no embedded images/QR; no `Ver:`/`pN/M` text; registration-mark warning present; option labels render at stored bubble centers.
  - Reference bubble detection PASS: printed center letters do not create false positives, while a filled `B` is selected on question 1.
- Rendered artifacts: `C:\Users\manik\AppData\Local\Temp\opencode\reference_pdfs\` contains `reference_<count>.pdf`, first-page PNGs, `contact_sheet.png`, and `sample_vs_generated_50.png`.
- Pixel comparison for generated 50-question PDF against sample crop: Hough circle analysis detected 213 circles, matched 199/200 expected centers within 3px (`99.5%`), median nearest-center error `0.75px`, p95 `1.25px`.
- Sample/reference visual review limitation: this environment cannot display image input to the model; comparison was performed via rendered-image pixel-coordinate inspection. The side-by-side PNG and contact sheet are retained for user review.
- Remaining limitations: no GUI end-to-end visual confirmation in this environment; existing saved template versions keep stored geometry and require creating a new version to use reference mode.

