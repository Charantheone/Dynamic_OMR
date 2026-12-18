# Testing Plan (Phase 1+)

## Phase 1 (foundation) - executed/targeted
- Python compile/smoke import.
- FastAPI health endpoint test (TestClient) with token.
- SQLite DB creation/migration sanity.
- Frontend TypeScript build/typecheck.
- Electron TypeScript compile.
- App startup smoke (backend starts, health reachable).

## Future phases
- DB CRUD/constraints/migrations.
- PDF geometry/QR/bubble placement.
- OMR CV accuracy and quality rejection.
- Scoring/ranking/versioning.
- UI flows, permissions, exports.
- Real printed/scanned pilot (500-1000 sheets) before production claim.

## Dynamic Layout Regression Cases (2026-04-06)
Automated (`python-engine/tests/test_templates.py`):
- right-edge bubble-to-border clearance for 50/100/150/200 question layouts
- dense-layout zone/fit validation matrix (no collisions, single-page when expected):
  - 100Q / 4 options / 4 cols / 3.0mm / standard
  - 150Q / 4 options / 4 cols / 1.8mm / ultra_compact
  - 160Q / 4 options / 4 cols / 1.8mm / ultra_compact
  - 200Q / 4 options / 4 cols / 1.8mm / ultra_compact
  - 200Q / 5 options / 4 cols / 1.8mm / ultra_compact
  - 100Q / 6 options / 4 cols / 2.0mm / ultra_compact

Rendered-PDF geometry verification (PyMuPDF render + zone metrics):
- Generated A4 PDFs for 100/150/160/200 Q (4 options, 4 cols) and confirmed:
  - instructions zone ends at/above question grid top
  - top bubble edge <= question grid top
  - bottom bubble edge >= question grid bottom/footer boundary
  - right-edge clearance remains >= 2.0mm

Manual visual confirmation still required:
- inspect rendered top/bottom PNGs in `%TEMP%\opencode\omr_*_top2.png` / `*_bottom2.png` for text readability and no print clipping.
