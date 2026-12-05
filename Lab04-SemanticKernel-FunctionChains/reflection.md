# Learning Reflection – Lab 04

### 1. Why did you select this particular application?
I built an **Automated Retail Sales & Discount Bleed Intelligence Pipeline** to directly extend my Lab 3 FastAPI project (*Discount Bleed Profit Auditor* on `superstore.csv`). In Lab 3, data cleaning ran once at server startup and each analytical task required calling separate API endpoints manually. Moving this domain into Lab 4 allowed me to focus on **workflow orchestration**—automating data cleaning, regional/category filtering, discount-bleed auditing, cap simulation, and executive reporting into a single repeatable pipeline.

### 2. What is the role of Semantic Kernel in your application?
**Microsoft Semantic Kernel (`semantic-kernel` v1.47.0)** serves as the central execution registry and orchestration runtime:
- Its `Kernel` holds all registered native Python plugins (`DataPlugin`, `AnalysisPlugin`, `ReportPlugin`) alongside an optional `OpenAIChatCompletion` AI service (connected to NVIDIA NIM).
- Functions are exposed uniformly using `@kernel_function` decorators and `Annotated` metadata, and invoked through `await kernel.invoke(..., arguments=KernelArguments(...))`.
- Semantic Kernel decouples *what* each analytical step does from *how* steps are wired together or optionally augmented by an LLM.

### 3. What functions did you develop, and how are they connected?
I developed four `@kernel_function` methods across three modular plugins inside `plugins/`:
1. **`DataPlugin.load_and_clean_data`**: Validates CSV existence and required columns, coerces numeric types, drops corrupt/empty rows (`806` in `superstore.csv`), imputes remaining missing values (`11` postal codes), trims whitespace, saves a cleaned CSV, and returns a JSON envelope.
2. **`DataPlugin.filter_sales_data`**: Parses the upstream JSON envelope, applies case-insensitive `Region` and `Category` filters with clear error reporting on invalid choices, saves the filtered CSV, and passes the updated JSON envelope forward.
3. **`AnalysisPlugin.analyze_discount_bleed`**: Reads the working CSV, computes overall KPIs, disaggregated category breakdowns, high-discount loss-making sub-categories, and a "what-if" discount cap simulation (safely guarding `100%` discount rows against divide-by-zero).
4. **`ReportPlugin.generate_report`**: Consumes the enriched JSON envelope, generates a 3-bullet executive commentary (via NVIDIA NIM if configured, or a deterministic template fallback if offline), and writes both Markdown and JSON reports to `outputs/`.

### 4. How does the service wrapper manage function execution?
`SemanticKernelServiceWrapper` (`service_wrapper.py`) manages the entire lifecycle:
- Initializes the `Kernel`, loads `.env` safely to attach NVIDIA NIM when available, and registers all plugins.
- Exposes `list_plugins()` for runtime introspection and `run_function()` for standalone invocation via `kernel.invoke()`.
- Exposes `run_chain()` and `run_sales_audit_chain()`, which loop over ordered step definitions, automatically map each step's `str(result)` into the next step's `KernelArguments`, measure per-step duration, save intermediate JSON snapshots under `outputs/intermediates/`, and return a structured execution trace.

### 5. How does function chaining improve data processing and automation?
Function chaining replaces ad-hoc scripts and manual variable wiring with a **repeatable, inspectable pipeline**:
- Adding a filter (`West` / `Furniture`) or swapping datasets (`superstore.csv` → `sample_regional_sales.csv`) requires changing one parameter rather than rewriting glue code.
- Intermediate outputs are captured automatically at every step, making debugging and auditing transparent.
- In our comparison test (`main.py` Section 6), manual sequential calls and `run_chain()` produced identical KPIs, while `run_chain()` eliminated repetitive wiring and automatically generated step timings and intermediate snapshots.

### 6. What challenges did you encounter, and how did you resolve them?
- **Opaque Semantic Kernel Exception Wrapping:** During `pytest` verification of validation errors, `kernel.invoke()` wrapped `FileNotFoundError` and `ValueError` inside a generic `FunctionExecutionException` message (`"Error occurred while invoking function: ..."`), masking the helpful error details. I updated `SemanticKernelServiceWrapper.run_function()` to unwrap `exc.__cause__` when present so callers immediately see the exact root error.
- **Avoidance of Heavy DataFrame Serialization:** Serializing `9,994` rows inside every JSON string between steps would slow down chaining and clutter intermediate snapshots. Instead, I designed a compact **JSON Chain Envelope** carrying `cleaned_csv_path` / `working_csv_path` alongside structured metrics, keeping intermediate JSON files under `5 KB` and readable.
- **Edge Cases in Dirty Data (`sample_regional_sales.csv`):** A `100%` discount row (`Discount = 1.0`) would trigger divide-by-zero during original-price reconstruction (`Sales / (1 - Discount)`), and string corruption (`"bad_num"`) would crash math operations. Adding `pd.to_numeric(..., errors="coerce")` and a `Discount < 1.0` mask guard resolved both cleanly.

### 7. How would you extend your application to solve a more complex data science problem?
- **Automated Semantic Kernel Planner / Tool Calling:** Enable Semantic Kernel function-calling so an LLM agent can dynamically select which filters or simulation thresholds to run based on natural-language user questions.
- **FastAPI Microservice Integration:** Expose `SemanticKernelServiceWrapper` directly inside Lab 3's FastAPI app (`async def` routes calling `await wrapper.run_sales_audit_chain(...)`) so users can upload arbitrary CSVs via HTTP.
- **Predictive Modeling Plugin:** Add a fourth `ForecastPlugin` (using `scikit-learn`) to predict order-level profit margin risk before discounts are approved.
