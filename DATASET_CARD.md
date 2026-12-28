# Dataset card: API Shift Requests → HTTPX SFT v1

## Summary

A learning-scale supervised fine-tuning dataset for converting Python code from the Requests library to HTTPX while preserving interfaces and recording migration caveats.

## Composition

- 150 serialized conversational examples.
- 50 manually authored migration pattern families.
- Three controlled variants per family.
- 90 train, 30 validation, 30 internal-test examples.
- Ten migration categories, balanced at 15 rows each.

The controlled variants change fixture host, resource label, and generated identifier names. Therefore, 150 is the number of serialized rows, not the number of independent migration patterns. There are 50 underlying authored families.

## Intended use

Educational SFT experimentation, pipeline prototyping, and learning how to prepare grouped train/validation/test data for a code-migration model.

## Out of scope

Not a production-ready migration corpus, complete API compatibility specification, or proof of behavioral equivalence. The dataset does not cover every Requests or HTTPX feature.

## Provenance and separation

The 50 source/target families are hand-authored for this project. The builder does not import Stage 4 benchmark cases. The Stage 4 80-case held-out benchmark remains separate. An exact normalized source-code overlap check against the benchmark returned zero matches at package creation time. This check does not identify every semantic or near-duplicate.

## Known limitations

- Syntax and schema validation do not prove behavior.
- Some complex proxy, TLS, retry, and async conversions are marked partial or needs_review.
- The variants within a family are intentionally assigned to the same split to avoid sibling-variant leakage.
- Human review and mocked behavior tests remain necessary before training.

## Personal data and safety

Examples use synthetic identifiers, reserved test-style hostnames, and no real credentials. Do not add API keys, user data, or private customer code to the dataset.

## Recommended evaluation

Use train for SFT, validation for checkpoint/model-selection decisions, and retain the Stage 4 benchmark for the final external comparison. Do not tune repeatedly against the internal test split and report it as an unbiased final score.
