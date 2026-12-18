# Database Schema (Phase 1)

## Implemented (foundation)
### app_settings
- key (PK, string)
- value (string)
- updated_at (datetime)

### users (skeleton for auth/RBAC)
- id (PK, string/uuid)
- username (unique, indexed)
- password_hash
- role
- is_active
- created_at, updated_at

## Planned (per master prompt)
exams, exam_sections, students, exam_registrations, omr_templates, template_versions, template_fields, questions, answer_keys, answer_key_items, generated_sheets, scan_batches, scan_pages, omr_responses, results, manual_reviews, audit_logs + supporting settings/scoring/evaluation_jobs/backup tables.

## Notes
- SQLite via SQLAlchemy; Alembic migration `0001_initial_foundation`.
- External IDs will use UUID/secure random IDs.
- No scan image BLOB storage planned.
