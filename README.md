# API Shift — Stage 2: Hosted baseline + first migration

This bundle adds a provider abstraction (Groq and Gemini), structured migration output, static Requests analysis, and a Requests → HTTPX migration flow.

## 1. Back up your current project

Before replacing files, copy your existing `app.py` and `.env` somewhere safe. Keep your real `.env` private.

## 2. Copy the bundle into your project root

Copy the contents of this folder into the existing `api-shift/` directory, preserving the folder structure. This replaces `app.py` and adds/updates `api_shift/` modules. Do not replace your real `.env` with `.env.example`.

## 3. Upgrade application dependencies

Activate your existing `.venv`, then run:

```bash
python -m pip install --upgrade -r requirements-app.txt
```

## 4. Configure one provider

For Groq, add these values to your existing `.env`:

```env
MODEL_PROVIDER=groq
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

For Gemini instead:

```env
MODEL_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.8-flash
```

Check the model ID and quota visible in your own provider console. Provider free-tier availability, allowed models, and rate limits can vary by account and change over time. Do not commit `.env` to Git.

## 5. Run the app

```bash
streamlit run app.py
```

Upload a small Python file that imports `requests`, select Groq or Gemini, confirm that you removed secrets and sensitive data, and click **Run migration**. Inspect the output, syntax result, remaining Requests imports, warnings, and diff.

## 6. Run local tests

```bash
python -m pytest -q
```

## Important implementation notes

- Source code is parsed with Python AST and is never executed by this app.
- Source code is sent to the selected hosted provider for migration. Remove secrets and sensitive data before sending it.
- The provider layer normalizes both vendors to the same response shape.
- The returned JSON is validated with Pydantic before the migrated code is shown.
- Syntax parsing is not a proof of semantic correctness. We will add migration-specific tests and deeper correctness checks in the next stage.
- The Gemini adapter uses the Interactions API and sets `store=False` for uploaded source text.
