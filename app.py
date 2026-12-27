import difflib
import hashlib

import streamlit as st

from api_shift.migration.analyzer import analyze_python
from api_shift.migration.codemods import create_safe_codemod_preview
from api_shift.migration.prompts import SYSTEM_PROMPT, build_user_prompt
from api_shift.migration.validator import check_generated_code, parse_migration_result
from api_shift.providers.factory import create_provider

st.set_page_config(page_title="API Shift", page_icon="🔄", layout="wide")
st.title("🔄 API Shift")
st.caption("AI-powered Python API migration and evaluation workbench")
st.markdown(
    "Upload Python code, inspect migration risks, and migrate Requests usage to HTTPX. "
    "Uploaded code is parsed and transformed as text; this application never executes it."
)

uploaded_file = st.file_uploader("Upload your Python file", type=["py"], max_upload_size=5)

if uploaded_file is not None:
    try:
        source_bytes = uploaded_file.getvalue()
        source_code = source_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        st.error("The uploaded file must be UTF-8 encoded.")
        st.stop()

    if not source_code.strip():
        st.warning("The uploaded file is empty.")
        st.stop()
    if len(source_code) > 250_000:
        st.error("The source file is too large (250,000 characters max).")
        st.stop()

    source_signature = hashlib.sha256(source_code.encode("utf-8")).hexdigest()
    if st.session_state.get("api_shift_source_signature") != source_signature:
        st.session_state.pop("api_shift_last_result", None)
        st.session_state["api_shift_source_signature"] = source_signature

    st.subheader("Source code")
    st.code(source_code, language="python", line_numbers=True)

    try:
        analysis = analyze_python(source_code)
    except SyntaxError as exc:
        st.error(f"Source syntax error on line {exc.lineno}: {exc.msg}")
        st.stop()

    st.subheader("Static analysis")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Imports", len(analysis.imports))
    c2.metric("Functions", analysis.function_count)
    c3.metric("Classes", analysis.class_count)
    c4.metric("Async functions", analysis.async_function_count)
    c5.metric("Migration complexity", analysis.migration_complexity.title())

    with st.expander("Detected imports, aliases and Requests calls", expanded=True):
        st.write({"imports": analysis.imports})
        st.write({"Requests aliases": analysis.requests_aliases or "None detected"})
        st.write({"Session variables": analysis.session_variables or "None detected"})
        st.write({"Requests calls": analysis.request_calls or "No Requests calls detected"})

    if analysis.findings:
        st.markdown("**Pre-migration risk findings**")
        for finding in analysis.findings:
            prefix = f"Line {finding.line}: " if finding.line else ""
            message = f"{prefix}{finding.message}"
            if finding.severity == "high":
                st.warning(message)
            elif finding.severity == "medium":
                st.info(message)
            else:
                st.caption(message)
            if finding.recommendation:
                st.caption(f"Recommendation: {finding.recommendation}")
    else:
        st.success("No high-level Requests migration hazards were detected by static analysis.")

    # A limited deterministic preview gives the user a non-LLM reference point.
    try:
        mechanical_preview = create_safe_codemod_preview(source_code)
    except Exception as exc:
        mechanical_preview = None
        st.caption(f"Mechanical preview unavailable: {exc}")

    if mechanical_preview:
        with st.expander("Experimental: safe mechanical rewrite preview", expanded=False):
            st.caption(
                "This preview only rewrites selected imports and symbol references. "
                "It is not a complete migration and is not used as the model output."
            )
            if mechanical_preview.changed:
                st.write(mechanical_preview.changes)
                st.code(mechanical_preview.code, language="python", line_numbers=True)
                st.download_button(
                    "Download partial mechanical preview",
                    data=mechanical_preview.code.encode("utf-8"),
                    file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}_mechanical_preview.py",
                    mime="text/x-python",
                    key="mechanical_preview_download",
                )
            else:
                st.write("No safe import/symbol-only rewrite was needed or recognized.")
            for warning in mechanical_preview.warnings:
                st.warning(warning)

    st.divider()
    st.subheader("AI migration")
    provider_name = st.selectbox(
        "Hosted baseline provider", options=["groq", "gemini"], index=0,
        help="This is the untrained hosted baseline. Fine-tuned local model comparison comes later.",
    )
    st.caption("Migration profile: Requests → HTTPX")
    st.warning(
        "The source code will be sent to the selected model provider. Remove API keys, "
        "passwords, tokens, customer data and other secrets before continuing."
    )
    confirm_external_processing = st.checkbox("I reviewed the file and it contains no secrets or sensitive data.")

    if st.button("Run migration", type="primary", disabled=not confirm_external_processing):
        try:
            with st.spinner(f"Migrating with {provider_name.title()}..."):
                provider = create_provider(provider_name)
                response = provider.generate(
                    system_prompt=SYSTEM_PROMPT,
                    user_prompt=build_user_prompt(source_code, uploaded_file.name, analysis=analysis),
                )
                result = parse_migration_result(response.text)
                checks = check_generated_code(result.migrated_code, original_source_code=source_code)

            st.session_state["api_shift_last_result"] = {
                "result": result.model_dump(),
                "checks": {
                    "syntax_valid": checks.syntax_valid,
                    "syntax_error": checks.syntax_error,
                    "legacy_requests_imports": checks.legacy_requests_imports,
                    "target_api_issues": checks.target_api_issues,
                    "semantic_review_items": checks.semantic_review_items,
                    "migration_check_passed": checks.migration_check_passed,
                },
                "provider": response.provider,
                "model": response.model,
                "latency_seconds": response.latency_seconds,
                "input_tokens": response.input_tokens,
                "output_tokens": response.output_tokens,
                "source_code": source_code,
            }
        except Exception as exc:
            st.error(f"Migration failed: {exc}")

    saved = st.session_state.get("api_shift_last_result")
    if saved:
        result_data = saved["result"]
        migrated_code = result_data["migrated_code"]
        checks_data = saved["checks"]

        st.divider()
        st.subheader("Migration result")
        meta1, meta2, meta3 = st.columns(3)
        meta1.metric("Provider", saved["provider"].title())
        meta2.metric("Latency", f"{saved['latency_seconds']:.2f} sec")
        meta3.metric("Model", saved["model"])

        if checks_data["syntax_valid"]:
            st.success("Generated code passed Python syntax parsing.")
        else:
            st.error(f"Generated code has a syntax error: {checks_data['syntax_error']}")

        if checks_data["legacy_requests_imports"]:
            st.warning("Legacy Requests imports remain: " + ", ".join(checks_data["legacy_requests_imports"]))
        else:
            st.success("No legacy Requests imports were detected.")

        if checks_data["target_api_issues"]:
            st.warning("Potential HTTPX API mismatches were detected:")
            for item in checks_data["target_api_issues"]:
                st.markdown(f"- {item}")

        if checks_data["semantic_review_items"]:
            with st.expander("Semantic parity checks — review before accepting", expanded=True):
                for item in checks_data["semantic_review_items"]:
                    st.markdown(f"- {item}")

        st.write(f"Model migration status: **{result_data['migration_status']}**")
        if checks_data["migration_check_passed"] and result_data["migration_status"] == "completed":
            st.success("Static migration checks passed. Runtime behavior still needs tests.")
        else:
            st.info("Migration needs review. Resolve warnings and run project-specific tests before using it.")

        left, right = st.columns(2)
        with left:
            st.markdown("**Changes made**")
            for item in result_data["changes"]:
                st.markdown(f"- {item}")
        with right:
            st.markdown("**Model warnings / review notes**")
            if result_data["warnings"]:
                for item in result_data["warnings"]:
                    st.markdown(f"- {item}")
            else:
                st.write("No warnings returned by the model.")

        st.markdown("**Migrated Python code**")
        st.code(migrated_code, language="python", line_numbers=True)
        st.download_button(
            "Download migrated .py file",
            data=migrated_code.encode("utf-8"),
            file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}_httpx.py",
            mime="text/x-python",
        )

        diff = difflib.unified_diff(
            saved["source_code"].splitlines(), migrated_code.splitlines(),
            fromfile="original.py", tofile="migrated_httpx.py", lineterm="",
        )
        with st.expander("View code diff"):
            st.code("\n".join(diff) or "No textual differences detected.", language="diff")

        token_parts = []
        if saved["input_tokens"] is not None:
            token_parts.append(f"Input tokens: {saved['input_tokens']}")
        if saved["output_tokens"] is not None:
            token_parts.append(f"Output tokens: {saved['output_tokens']}")
        if token_parts:
            st.caption(" | ".join(token_parts))

st.divider()
st.caption(
    "Safety note: API Shift statically parses source code and does not execute uploaded files. "
    "Syntax and static checks do not establish runtime equivalence."
)
