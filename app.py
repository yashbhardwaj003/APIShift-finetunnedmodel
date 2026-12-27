
import ast

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="API Shift",
    page_icon="🔄",
    layout="wide",
)

st.title("🔄 API Shift")
st.caption(
    "AI-powered Python API migration and evaluation workbench"
)

st.markdown(
    """
    Upload your Python code to analyze its structure
    and prepare it for API migration.
    """
)

uploaded_file = st.file_uploader(
    "Upload your Python file",
    type=["py"],
    max_upload_size=5,
)

if uploaded_file is not None:

    try:
        source_bytes = uploaded_file.getvalue()
        source_code = source_bytes.decode("utf-8-sig")

    except UnicodeDecodeError:
        st.error("The uploaded file must be UTF-8 encoded.")

    else:

        if len(source_code) > 250_000:
            st.error("The source file is too large for this prototype.")

        elif not source_code.strip():
            st.warning("The uploaded file is empty.")

        else:
            st.subheader("Uploaded Python code")

            st.code(
                source_code,
                language="python",
            )

            try:
                syntax_tree = ast.parse(
                    source_code,
                    filename=uploaded_file.name,
                )

            except SyntaxError as error:
                st.error(
                    f"Python syntax error: {error}"
                )

            else:
                st.success(
                    "Python syntax analysis successful!"
                )

                imports = set()

                for node in ast.walk(syntax_tree):

                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            imports.add(
                                alias.name.split(".")[0]
                            )

                    elif (
                        isinstance(node, ast.ImportFrom)
                        and node.module
                    ):
                        imports.add(
                            node.module.split(".")[0]
                        )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Characters",
                    len(source_code),
                )

                col2.metric(
                    "Imported modules",
                    len(imports),
                )

                col3.metric(
                    "File size",
                    f"{len(source_bytes) / 1024:.2f} KB",
                )

                st.subheader("Detected imports")

                if imports:
                    st.write(sorted(imports))
                else:
                    st.info("No imports detected.")

                st.info(
                    "The uploaded code has only been parsed. "
                    "It has not been executed."
                )
