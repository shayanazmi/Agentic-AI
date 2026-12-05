# Lab 04: Building a Semantic Kernel Service Wrapper with Function Chains

**Student Name:** Shayan Azmi  
**Registration Number:** 24215224  

---

## Problem Statement & Objectives

Retail teams routinely apply aggressive discounts (20%–80%) to boost top-line sales without realizing which sub-categories quietly bleed profit—a problem explored manually via HTTP endpoints in Lab 3 (*Discount Bleed Profit Auditor*). Manually running separate cleaning, filtering, analysis, and reporting scripts is repetitive and error-prone.

### Objectives
- Initialize a **Microsoft Semantic Kernel (`semantic-kernel` v1.47.0)** `Kernel` in Python.
- Build modular, reusable native Python functions decorated with `@kernel_function` and register them as Semantic Kernel plugins.
- Design a **`SemanticKernelServiceWrapper`** to manage plugin discovery, single-function invocation (`kernel.invoke`), and sequential **function chaining**.
- Pass structured JSON envelopes cleanly from one function to the next while saving intermediate snapshots and final reports to `outputs/`.
- Enforce strict input validation, edge-case guards (missing files, invalid filters, out-of-range thresholds, `100%` discount divide-by-zero, malformed JSON), and optional **NVIDIA NIM** executive commentary with automatic deterministic offline fallback.

---

## Dataset Description

1. **Primary Dataset — `data/superstore.csv` (Sample Superstore Retail Dataset)**
   - **Raw Size:** `10,800` rows across `21` columns (`Order ID`, `Region`, `Category`, `Sub-Category`, `Sales`, `Quantity`, `Discount`, `Profit`, `Postal Code`, etc.).
   - **Cleaning Applied (`DataPlugin.load_and_clean_data`):** Dropped `806` empty placeholder rows where `Sales`, `Discount`, or `Profit` were `NaN`, imputed `11` missing `Postal Code` values using median imputation, and trimmed whitespace on text columns, yielding **`9,994` clean orders**.
2. **Secondary Test Dataset — `data/sample_regional_sales.csv`**
   - **Raw Size:** `18` rows intentionally crafted with leading/trailing whitespace (`" East "`), `1` corrupt row (`REG-1013` with `"bad_num"` and missing values), `2` missing `Postal Code` entries, and `1` `100%` discount row (`REG-1016`, `Discount = 1.0`).
   - **Cleaning Applied:** Drops `1` corrupt row and imputes `2` missing values, leaving **`17` clean orders** and verifying the `100%` discount divide-by-zero guard.

---

## Installation & Execution

```bash
# 1. Navigate to the project folder
cd Lab04-SemanticKernel-FunctionChains

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Configure NVIDIA_API_KEY in .env or parent ../.env for AI commentary
#    If omitted or offline, the pipeline automatically uses a deterministic fallback.

# 5. Run the complete demonstration & verification script
python main.py

# 6. Run the automated pytest suite
pytest -v tests/test_workflow.py
```

---

## Individual Semantic Kernel Functions (`plugins/`)

| Plugin | Function (`@kernel_function`) | Inputs | Output |
| :--- | :--- | :--- | :--- |
| **`DataPlugin`** (`plugins/data_plugin.py`) | `load_and_clean_data` | `file_path`, `output_dir` | JSON envelope with `cleaning_report` and `cleaned_csv_path` |
| **`DataPlugin`** (`plugins/data_plugin.py`) | `filter_sales_data` | `data_json`, `region`, `category`, `output_dir` | JSON envelope with `filter_summary` and `working_csv_path` |
| **`AnalysisPlugin`** (`plugins/analysis_plugin.py`) | `analyze_discount_bleed` | `data_json`, `min_discount`, `max_discount`, `top_n` | JSON envelope enriched with `kpis`, `category_breakdown`, `discount_bleed`, and `cap_simulation` |
| **`ReportPlugin`** (`plugins/report_plugin.py`) | `generate_report` | `analysis_json`, `output_dir`, `run_name` | Final JSON + saved `<run_name>_report.md` and `<run_name>_summary.json` (with NVIDIA NIM or deterministic 3-bullet narrative) |

---

## Function Chain Architecture

```mermaid
flowchart LR
    A["Raw CSV<br/>(superstore.csv / sample_regional_sales.csv)"] --> B["DataPlugin<br/>load_and_clean_data"]
    B -->|"JSON Envelope + cleaned_csv_path"| C["DataPlugin<br/>filter_sales_data"]
    C -->|"JSON Envelope + working_csv_path"| D["AnalysisPlugin<br/>analyze_discount_bleed"]
    D -->|"JSON Envelope + KPIs, Bleed & Cap Sim"| E["ReportPlugin<br/>generate_report"]
    E -->|"Markdown + JSON Reports in outputs/<br/>(NVIDIA NIM or Deterministic Fallback)"| F["Final Audit Report & Step Trace"]
```

---

## Service Wrapper Functionality (`service_wrapper.py`)

