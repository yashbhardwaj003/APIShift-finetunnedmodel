"""Streamlit page for inspecting the API Shift SFT dataset."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from api_shift.datasets.builder import validate_records

st.set_page_config(page_title="API Shift | Dataset Studio", page_icon="🧪", layout="wide")
st.title("🧪 Dataset Studio")
st.caption("Inspect, validate, and export the Requests → HTTPX fine-tuning dataset.")

DATA_DIR = Path("data/finetune/v1")
MANIFEST_PATH = DATA_DIR / "manifest.json"
ALL_PATH = DATA_DIR / "all.jsonl"

if not MANIFEST_PATH.exists() or not ALL_PATH.exists():
    st.warning("Dataset files were not found. Run the dataset builder from the project root first.")
    st.code("python -m api_shift.datasets.builder --output-dir data/finetune/v1", language="bash")
    st.stop()

manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
records = [json.loads(line) for line in ALL_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]

st.subheader("Dataset overview")
metric_cols = st.columns(4)
metric_cols[0].metric("Total examples", manifest.get("total_examples", len(records)))
metric_cols[1].metric("Pattern families", manifest.get("pattern_families", "—"))
metric_cols[2].metric("Training", manifest.get("split_counts", {}).get("train", "—"))
metric_cols[3].metric("Validation", manifest.get("split_counts", {}).get("validation", "—"))

left, right = st.columns(2)
with left:
    st.markdown("#### Split distribution")
    split_df = pd.DataFrame(
        [{"split": key, "examples": value} for key, value in manifest.get("split_counts", {}).items()]
    )
    st.bar_chart(split_df.set_index("split"))
with right:
    st.markdown("#### Category distribution")
    category_df = pd.DataFrame(
        [{"category": key, "examples": value} for key, value in manifest.get("category_counts", {}).items()]
    )
    st.dataframe(category_df, use_container_width=True, hide_index=True)

st.subheader("Validate dataset")
if st.button("Run dataset validation", type="primary"):
    report = validate_records(records)
    if report["valid"]:
        st.success("Dataset validation passed.")
    else:
        st.error("Dataset validation found issues.")
    st.json(report)

st.subheader("Inspect an example")
selected_id = st.selectbox("Example", [row["id"] for row in records])
selected = next(row for row in records if row["id"] == selected_id)
answer = json.loads(selected["messages"][2]["content"])
meta_cols = st.columns(4)
meta_cols[0].write(f"**Category**\n\n{selected['category']}")
meta_cols[1].write(f"**Split**\n\n{selected['split']}")
meta_cols[2].write(f"**Difficulty**\n\n{selected['difficulty']}")
meta_cols[3].write(f"**Status**\n\n{answer['migration_status']}")
source_col, target_col = st.columns(2)
with source_col:
    st.markdown("#### Requests source")
    st.code(selected["source_code"], language="python")
with target_col:
    st.markdown("#### HTTPX target")
    st.code(answer["migrated_code"], language="python")
if answer["changes"]:
    st.markdown("**Changes**")
    for item in answer["changes"]:
        st.write(f"- {item}")
if answer["warnings"]:
    st.warning("Review notes")
    for item in answer["warnings"]:
        st.write(f"- {item}")

st.subheader("Export split files")
export_cols = st.columns(3)
for col, split in zip(export_cols, ("train", "validation", "internal_test")):
    file_path = DATA_DIR / f"{split}.jsonl"
    if file_path.exists():
        col.download_button(
            label=f"Download {split}.jsonl",
            data=file_path.read_bytes(),
            file_name=f"api_shift_{split}_v1.jsonl",
            mime="application/jsonl",
            use_container_width=True,
        )

st.info(
    "The internal_test split is for local dataset experiments only. Keep the separate "
    "Stage 4 80-case benchmark untouched as the final external evaluation set. "
    "These examples have not been behaviorally proven against a live service."
)
