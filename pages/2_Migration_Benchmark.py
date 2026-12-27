from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import streamlit as st

from api_shift.benchmark.runner import load_benchmark_cases, run_benchmark

st.set_page_config(page_title="API Shift • Benchmark", page_icon="📊", layout="wide")
st.title("📊 Migration Benchmark")
st.caption("Run a repeatable Requests → HTTPX evaluation against the held-out benchmark suite.")

cases = load_benchmark_cases()
categories = list(dict.fromkeys(case["category"] for case in cases))
counts = pd.Series([case["category"] for case in cases]).value_counts().to_dict()

st.info(
    "The benchmark cases are reserved for evaluation and must not be added to the fine-tuning dataset. "
    "The runner never executes source or generated Python code. It uses static checks only."
)

with st.expander("Benchmark design", expanded=False):
    st.write("80 curated examples across 8 migration categories, with 10 cases per category.")
    st.dataframe(
        pd.DataFrame([{"Category": name, "Cases": counts.get(name, 0)} for name in categories]),
        hide_index=True,
        use_container_width=True,
    )
    st.markdown(
        "**Composite score (0–100):** syntax validity 30%, no legacy Requests imports 20%, "
        "required target patterns 20%, absence of forbidden patterns 10%, symbol preservation 10%, "
        "and warning coverage for known risks 10%. Case pass additionally requires no detected "
        "HTTPX API issues. This is a transparent heuristic, not a proof of behavioral equivalence."
    )

left, right = st.columns(2)
with left:
    provider_name = st.selectbox("Hosted baseline", ["groq", "gemini"], index=0)
    selected_categories = st.multiselect("Categories", categories, default=categories)
with right:
    max_cases = st.slider("Maximum cases this run", min_value=1, max_value=80, value=8, step=1)
    st.caption("With all categories selected, the runner samples round-robin so smaller runs cover multiple categories.")

st.warning(
    "Each selected case makes one hosted model request. Start with 8–16 cases to manage free-tier quotas; "
    "an 80-case run makes 80 requests. The source examples contain only reserved example.test URLs and dummy data."
)

if st.button("Run benchmark", type="primary", disabled=not selected_categories):
    progress = st.progress(0.0, text="Preparing benchmark...")
    status = st.empty()

    def update_progress(done: int, total: int, case_id: str) -> None:
        progress.progress(done / total, text=f"Completed {done}/{total}: {case_id}")
        status.caption(f"Evaluating {case_id}")

    try:
        with st.spinner("Calling the hosted model and evaluating outputs..."):
            result = run_benchmark(
                provider_name,
                cases=cases,
                categories=selected_categories,
                limit=max_cases,
                progress_callback=update_progress,
            )
        st.session_state["api_shift_benchmark_latest"] = result
        progress.progress(1.0, text="Benchmark complete")
        status.success(f"Saved benchmark run: {result['summary']['run_id']}")
    except Exception as exc:
        progress.empty()
        st.error(f"Benchmark could not start: {type(exc).__name__}: {exc}")

result = st.session_state.get("api_shift_benchmark_latest")
if result:
    summary = result["summary"]
    records = result["records"]
    st.divider()
    st.subheader("Latest benchmark results")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Mean score", f"{summary['mean_score']:.1f}/100")
    m2.metric("Case pass rate", f"{summary['pass_rate'] * 100:.1f}%")
    m3.metric("Syntax pass", f"{summary['syntax_pass_rate'] * 100:.1f}%")
    m4.metric("Legacy-free", f"{summary['legacy_free_rate'] * 100:.1f}%")
    m5.metric("Mean latency", f"{summary['mean_latency_seconds']:.2f}s" if summary["mean_latency_seconds"] is not None else "N/A")

    frame = pd.DataFrame(records)
    chart_frame = frame.groupby("category", as_index=False).agg(mean_score=("score", "mean"), pass_rate=("case_pass", "mean"))
    chart = px.bar(chart_frame, x="category", y="mean_score", range_y=[0, 100], title="Mean score by category")
    st.plotly_chart(chart, use_container_width=True)

    display_columns = ["case_id", "category", "parsed", "syntax_valid", "legacy_free", "case_pass", "score", "latency_seconds", "error"]
    st.dataframe(frame[display_columns], use_container_width=True, hide_index=True)

    st.caption(f"Detailed files saved locally under: {result['output_dir']}")
    st.download_button(
        "Download results CSV",
        data=frame.to_csv(index=False).encode("utf-8"),
        file_name=f"api_shift_benchmark_{summary['run_id']}.csv",
        mime="text/csv",
    )
    st.download_button(
        "Download summary JSON",
        data=json.dumps(summary, indent=2).encode("utf-8"),
        file_name=f"api_shift_benchmark_{summary['run_id']}_summary.json",
        mime="application/json",
    )
