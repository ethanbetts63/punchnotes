# Deployment

The backend (Django, `api.punchnotes.app`) runs on the OVH server `ftd-syd-1` since 2026-12-16, deployed with Kamal
behind Cloudflare Tunnel (below); before that it ran on PythonAnywhere, which is kept as the rollback until
2026-12-30. The frontend runs on Cloudflare Workers since 2026-12-15; before that it was on Vercel.

## Frontend (Cloudflare Workers)

The Worker is `punchnotes` in Cloudflare account `29944bbbf55b03e8707b7f95212064f0`, built with the OpenNext
adapter (`@opennextjs/cloudflare`). Pushing to `main` does not put it live; deploy with:

```bash
cd frontend
npm run deploy
```

- **Only `npm run deploy`** (`frontend/scripts/deploy-cloudflare.mjs`), never bare `wrangler deploy` or
  `opennextjs-cloudflare deploy` from your checkout: the adapter bundles every `.env*` file it finds into the Worker,
  so `.env.local` would ship. The script refuses unless `HEAD` is `origin/main`, builds a clean `git archive` copy
  with `wrangler.jsonc`'s vars as the build environment, writes `next.config.ts`'s headers into the static files'
  `_headers` (plus a year's cache for `/_next/static`), and deploys that.
- **Settings** are the `vars` in `frontend/wrangler.jsonc`: `DEPLOY_HOST=cloudflare` and `DJANGO_API_URL`. There are
  no secrets.
- **Domains**: `www.punchnotes.app` and `punchnotes.app` are the Worker's Custom Domains. The apex goes to `www` by
  the zone's Redirect Rule "apex to www" (308, query kept); "Always Use HTTPS" sends `http` to `https`.
  `api.punchnotes.app` is the tunnel `ftd-syd-1`'s published application (to `http://kamal-proxy:80`) since
  2026-12-16; before that a DNS-only CNAME to `webapp-3106307.pythonanywhere.com` (the rollback value).
- **Placement**: `aws:ap-southeast-2`, beside the API in Sydney, since a page makes its Django calls one after another
  (`aws:us-east-1` while the API was on PythonAnywhere).
- **ISR**: the `/killtony` hubs and the sitemap revalidate every five minutes, and `lib/serverApi`'s fetches are cached
  as long. The cache is the R2 bucket `punchnotes-opennext-cache`, filled with the prerendered pages on every deploy;
  the Durable Object queue (`DOQueueHandler`) regenerates stale pages in the background.
- **Articles** (`frontend/articles/*.md`) are read by `next.config.ts` at build time and inlined into the bundle: the
  Worker has no file system. A new article needs a deploy, and under `next dev` a restart.
- **Analytics**: Cloudflare Web Analytics, injected by the zone's automatic setup (nothing in the code). Vercel
  Analytics and Speed Insights render only on Vercel (`lib/deploy.ts`).
- **Local preview**: `npm run preview:cloudflare` (port 4890). It bundles `.env.local`, so never deploy its output.
- **Roll back** to a previous Worker version: dashboard → Workers → punchnotes → Deployments, or
  `npx wrangler rollback`.

### Vercel, kept as the rollback

The Vercel project still builds on every push but no longer serves the site. To fall back to it: remove the two
Custom Domains from the Worker (Workers → punchnotes → Domains), delete the "apex to www" Redirect Rule, and add back
the DNS record the move replaced, `www` CNAME `3c979d82fdb56720.vercel-dns-017.com`, DNS only, TTL 10 min. Before the
move the apex had no DNS record at all, so `punchnotes.app` did not resolve. Retiring Vercel is a to-do kept by the owner.

## OVH server (Kamal): live since 2026-12-16

The API as a container on the owner's OVH server `ftd-syd-1`, deployed with Kamal behind Cloudflare Tunnel, the same
way freethedesk moved. Prepared on 15 Dec 2026, switched over on 16 Dec 2026. The plan, with the rollback steps, is
`ftd-infra/sites/punchnotes.md`; the server-wide runbook is `redesigns/.notes/backend-hosting-runbook.md` (both
outside this repository). Deploy with `kamal-ftd deploy` (or, on a slow link, `ftd-infra/bin/server-build` then
`kamal-ftd app boot --version <sha>`).

- **Files:** `Dockerfile` (Python 3.12 slim trixie, two stages, no build secret), `.dockerignore`,
  `bin/docker-entrypoint` (migrate and `check --deploy --fail-level WARNING` before gunicorn),
  `config/gunicorn_conf.py` (2 workers × 2 threads, no `preload_app`: the embedding matrix loads lazily per worker),
  `config/deploy.yml` and the rehearsal destination `config/deploy.rehearsal.yml` (`api-next.punchnotes.app`),
  `.kamal/secrets*` (Bitwarden Secrets Manager lookups only, `PUNCHNOTES_*` / `PUNCHNOTES_REHEARSAL_*`; run Kamal as
  `kamal-ftd`).
- **`/up`** (`config.middleware.UpCheckMiddleware`, first in `MIDDLEWARE`): kamal-proxy's health check. It answers
  whatever the `Host`, before the HTTPS redirect, with `SELECT 1` (503 if the database is down), and never through
  Cloudflare (a request with `CF-Connecting-IP` falls through to a 404).
- **`/api/health/`**: 200 `{"status":"ok","service":"punchnotes-api"}` when the database answers, 503 when it
  doesn't; unthrottled. The uptime monitor's address. Through kamal-proxy by hand, send
  `X-Forwarded-Proto: https`, or `SECURE_SSL_REDIRECT` answers 301.
- **The visitor's address** (`config.middleware.CloudflareClientMiddleware`, on only with
  `TRUST_CF_CONNECTING_IP=true`, set only on the OVH server): `CF-Connecting-IP` becomes `REMOTE_ADDR`,
  `X-Forwarded-For` and `X-Real-IP`. DRF keys its throttles on the whole `X-Forwarded-For` (`NUM_PROXIES` unset), so
  without it a padded header would mint a new throttle bucket per request. `check --deploy` warns
  (`punchnotes.W001`/`W002`) if the flag is on and the middleware is missing or late.
- **Files on volumes:** `mediafiles` (the set images), and the pipeline's server-side state, moved out of the code by
  `PIPELINE_DATA_DIR` / `PIPELINE_PRIVATE_DATA_DIR` (`/app/var/pipeline-data*`). The committed
  `pipeline/data/kt_ep_archive.jsonl` is read from the code (`PIPELINE_EP_ARCHIVE`): commit, push and deploy it
  before `update --ep_meta`.
- **`/media/`:** served by Django where `SERVE_MEDIA=true` (the OVH server), with a day's `Cache-Control`;
  PythonAnywhere keeps its static-files mapping.
- **Server-side pipeline commands** run in the container: `kamal-ftd app exec --reuse "python manage.py update
  --annotated"` (and the other `update` flags). There is no `git` in the image: the annotated-set archive on the
  volume is not a checkout of `punchnotes_private`.

**Before this branch reaches PythonAnywhere:** it adds `whitenoise` (imported by settings) and `gunicorn`, and
WhiteNoise's manifest storage when `DEBUG` is off. After pulling there, run `pip install -r requirements.txt` in the
web app's virtualenv and `python manage.py collectstatic --noinput`, **then** reload. Without the install the
settings import fails and the API is down; without `collectstatic` the admin's pages fail on a missing manifest entry.
