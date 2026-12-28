# API Shift — Stage 6: Qwen3.5-2B SFT + LoRA

This stage trains an adapter for the Requests → HTTPX migration task. Training runs in Google Colab (or a compatible Linux CUDA environment), not inside Streamlit and not in the application's `.venv`.

## Important design decisions

- Base checkpoint: `Qwen/Qwen3.5-2B`.
- Method: supervised fine-tuning (SFT) with LoRA; this is not training from scratch.
- Precision: automatically selects BF16 when supported, otherwise FP16. No 4-bit QLoRA. Unsloth currently advises against QLoRA for Qwen3.5 because of quantization differences.
- Data: 90 Stage 5 training examples and 30 validation examples only.
- Loss: prompt-completion format, so loss is applied to the assistant migration answer, not the system/user prompt.
- Sequence safety: the script fails if an example exceeds the configured token length; it does not silently truncate.
- Held-out data: `internal_test.jsonl` and the Stage 4 benchmark are not used by this training script. Keep Stage 4 external benchmark untouched for final comparison.
- Output: adapter weights, tokenizer files, validation/train metrics, log history and metadata.

The model and Unsloth implementation are documented for Qwen3.5. See the links below; use the supplied Colab notebook as the recommended install environment because GPU/CUDA wheels are sensitive to versions.

## Files

```text
api_shift_stage6/
├── README_STAGE6.md
├── data/finetune/v1/
│   ├── train.jsonl
│   ├── validation.jsonl
│   ├── internal_test.jsonl   # included for archive continuity only; not loaded by trainer
│   └── manifest.json
├── training/
│   ├── finetune_qwen35.py
│   ├── dataset_utils.py
│   ├── validate_sft_dataset.py
│   ├── training_config.yaml
│   └── colab/finetune_qwen35.ipynb
└── tests/test_dataset_utils.py
```

## Run locally (data-only checks; no GPU packages required)

From this folder:

```bash
python training/validate_sft_dataset.py --data-dir data/finetune/v1
python -m pytest -q tests/test_dataset_utils.py
```

## Train in Google Colab

1. Download this Stage 6 ZIP.
2. Open the supplied `training/colab/finetune_qwen35.ipynb` in Google Colab.
3. In Colab choose **Runtime → Change runtime type → T4 GPU** (or another supported GPU).
4. Run the installation cell. This uses the current official Unsloth Colab dependency recipe; restart only if Colab explicitly asks.
5. Upload `api_shift_stage6_bundle.zip` when prompted. The bundle includes only the required train/validation files plus the reserved internal-test copy.
6. Mount Google Drive when prompted so training outputs persist after the Colab session ends.
7. Run the dataset check, then run the training cell.
8. Confirm these files exist in Drive:
   - `adapter/adapter_model.safetensors`
   - `adapter/adapter_config.json`
   - `metrics.json`
   - `trainer_log_history.json`
   - `training_metadata.json`

If the free Colab account does not allocate a GPU, do not switch to CPU training for this experiment; retry later or use an available GPU runtime. Free GPU availability and session limits are variable.

## Recommended first-run settings

- 3 epochs, batch size 1, gradient accumulation 4.
- LoRA rank 16, alpha 16, dropout 0.
- Learning rate 1e-4; monitor validation loss.
- Sequence length 2048. Increase only if the preflight checker says a sample exceeds this limit.

This is a deliberately small first run. With only 50 underlying pattern families, overfitting is possible. Do not select a checkpoint based on the Stage 4 benchmark.

## After training

Bring the adapter folder and `training_metadata.json` into your project (or keep them on Drive and download them). Stage 7 will implement adapter inference in API Shift and run a controlled comparison of:

1. Hosted Groq/Gemini baseline.
2. Original Qwen3.5-2B checkpoint.
3. Same Qwen3.5-2B checkpoint with this LoRA adapter.

The Stage 4 benchmark must be run with identical prompts/settings across these models. Report validation loss as a training diagnostic, not as evidence of migration correctness.

## References

- Qwen3.5-2B model card: https://huggingface.co/Qwen/Qwen3.5-2B
- Unsloth Qwen3.5 fine-tuning guide: https://unsloth.ai/docs/models/qwen3.5/fine-tune
- Official Unsloth Qwen3.5-2B Colab notebook: https://colab.research.google.com/github/unslothai/notebooks/blob/main/nb/Qwen3_5_%282B%29_Vision.ipynb
- TRL SFTTrainer: https://huggingface.co/docs/trl/sft_trainer
