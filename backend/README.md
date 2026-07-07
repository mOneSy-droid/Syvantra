# Syvantra Backend

Django + DRF + Channels + Celery backend, plus a separate FastAPI `ml_service`
microservice, implementing the platform described in `Face IT for uzb.txt`
(Bosqich 1-12): auth/2FA, matchmaking queue, ELO, clans, tournaments,
trust score/anti-cheat, admin panel with RBAC + audit log, CMS banner,
payments (stubbed), win probability, and ML-based anti-cheat scoring.

## Anti-cheat layers (this was the priority area)

1. **Hardware ID** field + hardware-ban admin action (`apps/accounts`, `apps/moderation`)
2. **Trust Score** system, full audit trail, queue-tier routing (`apps/trust`)
3. **Report** system with category weights + 24h auto-escalation (`apps/trust`)
4. **AFK penalty ladder** → automatic bans (`apps/trust` + `apps/moderation`)
5. **ML anomaly detection** (Isolation Forest, `ml_service/anticheat`) — produces a `suspicion_score`, **never** auto-bans
6. **MatchAnomalyFlag** — per-round anomaly metadata, not just one aggregate score (`apps/moderation`)
7. **Investigation Report** — one page combining all of the above per player (`/control-panel/tools/investigation/<user_id>/`)
8. **Live Spectate Bridge** (RCON, mocked — no real CS2 server here) + Live Monitoring dashboard (`/control-panel/tools/live-monitoring/`)
9. **Immutable audit log** of every admin moderation action (`AuditLog`, SuperAdmin-only)
10. **RBAC** (SuperAdmin/Moderator/Support/Finance) scoping what each role even sees

## Running locally (no Docker/Postgres/Redis required)

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate        # Windows
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_groups        # creates SuperAdmin/Moderator/Support/Finance groups
python manage.py createsuperuser    # will prompt for email/nickname/password
python manage.py runserver 8000     # daphne-backed — serves HTTP + WebSocket
```

Without `DATABASE_URL`/`REDIS_URL` set, this automatically falls back to
SQLite + Channels' in-memory layer + Celery eager mode — see
`config/settings/dev.py`. Set both env vars (e.g. via docker-compose) to
run against the real Postgres+Redis stack instead; `config/settings/prod.py`
requires them.

Admin panel: `http://localhost:8000/control-panel/` (not `/admin/` — see spec §9).
API docs (Swagger): `http://localhost:8000/api/docs/`.

### ML service (separate process)

```bash
cd ml_service
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
uvicorn main:app --port 8001
```

Set `ML_SERVICE_URL` in the Django `.env` to point at it (defaults to
`http://localhost:8001`).

## Tests

```bash
# Django (from backend/) — scope to apps/, ml_service has its own suite
python manage.py test apps

# FastAPI ml_service
cd ml_service && pytest
```

## Production (Postgres + Redis + PgBouncer + Celery worker + ml_service)

```bash
docker compose up --build
```

See `docker-compose.yml`. `DJANGO_SETTINGS_MODULE=config.settings.prod`
requires `DATABASE_URL` and `REDIS_URL`.

## Deferred (needs external credentials/hardware not available here)

Real Payme/Click merchant keys, the C++ anti-cheat client, the SourceMod
"Syvantra Admin Bridge" plugin (Pawn, runs on a real CS2 dedicated server),
Tauri desktop packaging, Zaadrot.uz RCON credentials, Kubernetes/load
testing. The code has clean seams for all of these (`apps/payments/providers.py`,
`apps/moderation/rcon.py`) so plugging them in later doesn't require
re-architecture.
