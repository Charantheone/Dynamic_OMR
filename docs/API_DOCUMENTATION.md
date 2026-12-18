# API Documentation (Phase 1)

Base: `http://127.0.0.1:8000` (localhost only)
Auth: `X-App-Token` header (required when token configured; enforced in production).

## GET /api/health
Returns backend and DB status.

Response:
```json
{
  "status": "ok",
  "service": "omr-backend",
  "version": "0.1.0",
  "database": "ok",
  "timestamp": "2026-...",
  "dataDir": "..."
}
```
