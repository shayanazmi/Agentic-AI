# Learning Reflection – Lab 03

### 1. Why did you select this particular application?
I chose **Sales and Revenue Analysis** from the suggested topics and focused on a real-world problem: **"Discount Bleed" Auditing**. Before writing any code, I explored different ideas and checked which public datasets were actually downloadable without login barriers. I picked `superstore.csv` because it is simple, relatable, and highlights a real business mistake—offering heavy discounts that push profitable products into negative profit.

### 2. How does your API address a data science problem?
Instead of keeping Pandas analysis stuck inside a Jupyter notebook, this API wraps data cleaning, aggregation, and scenario simulation into HTTP endpoints. At startup, `preprocess_data` inspects and cleans the raw `10,800` rows (dropping `806` completely empty placeholder rows and imputing `11` missing `Postal Code` values with the median), leaving `9,994` clean orders ready for live queries and simulations.

### 3. What custom actions did you implement?
1. **`POST /actions/discount-bleed`**: Accepts a minimum discount threshold (`min_discount`) and `top_n`, filters loss-making discounted orders, and ranks the worst sub-categories (`Binders`, `Tables`, `Machines`).
2. **`POST /actions/simulate-discount-cap`**: Runs a "what-if" simulation showing how many orders are affected and how much profit would be recovered if discounts were capped at `max_discount` (with an optional `category` filter).

### 4. What is the significance of the OpenAPI specification?
The OpenAPI specification (`openapi.json`) is the machine-readable blueprint of the entire API. FastAPI generates it automatically from Python type hints, docstrings, and Pydantic models. It powers the interactive Swagger UI (`/docs`) and ReDoc (`/redoc`) pages for human testing, and also allows external applications or AI agents to understand what endpoints exist and what inputs they expect.

### 5. What challenges did you encounter, and how did you resolve them?
I built this project through a **step-by-step guided learning workflow** rather than generating everything all at once:
- **Learning the syntax incrementally:** I started by understanding how FastAPI turns Python functions into URLs (`@app.get`, `@app.post`), how query parameters like `?region=east` work, and how Pydantic `BaseModel` + `Field(...)` validate JSON bodies. I practiced writing and testing each piece (such as `DiscountCapRequest`) and added plain-English comments across `main.py` so every line is easy to follow.
- **VS Code Run button exiting immediately:** When I first ran `main.py` using VS Code's normal Run button, the server didn't start because `main.py` only defined `app` without launching Uvicorn. Adding an `if __name__ == "__main__": uvicorn.run(...)` block and selecting the `.venv` interpreter fixed it.
- **500 Internal Server Error in Swagger UI:** While testing `POST /actions/simulate-discount-cap` with Swagger's default `"category": "string"`, the API crashed with a `500` error (`TypeError: '<' not supported between instances of 'float' and 'str'`). Inspecting the CSV revealed `806` trailing rows where only `Row ID` and `Order ID` existed and all transaction columns were `NaN`, plus `11` missing `Postal Code` values in the remaining rows. I added `preprocess_data` to drop the empty placeholder rows and impute partial missing values, and added `.dropna()` before sorting unique values so invalid inputs cleanly return `404`.
- **Simplifying the code (KISS):** During a final code review, I noticed `sales_summary` and `simulate_discount_cap` repeated the same case-insensitive filtering and `404` error logic, so I extracted a shared `filter_by_column` helper to keep `main.py` simple and readable.

### 6. What improvements would you make in the future?
- Add an endpoint to upload custom CSV files instead of relying on a single local dataset.
- Add date-range filtering (`Order Date`) to track discount bleed trends across quarters or years.
- Add automated `pytest` tests using FastAPI's `TestClient`.
