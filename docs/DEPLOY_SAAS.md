# Hosted SaaS deployment (PostgreSQL)

Use the included `docker-compose.yml` for a local multi-service stack:

- `postgres` — durable catalog DB (replace SQLite for multi-user / cloud)
- `api` — FastAPI on port 8000
- `worker` — import job processor

## Production checklist

1. Set strong secrets in environment (not defaults):
   - `DJLIB_JWT_SECRET`
   - `DJLIB_AUTH_PASSWORD_SALT`
   - Postgres credentials
2. Use `postgresql+psycopg://...` for `DJLIB_DATABASE_URL`
3. Run migrations on deploy: `alembic upgrade head` (also runs when `DJLIB_AUTO_CREATE_SCHEMA=true`)
4. Mount persistent volumes for `exports/` and Postgres data
5. Build and serve the frontend (`frontend/dist`) behind nginx or a CDN; proxy `/api` to the API service
6. Configure Spotify Developer app redirect URI to your public API URL + `/api/v1/spotify/callback`

## User accounts

- `POST /api/v1/auth/register` creates a user + workspace
- `POST /api/v1/auth/login` returns JWT; pass `Authorization: Bearer <token>` on API calls
- Without auth, requests use the default workspace (local-first mode)

## Scaling workers

Run multiple `djlib-worker run` processes against the same Postgres database. Import job claiming uses `FOR UPDATE SKIP LOCKED`.
