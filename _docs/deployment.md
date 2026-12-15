# Deployment

The backend (Django, `api.punchnotes.app`) runs on PythonAnywhere and is pulled and reloaded there by hand. The
frontend runs on Cloudflare Workers since 2026-12-15; before that it was on Vercel.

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
  `api.punchnotes.app` is unchanged: a DNS-only CNAME to `webapp-3106307.pythonanywhere.com`.
- **Placement**: `aws:us-east-1`, beside PythonAnywhere, since a page makes its Django calls one after another.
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
move the apex had no DNS record at all, so `punchnotes.app` did not resolve. Retiring Vercel is in `to_do.md`.
