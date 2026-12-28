"""Run supervised LoRA fine-tuning for API Shift on a CUDA Colab runtime.

This script is intentionally not part of the Streamlit application environment.
Run it in the official Unsloth Colab runtime or a compatible Linux CUDA setup.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

from dataset_utils import ensure_sequence_lengths, read_jsonl, to_prompt_completion, validate_rows

DEFAULT_MODEL = "Qwen/Qwen3.5-2B"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune Qwen3.5-2B for API Shift")
    parser.add_argument("--train-jsonl", type=Path, required=True)
    parser.add_argument("--validation-jsonl", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--model-name", default=DEFAULT_MODEL)
    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--max-seq-length", type=int, default=2048)
    parser.add_argument("--lora-rank", type=int, default=16)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=4)
    parser.add_argument("--seed", type=int, default=3407)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    adapter_dir = args.output_dir / "adapter"
    checkpoints_dir = args.output_dir / "checkpoints"
    adapter_dir.mkdir(parents=True, exist_ok=True)

    train_rows = read_jsonl(args.train_jsonl)
    validation_rows = read_jsonl(args.validation_jsonl)
    validate_rows(train_rows, "train")
    validate_rows(validation_rows, "validation")

    if len(train_rows) != 90:
        raise ValueError(f"Expected 90 training examples from Stage 5, found {len(train_rows)}.")
    if len(validation_rows) != 30:
        raise ValueError(
            f"Expected 30 validation examples from Stage 5, found {len(validation_rows)}."
        )

    try:
        import torch
        from datasets import Dataset
        from trl import SFTConfig, SFTTrainer
        from unsloth import FastLanguageModel
    except ImportError as exc:
        raise RuntimeError(
            "Training dependencies are missing. Run this script in the supplied "
            "Google Colab notebook after its installation cell."
        ) from exc

    if not torch.cuda.is_available():
        raise RuntimeError("A CUDA GPU is required. In Colab select Runtime > Change runtime type > T4 GPU.")

    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"PyTorch: {torch.__version__}")
    print(f"Training rows: {len(train_rows)} | Validation rows: {len(validation_rows)}")
    print(f"Base checkpoint: {args.model_name}")

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.model_name,
        max_seq_length=args.max_seq_length,
        load_in_4bit=False,      # Qwen3.5 QLoRA is not recommended by Unsloth.
        load_in_16bit=True,      # 16-bit LoRA; T4 uses FP16, newer GPUs may use BF16.
        full_finetuning=False,
    )

    train_pairs = [to_prompt_completion(row["messages"], tokenizer) for row in train_rows]
    validation_pairs = [to_prompt_completion(row["messages"], tokenizer) for row in validation_rows]
    train_lengths = ensure_sequence_lengths(train_pairs, tokenizer, args.max_seq_length)
    validation_lengths = ensure_sequence_lengths(validation_pairs, tokenizer, args.max_seq_length)
    print(
        "Max token lengths — train:", max(x[1] for x in train_lengths),
        "validation:", max(x[1] for x in validation_lengths),
    )

    train_dataset = Dataset.from_list(train_pairs)
    validation_dataset = Dataset.from_list(validation_pairs)

    model = FastLanguageModel.get_peft_model(
        model,
        r=args.lora_rank,
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
        lora_alpha=args.lora_rank,
        lora_dropout=0,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=args.seed,
        max_seq_length=args.max_seq_length,
    )

    bf16_supported = torch.cuda.is_bf16_supported()
    training_args = SFTConfig(
        output_dir=str(checkpoints_dir),
        max_length=args.max_seq_length,
        completion_only_loss=True,
        packing=False,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        num_train_epochs=args.epochs,
        learning_rate=args.learning_rate,
        warmup_ratio=0.05,
        logging_steps=1,
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        optim="adamw_8bit",
        weight_decay=0.01,
        lr_scheduler_type="cosine",
        fp16=not bf16_supported,
        bf16=bf16_supported,
        report_to="none",
        seed=args.seed,
        data_seed=args.seed,
        dataset_num_proc=1,
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=train_dataset,
        eval_dataset=validation_dataset,
        args=training_args,
    )

    train_result = trainer.train()
    eval_metrics = trainer.evaluate()

    # With load_best_model_at_end=True, save the best validation-loss checkpoint.
    model.save_pretrained(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))

    log_history = trainer.state.log_history
    (args.output_dir / "trainer_log_history.json").write_text(
        json.dumps(log_history, indent=2, default=str), encoding="utf-8"
    )
    metrics = {
        "train": train_result.metrics,
        "evaluation": eval_metrics,
    }
    (args.output_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, default=str), encoding="utf-8"
    )

    metadata = {
        "project": "API Shift",
        "stage": 6,
        "method": "Supervised Fine-Tuning (SFT) with LoRA",
        "base_model": args.model_name,
        "model_license_reference": "Qwen3.5 model card (Apache-2.0 metadata)",
        "train_jsonl": str(args.train_jsonl),
        "train_sha256": sha256_file(args.train_jsonl),
        "validation_jsonl": str(args.validation_jsonl),
        "validation_sha256": sha256_file(args.validation_jsonl),
        "train_examples": len(train_rows),
        "validation_examples": len(validation_rows),
        "epochs": args.epochs,
        "learning_rate": args.learning_rate,
        "max_seq_length": args.max_seq_length,
        "lora_rank": args.lora_rank,
        "gradient_accumulation_steps": args.gradient_accumulation_steps,
        "precision": "bf16" if bf16_supported else "fp16",
        "gpu": torch.cuda.get_device_name(0),
        "torch_version": torch.__version__,
        "python_version": sys.version,
        "platform": platform.platform(),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "adapter_path": str(adapter_dir),
        "external_benchmark_policy": "Stage 4 benchmark remains held out and is not used in training or checkpoint selection.",
    }
    (args.output_dir / "training_metadata.json").write_text(
        json.dumps(metadata, indent=2, default=str), encoding="utf-8"
    )

    print("\nTraining complete.")
    print(f"Adapter saved to: {adapter_dir}")
    print(f"Metrics saved to: {args.output_dir / 'metrics.json'}")
    print(f"Metadata saved to: {args.output_dir / 'training_metadata.json'}")


if __name__ == "__main__":
    main()
