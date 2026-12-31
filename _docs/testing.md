# Backend tests

The rules, layers and what to do with a failing test are in
`../../freetheplatform/_docs/testing-standard-backend.md`. Only what is PunchNotes' own is here.

```bash
venv/bin/python -m pytest --continue-on-collection-errors
```

- **Needs** `.env` (the settings have no fallbacks), a local MySQL whose user has rights on `test_<DB_NAME>`, and a
  virtualenv installed from `requirements-dev.txt`. Without `whitenoise` in it, every test that makes a request fails.
- **One run at a time:** runs share that database, and nothing here makes the second wait, as other sites' suites do.
- **Expected failures:**
  - Three files share a name with a file in another folder, and most test folders have no `__init__.py`, so pytest reports
    `import file mismatch`: `update/test_comedian_aliases.py`, `upload/test_annotated.py` and `upload/test_set_images.py`,
    under `pipeline/tests/utils/`. Add `--import-mode=importlib` to run them.
  - `test_extract_set.py`, `test_find_long_tag_runs.py`, `test_tag_review.py` and
    `test_extract_then_apply_relabel_round_trip` test code that has been removed.
- **Layout:** test folders mirror the code's own (`pipeline/tests/utils/update/`), not the standard's `model_tests/` and
  `view_tests/`. Tests are plain functions, and there are no factories: shared rows are fixtures in each `conftest.py`.
- **Fixtures:** `api_client` in `api/tests/` is already signed in with the pipeline key; use `client` for a visitor.
- **Files:** a test that reads or writes pipeline data points `PIPELINE_DATA_DIR` and `PIPELINE_PRIVATE_DATA_DIR` at
  `tmp_path` with `override_settings`, never the real folders.