`SemanticKernelServiceWrapper` encapsulates all Semantic Kernel orchestration:
1. **Kernel & AI Initialization (`__init__`):** Instantiates `semantic_kernel.Kernel()`, optionally attaches an `OpenAIChatCompletion` service pointed at NVIDIA NIM (`nvidia/nemotron-3.5-lightning-30b-a3b`) when a non-placeholder `NVIDIA_API_KEY` is found in `.env`, and registers `DataPlugin`, `AnalysisPlugin`, and `ReportPlugin`.
2. **Plugin Introspection (`list_plugins`):** Lists every registered plugin and its `@kernel_function` methods.
3. **Single-Function Invocation (`run_function`):** Executes any function via `await self.kernel.invoke(..., arguments=KernelArguments(...))` and unwraps Semantic Kernel's `FunctionExecutionException` (`exc.__cause__`) so callers receive exact root errors (`FileNotFoundError`, `ValueError`).
4. **Sequential Chaining (`run_chain` & `run_sales_audit_chain`):** Loops through ordered steps, automatically injects step $N$'s string output into step $N+1$'s `KernelArguments`, records per-step execution time in milliseconds, saves intermediate JSON snapshots under `outputs/intermediates/`, and returns a complete execution trace alongside the final report.

---

## Sample Inputs & Outputs

### 1. Function Chain Call
```python
result = await wrapper.run_sales_audit_chain(
    file_path="data/superstore.csv",
    region="All",
    category="All",
    min_discount=0.20,
    max_discount=0.15,
    top_n=5,
    run_name="superstore_all",
)
```

### 2. Observed Output (`outputs/superstore_all_summary.json` excerpt)
```json
{
  "cleaning_report": {
    "raw_rows": 10800,
    "dropped_rows": 806,
    "imputed_values": 11,
    "clean_rows": 9994
  },
  "kpis": {
    "total_orders": 9994,
    "total_sales": 2297200.86,
    "total_profit": 286397.02,
    "avg_discount_pct": 15.62
  },
  "discount_bleed": {
    "min_discount_pct": 20.0,
    "loss_making_orders": 1850,
    "total_profit_lost": -155773.31
  },
  "cap_simulation": {
    "max_discount_cap_pct": 15.0,
    "orders_affected": 5050,
    "skipped_full_discount_orders": 0,
    "current_profit": 286397.02,
    "projected_profit": 589747.74,
    "profit_recovered": 303350.71
  },
  "narrative_source": "nvidia_nim"
}
```

### 3. Filtered Run (`region="West"`, `category="Furniture"`)
- **Total Orders:** `707` | **Total Sales:** `$252,612.74` | **Total Profit:** `$11,504.95`
- **Loss-Making Orders (>=20% discount):** `138` (`-$12,329.23` lost)
- **Cap Simulation (15% max):** `361` orders affected → projected profit `$30,510.18` (`+$19,005.23` recovered)

### 4. Error Handling Verification
- Missing CSV (`data/does_not_exist.csv`) → `FileNotFoundError: Dataset file not found: 'data/does_not_exist.csv'`
- Unknown category (`"Electronics"`) → `ValueError: Category 'Electronics' not found. Choose from: ['Furniture', 'Office Supplies', 'Technology']`
- Invalid threshold (`min_discount=1.5`) → `ValueError: Parameter 'min_discount' must be between 0.0 and 1.0 (got 1.5).`
- Malformed JSON (`"{bad-json"`) → `ValueError: Malformed JSON payload: Expecting property name enclosed in double quotes`

---

## Testing Results & Learning Outcomes

- **Automated Test Suite (`pytest -v tests/test_workflow.py`):** **5/5 passed** (`1.25s`), verifying plugin registration, Superstore cleaning (`9,994` rows), full and filtered function chains, dirty secondary dataset cleaning + `100%` discount guard, offline deterministic narrative fallback, and all 4 error cases.
- **End-to-End Execution (`python main.py`):** Executed standalone calls, primary & secondary dataset chains, validation tests, and manual-vs-automated comparison (confirming identical KPIs between manual wiring and `run_chain()`).
- **Key Learning Outcomes:**
  1. **Contract-Driven Chaining:** Passing lightweight JSON envelopes (`cleaned_csv_path` + metrics) instead of multi-megabyte raw DataFrame JSON blobs keeps Semantic Kernel steps fast, inspectable, and decoupled.
  2. **Graceful AI Augmentation:** Attaching `OpenAIChatCompletion` (NVIDIA NIM) inside `ReportPlugin` with a deterministic fallback yields natural-language executive insights without ever making external API availability a single point of failure.

---

## Screenshots
- [Plugins Discovery, Standalone Execution & Superstore Chain Start](screenshots/01_plugins_and_chain_start.png)
- [Superstore Full & Filtered (`West / Furniture`) Chain Results](screenshots/02_superstore_chain_and_filter.png)
- [Secondary Dataset, Validation Tests & Manual vs. Automated Comparison](screenshots/03_validation_and_comparison.png)

---

## Repository Structure

```text
Lab04-SemanticKernel-FunctionChains/
├── .gitignore
├── README.md
├── reflection.md
├── requirements.txt
├── service_wrapper.py
├── main.py
├── plugins/
│   ├── __init__.py
│   ├── data_plugin.py
│   ├── analysis_plugin.py
│   └── report_plugin.py
├── data/
│   ├── superstore.csv
│   └── sample_regional_sales.csv
├── outputs/
│   ├── superstore_all_report.md
│   ├── superstore_all_summary.json
│   ├── superstore_west_furniture_report.md
│   ├── superstore_west_furniture_summary.json
│   ├── sample_regional_report.md
│   └── sample_regional_summary.json
├── screenshots/
│   ├── 01_plugins_and_chain_start.png
│   ├── 02_superstore_chain_and_filter.png
│   └── 03_validation_and_comparison.png
└── tests/
    └── test_workflow.py
```
