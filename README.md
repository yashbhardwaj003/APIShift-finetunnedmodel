# API Shift — AI-Powered Python API Migration Assistant

> **API Shift** helps developers migrate Python code from the `requests` library to `httpx`. It combines static code analysis, an LLM-assisted migration workflow, code validation, a small fine-tuning experiment, and a benchmark for comparing model outputs.

<!-- Before publishing, replace YOUR_GITHUB_USERNAME/YOUR_REPOSITORY and the model-artifact link below. -->

![Python](https://img.shields.io/badge/Python-3.11-blue)
![UI](https://img.shields.io/badge/UI-Streamlit-FF4B4B)
![LLM](https://img.shields.io/badge/LLM-Groq%20%7C%20Gemini%20%7C%20Local-purple)
![Fine-tuning](https://img.shields.io/badge/Fine--tuning-LoRA-green)
![Status](https://img.shields.io/badge/Project-Learning%20%2F%20Portfolio-orange)

---

## 1. What is API Shift?

API Shift is a small AI-assisted code migration workbench. It takes Python source code that uses **Requests** and helps convert it to **HTTPX**.

A user uploads a `.py` file. API Shift inspects the file, identifies Requests imports and API calls, sends the code and migration instructions to a selected model, and then checks the generated result. The user can review the migrated code, warnings, and differences before downloading the result.

The project also includes a learning experiment: a small instruction-tuned coding model is fine-tuned on examples of Requests-to-HTTPX migrations. The original model and fine-tuned model are then evaluated on the same held-out benchmark cases.

### In simple words

- Upload old Python code that uses `requests`.
- Let API Shift inspect the code and identify migration risks.
- Ask an AI model to rewrite it using `httpx`.
- Check the generated code for syntax and common migration problems.
- Compare the original model with the fine-tuned model.
- Review and download the migrated code.

**Important:** API Shift is a developer assistant, not an automatic guarantee of a correct migration. Generated code must be reviewed and tested before it is used in a real application.

---

## 2. What does the project build?

API Shift has four main parts:

1. **Streamlit application** — the web interface for uploading code, selecting a model, running migrations, and viewing results.
2. **Migration intelligence** — Python code analysis, migration rules, prompts, and validation.
3. **Dataset and fine-tuning pipeline** — a small curated dataset and a LoRA adapter trained for the migration task.
4. **Benchmark and comparison system** — a held-out set of migration examples used to compare model quality.

The first supported migration is:

```text
Python code using Requests  ──────>  Python code using HTTPX
```

The project is intentionally focused on one migration so that the complete process—from data creation to fine-tuning and evaluation—can be understood and reproduced.

---

## 3. Technology stack

| Area | Technology | How it is used |
|---|---|---|
| Language | Python 3.11 | Application, migration logic, tests, and training utilities |
| Web application | Streamlit | Upload form, model selection, migration results, dataset and benchmark pages |
| Hosted LLM providers | Groq and Google Gemini | Baseline migration using hosted models |
| Local model | Qwen2.5-Coder-0.5B-Instruct | Small pretrained coding model used for the fine-tuning experiment |
| Model fine-tuning | Hugging Face Transformers `Trainer` | Runs supervised training |
| Parameter-efficient fine-tuning | PEFT + LoRA | Trains small adapter weights instead of updating the complete model |
| Model runtime | PyTorch, Transformers, PEFT | Loads the base model and the trained adapter |
| Python analysis | `ast` | Inspects imports, calls, functions, and code structure without executing the uploaded file |
| Source transformation | LibCST | Supports selected source-code transformations while preserving formatting |
| Validation | Pydantic and custom checks | Validates structured model responses and migration outputs |
| Benchmarking | Pytest, custom benchmark runner | Runs test cases and evaluates model outputs |
| Data analysis | Pandas | Stores and summarizes evaluation results |
| Charts | Plotly | Displays model comparisons and metric charts |
| Configuration | python-dotenv | Reads API keys and local settings from environment variables |
| Version control | Git and GitHub | Source-code management and project sharing |

> **Final training approach:** The simplified final experiment uses Qwen2.5-Coder-0.5B-Instruct with Hugging Face Transformers and PEFT LoRA. The earlier Qwen3.5/Unsloth/TorchAO training attempt was dropped to keep the learning project smaller and easier to run. Unsloth, TRL, and TorchAO are not required for the final simplified training workflow.

---

## 4. System design

### High-level architecture

```mermaid
flowchart TD
    A[Developer uploads .py file] --> B[Streamlit UI]
    B --> C[Python AST Analyzer]
    C --> D[Migration Profile and Rules]
    D --> E[Prompt Builder]
    E --> F{Selected model}
    F --> G[Groq]
    F --> H[Google Gemini]
    F --> I[Original Local Qwen]
    F --> J[Fine-tuned Local Qwen + LoRA]
    G --> K[Structured Migration Response]
    H --> K
    I --> K
    J --> K
    K --> L[Pydantic / Syntax / API Validation]
    L --> M[Diff, Warnings, Metrics and Download]
```

### Model-training and evaluation architecture

```mermaid
flowchart TD
    A[Curated migration examples] --> B[Dataset validation and split]
    B --> C[Training split]
    B --> D[Validation split]
    C --> E[Qwen2.5-Coder-0.5B-Instruct]
    E --> F[PEFT LoRA fine-tuning]
    D --> G[Validation during training]
    F --> H[Saved LoRA adapter]
    H --> I[Load base model + adapter]
    E --> J[Original base model]
    K[Separate 80-case benchmark] --> J
    K --> I
    K --> L[Hosted model baseline]
    J --> M[Evaluation report]
    I --> M
    L --> M
```

### What happens during one migration?

1. The user uploads a Python file.
2. The application reads the source as text. It does **not** run the uploaded program.
3. The AST analyzer finds relevant imports, aliases, calls, functions, and possible migration risks.
4. The Requests-to-HTTPX migration profile provides mapping notes and semantic differences to the prompt builder.
5. The selected provider generates a structured migration response.
6. The validator checks Python syntax, remaining Requests usage, and selected incompatible or risky patterns.
7. The application displays the migrated source, change notes, warnings, and code diff.
8. The user reviews and downloads the migrated `.py` file.

### Why use both static analysis and an LLM?

A model can understand context and rewrite code, but it may overlook API differences. Static analysis gives the model additional context and provides checks after generation. The two approaches support each other:

- **AST / LibCST:** deterministic inspection and selected transformations.
- **LLM:** context-aware code rewriting and explanation.
- **Validator and tests:** checks that catch common mistakes.

None of these checks alone proves full behavioral equivalence. Real projects still need their own tests.

---

## 5. Project journey: what was built in each stage

The project was built in seven stages. The final training implementation was simplified after the initial larger-model training setup caused dependency and compatibility problems.

### Stage 1 — Project setup and Streamlit foundation

**Goal:** Create a clean Python project and get the first application running.

What was done:

- Created a Python virtual environment.
- Set up the project folders and Python packages.
- Added environment-variable handling and `.gitignore`.
- Created the first Streamlit interface.
- Added a Python file uploader.
- Used Python AST to check whether uploaded code can be parsed and to show basic import information.

**Result:** A running Streamlit application that accepts Python source files and inspects them without executing them.

### Stage 2 — Hosted LLM integration and first migration

**Goal:** Connect the application to hosted language models.

What was done:

- Added provider interfaces so the application can switch between providers.
- Integrated Groq and Google Gemini SDKs.
- Added configurable model names and API keys.
- Created migration prompts and structured response handling.
- Added syntax checks and a code-diff view.
- Built the first Requests-to-HTTPX migration flow.

**Result:** A user can upload Requests code, select a hosted model, request a migration, inspect the response, and download the result.

### Stage 3 — Migration intelligence

**Goal:** Make migration more informed than simple import replacement.

What was done:

- Improved AST analysis for imports, aliases, and API calls.
- Added a Requests-to-HTTPX migration profile.
- Documented important differences such as clients/sessions, timeouts, redirects, streaming, proxies, and exceptions.
- Added selected LibCST-based deterministic transformation previews.
- Improved post-migration validation and warnings.

**Result:** The model receives better migration context, and the application can identify common migration risks before and after generation.

### Stage 4 — Migration benchmark and evaluation engine

**Goal:** Create a repeatable way to measure migration quality.

What was done:

- Created an 80-case Requests-to-HTTPX benchmark.
- Grouped examples into eight broad categories, with ten cases in each category.
- Added a benchmark runner and result storage.
- Added syntax, legacy API, expected-pattern, preservation, and other heuristic checks.
- Added mocked HTTPX reference tests so tests do not need to call real external services.
- Added benchmark results for later model comparisons.

The eight benchmark categories are:

1. Basic HTTP requests
2. Sessions and clients
3. Authentication
4. Headers and payloads
5. Error handling
6. Async and streaming
7. Timeouts and redirects
8. Advanced configurations

**Result:** Models can be tested against the same independent set of 80 examples. These cases are kept separate from the fine-tuning dataset.

### Stage 5 — Fine-tuning dataset engineering

**Goal:** Create a small, varied dataset for the migration task.

What was done:

- Created 50 migration pattern families.
- Added three controlled variations per family, for 150 examples in total.
- Covered ten migration categories, including methods, clients, authentication, payloads, exceptions, timeouts, streaming, async code, TLS, and proxies.
- Stored examples in JSONL conversational format.
- Created separate train, validation, and internal-test splits.
- Added validation for JSON structure, Python syntax, duplicate examples, and split leakage.
- Checked for exact source overlap with the Stage 4 benchmark.

Dataset split:

| Split | Examples | Purpose |
|---|---:|---|
| Training | 90 | Used to fine-tune the model |
| Validation | 30 | Used to monitor training |
| Internal test | 30 | Reserved for additional diagnostics |
| **Total** | **150** | |

**Result:** A small, structured dataset for supervised fine-tuning. The separate Stage 4 benchmark remains the main external comparison set.

### Stage 6 — Simplified fine-tuning with LoRA

**Goal:** Fine-tune a small coding model without a complicated GPU dependency stack.

The first training plan used a larger model and additional training libraries. Dependency and compatibility issues made that approach unnecessarily difficult for this learning project. The final approach was simplified.

Final approach:

- Base model: `Qwen/Qwen2.5-Coder-0.5B-Instruct`
- Training method: supervised fine-tuning
- Adapter method: PEFT LoRA
- Training library: Hugging Face Transformers `Trainer`
- Training environment: Google Colab GPU
- Dataset: the Stage 5 train and validation splits

What was done:

- Created a Colab notebook for the simplified training flow.
- Loaded and validated the training and validation JSONL data.
- Applied the model's chat template to prepare examples.
- Tokenized examples and padded batches for training.
- Added LoRA adapter configuration.
- Trained the adapter and monitored validation results.
- Saved the adapter and training metadata for later use.

**Result:** A small LoRA adapter that can be loaded on top of the original pretrained model. The adapter is separate from the base model weights.

### Stage 7 — Model integration and final comparison

**Goal:** Bring the trained adapter into API Shift and complete the end-to-end experiment.

What was done:

- Added local base-model inference.
- Added local inference using the fine-tuned LoRA adapter.
- Connected the local models to the same migration workflow used by hosted providers.
- Added a final model-comparison page to the Streamlit application.
- Ran comparisons on the same held-out benchmark cases.
- Collected model outputs, validation results, latency, and benchmark summaries.
- Added exportable evaluation results.

The comparison is designed to include:

1. Hosted model baseline (Groq or Gemini, depending on configuration)
2. Original Qwen2.5-Coder-0.5B-Instruct
3. Fine-tuned Qwen2.5-Coder-0.5B-Instruct with the API Shift LoRA adapter

**Result:** A complete learning project covering data preparation, fine-tuning, application integration, and evaluation.

> Add your actual benchmark scores and observations here after running your final experiment. Do not claim that fine-tuning improved the model unless your measured results show that.

---

## 6. Repository structure

The following is the intended high-level layout. The exact filenames may vary slightly depending on the final project merge; keep this section aligned with the files you publish.

```text
api-shift/
│
├── app.py                         # Main Streamlit application
├── requirements-app.txt           # Web app and provider dependencies
├── requirements-local-inference.txt # Local model inference dependencies
├── .env.example                   # Example environment variables (no secrets)
├── .gitignore
├── README.md
│
├── .streamlit/
│   └── config.toml
│
├── pages/
│   ├── 2_Migration_Benchmark.py   # Benchmark dashboard
│   ├── 3_Dataset_Studio.py        # Dataset inspection
│   └── ...                        # Final model comparison page
│
├── api_shift/
│   ├── providers/                 # Groq, Gemini, and local providers
│   ├── migration/                 # Analyzer, profiles, prompts, validator, diff
│   ├── benchmark/                 # Benchmark case loading and runner
│   ├── datasets/                  # Dataset creation and validation
│   └── evaluation/                # Metrics and report generation
│
├── data/
│   ├── benchmark/                 # 80 held-out evaluation examples
│   └── finetune/v1/                # Training, validation, internal-test JSONL
│
├── training/
│   └── colab/                     # Stage 6 fine-tuning notebook
│
├── artifacts/
│   └── adapters/                  # Downloaded LoRA adapter (not base model)
│
├── outputs/                       # Benchmark results and reports
│
└── tests/                         # Unit and integration tests
```

---

## 7. How to download the source code from GitHub

A new contributor can get the project in either of these ways.

### Option A — Clone with Git (recommended)

Open a terminal and run:

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/YOUR_REPOSITORY.git
cd YOUR_REPOSITORY
```

Replace `YOUR_GITHUB_USERNAME` and `YOUR_REPOSITORY` with the actual GitHub account and repository name.

### Option B — Download ZIP from GitHub

1. Open the API Shift GitHub repository.
2. Click the green **Code** button.
3. Select **Download ZIP**.
4. Extract the ZIP file.
5. Open a terminal in the extracted project folder.

---

## 8. Run the Streamlit application locally

### Prerequisites

- Python 3.11 recommended
- Git (only needed for the clone option)
- Internet access for installing dependencies and downloading model files
- A Groq or Gemini API key if you want to use a hosted provider
- A suitable local CPU/GPU and memory if you want to run the local model

### Step 1 — Create a virtual environment

**Windows PowerShell:**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this for the current terminal session and then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### Step 2 — Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Step 3 — Install application dependencies

```bash
pip install -r requirements-app.txt
```

### Step 4 — Install PyTorch and local inference dependencies (optional)

If you only want to use Groq or Gemini, you may not need local model dependencies.

To run the original and fine-tuned local Qwen models, install a PyTorch build suitable for your operating system and hardware by following the [official PyTorch installation selector](https://pytorch.org/get-started/locally/). Then install the project's local inference requirements:

```bash
pip install -r requirements-local-inference.txt
```

A GPU is recommended for local model inference. CPU inference may work but can be slow. The first model load may download model files from Hugging Face and require additional disk space and memory.

### Step 5 — Configure environment variables

Create your local `.env` file from the example:

**Windows:**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

Open `.env` and add only the keys you plan to use. Example:

```dotenv
# Hosted model provider: groq or gemini
MODEL_PROVIDER=groq

# Groq
GROQ_API_KEY=YOUR_GROQ_API_KEY
GROQ_MODEL=YOUR_SUPPORTED_GROQ_MODEL_ID

# Google Gemini
GEMINI_API_KEY=
GEMINI_MODEL=YOUR_SUPPORTED_GEMINI_MODEL_ID

# Local Qwen base model and LoRA adapter
API_SHIFT_LOCAL_MODEL=Qwen/Qwen2.5-Coder-0.5B-Instruct
API_SHIFT_LORA_ADAPTER=artifacts/adapters/api_shift_qwen25_coder_05b_lora_v1
API_SHIFT_LOCAL_MAX_NEW_TOKENS=900
```

Use model IDs that are available to your provider account. The variables above are examples; keep the names consistent with the application's `.env.example` and configuration code. Do not commit `.env` to GitHub.

### Step 6 — Add the fine-tuned adapter (for local fine-tuned inference)

The base Qwen model can be downloaded by Transformers when it is first loaded. The LoRA adapter is a separate artifact and must also be available locally.

After completing Stage 6 training:

1. Download the adapter archive produced by the training notebook, or download it from the project's GitHub Release if the maintainer has published one.
2. Extract it into:

```text
artifacts/adapters/api_shift_qwen25_coder_05b_lora_v1/
```

3. Confirm that the folder contains files such as:

```text
adapter_config.json
adapter_model.safetensors
```

4. Make sure `API_SHIFT_LORA_ADAPTER` in `.env` points to that folder.

If the repository does not include a trained adapter, a new contributor must either train it by following the Stage 6 notebook or obtain the adapter from the repository maintainer. The fine-tuned model option cannot load without the adapter.

### Step 7 — Start the application

From the project root, with the virtual environment activated, run:

```bash
streamlit run app.py
```

Streamlit will print a local URL, usually:

```text
http://localhost:8501
```

Open that address in a browser.

---

## 9. How to use API Shift

1. Open the Streamlit application.
2. Upload a `.py` file that uses Requests.
3. Select the migration target/profile (Requests to HTTPX).
4. Select a model provider: Groq, Gemini, local base model, or local fine-tuned model, depending on the available configuration.
5. Run the migration.
6. Review the generated code and the list of changes.
7. Read all warnings, including warnings about timeouts, redirects, sessions, streaming, proxies, async code, or TLS settings.
8. Review the source-to-output diff.
9. Download the migrated Python file.
10. Add or run your own tests before using the migrated code in a real project.

### Dataset Studio

The Dataset Studio page is used to inspect the curated fine-tuning examples, view source and target code, and check dataset splits and records.

### Migration Benchmark

The benchmark page runs selected held-out migration cases against a chosen model and records its outputs and evaluation metrics.

### Final Model Comparison

The final comparison page is used to compare the hosted baseline, original local base model, and fine-tuned local model on the same benchmark examples.

---

## 10. Dataset and evaluation details

### Fine-tuning dataset

The initial dataset contains 150 examples built from 50 migration pattern families with controlled variations.

| Split | Count | Used for |
|---|---:|---|
| Training | 90 | Fine-tuning |
| Validation | 30 | Training-time monitoring |
| Internal test | 30 | Additional diagnostics |

The dataset covers basic requests, sessions and clients, authentication, headers and query parameters, payloads, errors, timeouts, redirects, streaming, asynchronous calls, TLS, proxies, and transports.

### Separate benchmark

The Stage 4 benchmark contains 80 examples, with ten cases in each of eight categories. It is kept separate from the training and validation examples to reduce evaluation leakage.

### Evaluation measures

The project can report measures such as:

- **Syntax validity:** whether the generated output parses as Python.
- **Legacy API residue:** whether Requests imports or selected old API patterns remain.
- **Expected HTTPX patterns:** whether expected HTTPX calls or constructs are present.
- **Incompatible pattern checks:** whether known problematic patterns are detected.
- **Code structure preservation:** whether expected functions and classes remain.
- **Warning coverage:** whether important migration risks are identified.
- **Test pass rate:** results of available automated or mocked tests.
- **Latency:** time taken to generate a migration.
- **Token usage:** token counts when the provider exposes them.

Some metrics are heuristic checks. A passing syntax check does not mean the migrated program behaves exactly like the original. Behavioral tests and manual review remain important.

### Benchmark output

Benchmark runs are stored under the project's `outputs/` directory. The exact run folder and filenames depend on the benchmark runner configuration. Typical outputs include JSON summaries and CSV result tables.

---

## 11. Training the LoRA adapter again

A contributor who wants to reproduce the fine-tuning experiment can use the Stage 6 Google Colab notebook in the repository.

General steps:

1. Open the Stage 6 notebook in [Google Colab](https://colab.research.google.com/).
2. Select a GPU runtime if one is available.
3. Run the notebook cells in order.
4. Upload or make the Stage 5 dataset available at the paths expected by the notebook.
5. Validate the JSONL dataset.
6. Run the LoRA training cell.
7. Save and download the adapter and training metadata.
8. Place the adapter in the local path described in Section 8.

Training time and GPU availability depend on the Colab account and runtime. The notebook is a small learning experiment, not a guarantee that the fine-tuned model will outperform the original model.

---

## 12. Security and responsible use

- **Never commit API keys.** Keep `.env` out of Git using `.gitignore`.
- **Do not upload secrets in source files.** Remove passwords, access tokens, private URLs, and customer data before sending code to a hosted model.
- **Uploaded code is not executed by the migration workflow.** Static parsing is used to inspect the source. Do not add direct execution of untrusted uploads to the Streamlit process.
- **Review generated code.** An LLM can produce syntactically valid but incorrect code.
- **Test behavioral changes.** Requests and HTTPX have differences in defaults and APIs, including timeouts, redirects, sessions, streaming, proxies, and exceptions.
- **Use isolated test environments.** If generated code must be executed for testing, run it in a disposable sandbox with resource limits and network access disabled or explicitly controlled.
- **Respect data and model licenses.** Check the licenses and terms for the source data, pretrained model, and hosted providers before redistributing the project.

---

## 13. Limitations

- The first supported migration is Requests to HTTPX; this is not a general-purpose migration tool for every Python library.
- Static analysis cannot fully understand dynamic imports, reflection, runtime monkey-patching, or every custom wrapper.
- Mechanical transformations cover selected patterns and are not a replacement for context-aware migration.
- The small fine-tuning dataset is intended for learning and experimentation. It is not large enough to claim production-grade migration ability.
- Benchmark scores are only as reliable as the benchmark cases and metrics. Heuristic scores are not a proof of semantic equivalence.
- Local model performance depends on available RAM, GPU memory, and hardware.
- Hosted provider availability, model names, pricing, and quotas can change.

---

## 14. Ideas for future improvements

- Add more migration profiles, for example another HTTP or database client library.
- Expand the benchmark with real-world, human-reviewed migration examples.
- Add more behavioral tests using mocked responses and controlled fixtures.
- Improve semantic equivalence checks and test coverage.
- Add side-by-side review of source, generated output, and deterministic codemod output.
- Version prompts, datasets, adapters, and benchmark runs more strictly.
- Publish the adapter as a GitHub Release rather than committing large model files into the source repository.
- Add a containerized or hosted inference option for users without local GPU hardware.

---

## 15. Contributing

Contributions are welcome. A useful contribution could be:

- A new Requests-to-HTTPX edge-case test.
- A correction to a migration rule.
- A new benchmark example with an expected result.
- A bug fix in the analyzer, validator, or UI.
- Documentation improvements.

Suggested workflow:

1. Fork the repository.
2. Create a feature branch.
3. Make a focused change.
4. Run the relevant tests.
5. Open a pull request explaining the problem and the change.

Run tests from the project root:

```bash
python -m pytest -q
```

---

## 16. License and acknowledgements

Add a `LICENSE` file before publishing if you want others to reuse the source code. Also include any required notices for the pretrained model, datasets, or other third-party components. Do not assume that the license of the base model automatically licenses every part of this repository.

Built as a hands-on learning project to understand:

- LLM application development
- Python static analysis
- Code migration and validation
- Dataset construction
- Supervised fine-tuning
- Parameter-efficient fine-tuning with LoRA
- Model benchmarking and evaluation
- Building and documenting an end-to-end AI application

---

## 17. Maintainer checklist before making the repository public

- [ ] Replace `YOUR_GITHUB_USERNAME/YOUR_REPOSITORY` in the clone command.
- [ ] Make sure `.env` and all API keys are excluded from Git.
- [ ] Confirm the published file tree matches Section 6.
- [ ] Confirm `requirements-app.txt` and `requirements-local-inference.txt` are present and up to date.
- [ ] Decide whether the fine-tuned adapter will be published as a GitHub Release or downloaded separately.
- [ ] Add the adapter download link and update Section 8 if publishing it.
- [ ] Add screenshots of the upload, migration, dataset, benchmark, and comparison pages if available.
- [ ] Add actual benchmark results only after a reproducible run.
- [ ] Add a `LICENSE` file if the project is intended for reuse.
- [ ] Test the README setup instructions in a fresh environment.

---

**API Shift — inspect code, migrate APIs, validate results, and measure the effect of fine-tuning.**
