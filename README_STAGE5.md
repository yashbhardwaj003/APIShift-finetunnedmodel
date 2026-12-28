# API Shift — Stage 5: Fine-tuning Dataset Engineering

Stage 5 creates a reproducible, small supervised fine-tuning (SFT) dataset for the Requests → HTTPX migration task. It does **not** start model training yet.

## What's included

- `api_shift/datasets/seed_data.py`: 50 independently authored migration pattern families.
- `api_shift/datasets/builder.py`: expands each family into three controlled fixture variants, builds conversational JSONL, and creates group-aware splits.
- `api_shift/datasets/validate_dataset.py`: validates structure, JSON response schema, Python syntax, split leakage, duplicates, and optional exact-source overlap against Stage 4.
- `api_shift/datasets/inspect_dataset.py`: command-line sample inspector.
- `data/finetune/v1/`: generated `all.jsonl`, `train.jsonl`, `validation.jsonl`, `internal_test.jsonl`, `manifest.json`, and validation report.
- `pages/3_Dataset_Studio.py`: optional Streamlit page for browsing examples and downloading splits.
- `tests/test_dataset_builder.py`: dataset integrity tests.

## Dataset design

The builder produces 150 rows from 50 manually authored pattern families, each expanded into three controlled variants. The variants change fixture host, resource label, and generated identifier name; they are **not 150 independent semantic patterns**.

| Split | Examples | Pattern families | Purpose |
|---|---:|---:|---|
| Train | 90 | 30 | Fine-tuning input |
| Validation | 30 | 10 | Training-time monitoring / model selection |
| Internal test | 30 | 10 | Optional local diagnostics; inspect after training decisions are locked |

There are 10 categories with 5 pattern families each: basic methods, session lifecycle, authentication, headers/query parameters, payloads/uploads/downloads, error handling, timeouts/redirects, streaming, async patterns, and TLS/proxy/transport.

The family-level split keeps all variants of the same underlying pattern in one split. Each category has 9 train, 3 validation, and 3 internal-test rows.

**Do not merge or derive examples from the Stage 4 held-out benchmark into this dataset.** Keep the original 80-case benchmark as the final external evaluation set.

## Installation / merge

1. Back up the existing `api_shift/` and project folder.
2. Extract this bundle.
3. Copy the `api_shift/datasets/` directory into the existing project's `api_shift/datasets/` directory. Do not overwrite existing providers, migration modules, schemas, or app files.
4. Copy `pages/3_Dataset_Studio.py` into the existing `pages/` directory (create it if needed).
5. Copy the generated `data/finetune/v1/` folder into the existing project's `data/finetune/v1/` directory.
6. Copy `tests/test_dataset_builder.py` into your existing `tests/` directory.

No new packages are required if the Stage 2–4 application dependencies are already installed.

## Regenerate the dataset

From the project root, with the virtual environment active:

```bash
python -m api_shift.datasets.builder --output-dir data/finetune/v1
```

Recommended: also check for exact normalized source-code overlap with the Stage 4 benchmark JSONL:

```bash
python -m api_shift.datasets.builder --output-dir data/finetune/v1 --benchmark-jsonl data/benchmark/requests_to_httpx_v1.jsonl
```

This is an exact normalized-source overlap check. It does not prove semantic independence or detect every near-duplicate; manual review is still required.

## Validate and inspect

```bash
python -m api_shift.datasets.validate_dataset --dataset-dir data/finetune/v1 --benchmark-jsonl data/benchmark/requests_to_httpx_v1.jsonl

python -m api_shift.datasets.inspect_dataset --file data/finetune/v1/train.jsonl --count 5

python -m pytest tests/test_dataset_builder.py -q
```

## Open Dataset Studio

```bash
streamlit run app.py
```

Choose **Dataset Studio** in the Streamlit sidebar. The page provides split/category counts, validation, source/target inspection, warnings, and JSONL downloads.

## Data format for TRL / Unsloth

Each line is a JSON object containing a conversational `messages` column with `system`, `user`, and `assistant` roles. The assistant content is JSON text following the same response contract used by API Shift:

- `migrated_code`
- `changes`
- `warnings`
- `migration_status`

For the future SFT trainer, load a split using Hugging Face Datasets and configure the trainer to use the `messages` column. Do not feed metadata, `source_code`, or `target_code` as separate training columns. The exact trainer configuration will be added in Stage 6 after we lock the dataset and model/chat template.

## Quality caveats

- Builder checks JSON structure and Python syntax, not semantic equivalence.
- Several high-risk examples are intentionally marked `partial` or `needs_review` and contain explanatory warnings.
- Proxy, certificate, retry, async conversion, and streaming cases require careful human review and mocked behavioral tests.
- Do not assume that a syntactically valid target is fully correct.
- The 150 rows are a controlled learning dataset. Report the true number of pattern families (50) in your portfolio documentation, not just the augmented row count.
- Do not upload secrets or real customer code to hosted model providers.

## Model/dataset notes for Stage 6

The earlier plan's Qwen3.5-2B starting checkpoint is currently listed as `Qwen/Qwen3.5-2B`, with Apache-2.0 license metadata on Hugging Face. Unsloth documents Qwen3.5 fine-tuning support and small-model Colab workflows. Confirm current model card, chat template, library compatibility, and current Unsloth/TRL instructions when Stage 6 begins; do not assume a dependency version from this stage.
