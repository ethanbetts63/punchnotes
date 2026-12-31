# Deployment

How every site is deployed, checked, rolled back and logged is in
`../../freetheplatform/_docs/deployment-standard.md`. Values are in `config/deploy.yml` and
`frontend/wrangler.jsonc`. Only what is PunchNotes' own is here.

**No freetheplatform package:** PunchNotes shares the hosting set-up but installs neither the Python nor the npm package.
So the standard's private dependency, `GITHUB_TOKEN` and `FTP_PROXY_SECRET` don't apply: the build needs no token and the
Worker has no secrets. The `/up` check, the Cloudflare address middleware and its deploy checks
(`punchnotes.W001`/`W002`) are this repository's own copies, in `config/`.

## Frontend

- **Addresses:** `www.punchnotes.app` and `punchnotes.app` are the Worker's Custom Domains. The apex goes to `www` by the
  Cloudflare zone's Redirect Rule "apex to www" (a 308, query kept), not by code; "Always Use HTTPS" sends `http` to
  `https`.
- **Freshness:** every read from Django is cached for five minutes (`frontend/lib/serverApi.ts`), so the pages and the
  sitemap can be that far behind the database.
- **Articles** (`frontend/articles/*.md`) are built in: a new or edited one needs a deploy, and a restart under
  `next dev`.

## Backend

- **Three volumes:** `mediafiles` (the set images), and the pipeline's two data folders, moved out of the code by
  `PIPELINE_DATA_DIR` and `PIPELINE_PRIVATE_DATA_DIR`.
- **The episode archive is not on a volume.** `pipeline/data/kt_ep_archive.jsonl` is read from the image, so commit it,
  push and deploy the backend before `update --ep_meta`.
- **`/media/` is served by Django** (`SERVE_MEDIA=true`), with a day's cache for Cloudflare and `next/image`.
- **Pipeline `update` commands** run in the container:
  `kamal-ftd app exec --reuse "python manage.py update --annotated"`, and the other flags in [`pipeline.md`](pipeline.md).
- **`manage.py archive` can't run there:** the image has no git, and the annotated sets on the volume aren't a checkout
  of `punchnotes_private`. Sync that repository from a development machine.
- **Checking the container directly** through kamal-proxy, send `X-Forwarded-Proto: https`, or the HTTPS redirect answers
  301.
