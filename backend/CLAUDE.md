# Backend (FastAPI / Python)

- Entry point: `backend/main.py`
- Run dev server: `uvicorn main:app --reload` (from `backend/`)
- Run tests: `pytest -n auto` (from `backend/`) — 2:02 on eight cores against 8:16
  serially. Plain `pytest` still works and is what you want for a single test; the
  parallel workers are safe because each one gets its own in-memory database (#445, #486)
- Database: SQLite for dev, PostgreSQL (Neon) for staging/production
- ORM: SQLAlchemy + Alembic migrations in `backend/alembic/versions/`
- Latest migration: `024_news_entries.py`
- News (`routers/news.py`, `tests/test_news.py`): entries written in the admin editor; `GET /public/news` is public
- Invoicing (`app/invoicing/`, `routers/invoices.py`, `tests/test_invoices.py`): behind `INVOICES_ENABLED` (on by default for the closed test; `INVOICES_ENABLED=0` switches it off, then only admins get in, otherwise 404 `INVOICING_NOT_AVAILABLE`). Invoices are never edited or deleted (credit note instead); numbering per user and year; money as Decimal text; seller/customer copied into the invoice; PDF/Factur-X generated on demand; schematron check (saxonche) is test-only. Backup: `app/invoicing/backup.py`, `GET /invoicing/backup.zip?year=` and `POST /invoicing/backup/import` (additive, never trusts the file; `tests/test_invoice_backup.py`).

## Push notifications

Real delivery lives in `app/utils/push.py`: **FCM HTTP v1** for Android (service account →
OAuth2 access token, cached) and **APNs HTTP/2** for iPhones (ES256 provider token, cached
for 40 minutes because Apple refuses more frequent refreshes). Both return a `PushResult`;
`UNREGISTERED` makes the reminder run drop that token from the account.

Without credentials both senders log a warning and return `SKIPPED` — a cron run must never
fail for everyone because one channel is unconfigured. Setup steps for the Firebase and
Apple side are in `docs/push-setup.md`.

## Endpoints & Tests

| Domain | Endpoints | Test file |
|--------|-----------|-----------|
| Auth | POST /auth/register, login, refresh, logout | test_auth.py |
| Users | GET/PUT/DELETE /users/me | test_users.py |
| Apiaries | CRUD /apiaries | test_apiaries.py |
| Hives | CRUD + QR resolve + QR image | test_hives.py |
| Inspections | CRUD /hives/{id}/inspections | test_inspections.py |
| Field Definitions | CRUD, user-scope and apiary-scope | test_field_definitions.py |
| QR Batches | Generate + PDF download | test_qr_batches.py |
| Stats | Hive / apiary / overview / community heatmap | test_stats.py |
| Public API | Global stats + apiary map pins | test_public.py |
| Hornet Tracker | Catches, nests, sightings, voting | test_hornets.py |
| Hornet Traps | Named traps, nearby search, daily catches | test_hornets.py |
| Admin | Stats, token mgmt, user list, sighting moderation | test_admin_*.py |
| Beekeeping year | GET /calendar, GET/PUT /users/me/region | test_beekeeping_year.py |
