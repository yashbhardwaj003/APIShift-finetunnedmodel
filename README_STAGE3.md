# API Shift — Stage 3: Migration intelligence

This is an incremental update for the Stage 2 project. It adds richer static analysis, a declarative Requests → HTTPX migration profile, a more context-aware migration prompt, a conservative LibCST mechanical preview, and post-migration API/semantic checks.

## Back up first

Copy your current `app.py` and `api_shift/migration/` folder somewhere safe. Do not overwrite `.env` or provider files.

## Copy into your existing project

Merge this bundle into the root of your existing `api-shift/` project, preserving folders. It updates:

- `app.py`
- `api_shift/migration/analyzer.py`
- `api_shift/migration/prompts.py`
- `api_shift/migration/validator.py`

It adds:

- `api_shift/migration/profiles.py`
- `api_shift/migration/codemods.py`
- `tests/test_codemods.py`

All Stage 2 provider modules and `api_shift/schemas.py` remain in place.

## Install/check dependencies

Activate `.venv` and run:

```bash
python -m pip install --upgrade libcst pytest
```

`libcst` was already listed in the Stage 2 app requirements. No training dependencies are needed yet.

## Run tests

From the project root:

```bash
python -m pytest -q
```

If LibCST is available, the supplied tests cover import and symbol rewrite previews as well as analyzer and validator behavior.

## Run the app

```bash
streamlit run app.py
```

Upload test cases that exercise aliases, sessions, timeouts, redirects, streaming, proxies, exceptions, and async functions. Inspect the pre-migration findings, model migration, post-migration checks, and diff.

## Important behavior

- Static analysis is AST-based and never executes uploaded code.
- The optional mechanical preview uses LibCST and only rewrites selected import/type references. It is deliberately labelled partial; it does not complete semantic migration.
- The hosted model receives the source and static-analysis report after the user confirms the source contains no secrets.
- Syntax validation and static API checks are not runtime proof. Behavioral verification is the next stage.
- Review the official [HTTPX compatibility guide](https://www.python-httpx.org/compatibility/) before accepting generated conversions, especially streaming, timeouts, redirects, proxies, and Client behavior.
