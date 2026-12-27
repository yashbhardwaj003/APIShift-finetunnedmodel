# API Shift — Stage 4: Migration Benchmark

Stage 4 adds an 80-case held-out Requests → HTTPX benchmark, deterministic static scoring, a provider-backed benchmark runner, and a Streamlit multipage UI.

## Important evaluation boundary

- `data/benchmark/requests_to_httpx_v1.jsonl` is **evaluation-only**.
- Do not add this file, its generated variants, expected patterns, or benchmark prompts to the fine-tuning training set.
- The benchmark runner does not execute the original source or generated model output.
- The HTTPX `MockTransport` tests exercise small reference behaviors. They do not claim to prove arbitrary model-generated code is behaviorally equivalent.
- The composite score is a transparent heuristic. It is not a formal semantic-equivalence metric.

## 1. Back up your existing project

Copy your current `api-shift` folder before integrating this stage.

## 2. Copy files into your existing project

Merge these directories/files from this bundle into your project root:

```text
api_shift/benchmark/       -> api_shift/benchmark/
pages/2_Migration_Benchmark.py -> pages/2_Migration_Benchmark.py
data/benchmark/            -> data/benchmark/
tests/test_benchmark_cases.py
 tests/test_benchmark_scoring.py
 tests/test_mocked_httpx_reference.py
```

Do not replace your existing `app.py`, `.env`, providers, Stage 3 analyzer, migration profiles, or migration prompts.

## 3. Install Stage 4 dependencies

Activate the same `.venv` used by your Streamlit application, then run:

```bash
python -m pip install -r requirements-stage4.txt
```

If you prefer one dependency file, add `httpx>=0.27` to your existing `requirements-app.txt`. Pandas and Plotly are probably already present from Stage 1.

## 4. Verify the benchmark package

From your project root:

```bash
python -m pytest tests/test_benchmark_cases.py tests/test_benchmark_scoring.py tests/test_mocked_httpx_reference.py -q
```

Expected: all 9 Stage 4 tests pass.

## 5. Launch Streamlit

```bash
streamlit run app.py
```

Use the sidebar page **Migration Benchmark**.

Start with 8 cases (the default). With all categories selected, the runner chooses round-robin so the initial run samples all eight categories. Each case sends one prompt to the selected hosted provider. An 80-case run sends 80 requests and can exhaust free-tier quotas.

## 6. Benchmark score

The fixed score weights are:

| Component | Weight |
|---|---:|
| Python syntax validity | 30% |
| No remaining Requests imports | 20% |
| Required target API patterns | 20% |
| No forbidden patterns | 10% |
| Preserve function/class names | 10% |
| Cover known-risk terms in warnings | 10% |

A case passes only when syntax is valid, no Requests imports remain, required patterns are present, forbidden patterns are absent, no detected HTTPX API issue remains, and original function/class names are preserved.

## 7. Output files

Each run is saved under:

```text
outputs/benchmark/<run_id>/
  summary.json
  results.json
  results.csv
```

The JSON result stores model outputs so you can inspect failed cases. Review before sharing outputs publicly. Add these lines to `.gitignore` if they are not already present:

```gitignore
outputs/
.env
artifacts/
```

Review `results.json` before sharing it publicly.

## 8. Why not execute generated code?

A static migration tool should not execute arbitrary model-generated source inside the Streamlit server. The included `MockTransport` tests validate known HTTPX reference behavior with deterministic mock responses only. A later dedicated isolated test harness can run selected generated migrations under stronger OS-level sandboxing, after review.

## 9. Next stage

After you have one baseline run, Stage 5 will prepare the *separate training dataset*. We will use training-only examples and hold out all 80 benchmark cases. The benchmark becomes the fixed yardstick for base-vs-fine-tuned model evaluation.
