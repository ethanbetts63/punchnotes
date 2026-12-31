# Security

The rules are in `../../freetheplatform/_docs/security-standard.md`. PunchNotes doesn't install the package that
implements them, and has no visitor accounts, so the standard's sections on sessions, credentials, roles and portals have
nothing to apply to here. Only what is PunchNotes' own is below.

## Private data

- This repository is public. Of `pipeline/data/`, only `kt_ep_archive.jsonl` is tracked.
- The transcripts, annotated sets, comedian relationships and similarity reports are in the separate private repository
  `punchnotes_private`, cloned at `pipeline/data_private/` (git-ignored) or wherever `PIPELINE_PRIVATE_DATA_DIR` points.
  `python manage.py archive --push` and `--pull` sync it.
- The live server also holds annotated sets, on a volume: `update --annotated` archives them there.

## API

- **Private by default** (`IsAuthenticated`): a public view says `AllowAny` and names a `throttle_scope`. Only
  `/api/health/` is public with no limit, for the uptime monitor.
- **`/api/pipeline/`** has one control, the bearer key `PIPELINE_API_KEY`, compared in constant time. It has no rate limit
  on purpose: one bulk upload is hundreds of requests.
- **Per-address limits don't see the visitor.** Pages, the `/api/*` rewrite and the originality checker's route handler
  call Django from the Worker, which sends no visitor address, so visitors may share one allowance. The proxy secret other
  sites use for this isn't set up here.
- **Lists aren't paginated** by the API, except jokes; the frontend pages through what it fetched.

## Joke originality checker

`POST /api/killtony/plagiarism/` is public and spends the Hugging Face quota, so it has the tightest limit
(`plagiarism`), a 2,000-character cap, and results cached for seven days under a hash of the text, never the text itself.
If it is abused: require a token from our server, a sign-in or a Turnstile check, or put it behind a waitlist.

## Headers

Set in `frontend/next.config.ts`. There is no Content-Security-Policy.
