
  High
  - process_transcripts.py at the root — legacy script with its own find_sets and extract_joke_book functions that duplicate what the management
  commands now do, plus a hardcoded skip list of specific JSON files. Looks completely dead. Should be deleted.
  - beta_crape_podscripts.py — the beta_ prefix is misleading. Either it's in use (in which case rename it) or it's not (delete it). Having a
  management command with beta_ in production code is confusing.

  Medium
  - dump_transcript in transcript_windows.py and dump_set in extract_set.py are both custom JSON serializers doing essentially the same job — write
  a dict with a lines array in a specific pretty-print format. One shared serializer that takes a schema would eliminate the duplication.
  - Utility functions resolve_joke_book_attribute, find_source_line, and line_end_seconds all live inside extract_set.py rather than in
  pipeline/utils/. Management command files should be thin — logic belongs in utils where it can be tested independently.
  - SET_ATTRIBUTE_VALUES in models/set.py only contains joke book attributes, while the full allowed attribute list lives in extract_set.py and the
  prompt. No single source of truth for what's a valid attribute.

  Low
  - Double period typo in transcript_analysis_prompt.md line 101: "...by the transcript.."
  - JOKE_BOOK_MAP in extract_set.py maps "small" → "small_joke_book" etc — this pattern is also effectively repeated in records.py and the
  serializers. Could be a model-level constant.

  The biggest one by far is process_transcripts.py. Everything else is tidying.


  1. frontend/app/killtony/jokes/JokePlaylists.tsx:1 has a data-shape smell.
     It builds BeatSearchItem objects manually from set detail data. That was a pragmatic fix for the Vercel build issue, but longer term it would
     be cleaner to have one backend endpoint/query that can fetch exact curated beats by set_slug + bit_id + beat_id.



  - BIT_LISTS in frontend/lib/playlists.ts:128 may be unused based on the searches I saw. Worth confirming with rg "BIT_LISTS".

  

## Deploy the API, then resubmit the sitemap

The API at api.punchnotes.app is deployed by hand; so is the frontend since the move to Cloudflare (`npm run deploy`,
`_docs/deployment.md`). Until the API is deployed:
- old `-setNN-` set URLs and the nine episodes whose YouTube id starts with a hyphen still 404 (`883a902`);
- comedian pages show no jokes and no joke-type sentence, because `sample_jokes` and `joke_type_counts` come from
  the new comedian endpoint (2026-10-14).

Then, in Search Console: resubmit `sitemap.xml` (about 340 URLs now: hubs plus comedians with two or more sets), and
request indexing for the comedian pages people searched before the fall: eddie-lursa, vanessa-johnston,
richie-gaines, casey-rocket, timmy-no-brakes, gary-falcon, pat-o-neill, mario-zapata.

## Ask comics to link their page

Comedian pages are the indexed pages now. A link from a comic's Instagram bio or link-in-bio page is the outside
trust the site lacks. Start with the regulars and golden-ticket winners.

## Playlist comedians with no page

`lib/playlists.ts` names 11 regulars and golden-ticket winners the API has no comedian for (kimberly-congdon,
malcolm-hatchett, sara-weinshenk, aloe-mean, aya-amarir, jj-alexander, john-callaghan, liam-o-brian, orhun-timur,
ric-diez, ryan-middendorf). `charlie-mac` is probably `charlie-mack`, which exists. The sitemap and the comedians hub
both skip them, so they appear nowhere until imported.

## Retire Vercel once the Worker has run a week

The frontend moved to Cloudflare Workers on 2026-12-15 (`_docs/deployment.md`); the Vercel project is kept as the
rollback. Once the owner says so: delete the Vercel project, the `_vercel` TXT record in the punchnotes.app zone,
`@vercel/analytics`, `@vercel/speed-insights`, `lib/deploy.ts` and `DEPLOY_HOST`, and the Vercel section of the doc.

## The joke originality checker fails

Since at least 2026-12-15 every check returns 502: Django's embedding call to Hugging Face gets `402 Payment Required`.
On the Worker the visitor sees "Upstream error (502)" rather than Django's message, because Cloudflare replaces an
origin's 502 body.
