# Lab 03: Creating FastAPI Service with Custom Actions and OpenAPI Specification

**Student Name:** Shayan Azmi  
**Registration Number:** 24215224  

---

## Problem Statement & Objectives

Businesses frequently offer aggressive discounts (20%–80%) to boost revenue, often without realizing that those discounts push individual orders into negative profit ("discount bleed").

### Objectives
- Build a RESTful API using **FastAPI**, **Uvicorn**, and **Pandas** for sales and revenue analysis.
- Clean and preprocess raw retail transaction data at startup.
- Implement custom data science actions with **Pydantic** input validation and `HTTPException` error handling.
- Explore and validate the auto-generated **OpenAPI specification** (`/openapi.json`), **Swagger UI** (`/docs`), and **ReDoc** (`/redoc`).

---

## Dataset Description

- **File:** `data/superstore.csv` (Sample Superstore Retail Dataset)
- **Raw Size:** `10,800` rows, `21` columns (`Order ID`, `Region`, `Category`, `Sub-Category`, `Sales`, `Quantity`, `Discount`, `Profit`, etc.)
- **Preprocessing (`preprocess_data` in `main.py`):**
  - Dropped `806` completely empty placeholder rows where `Sales`, `Discount`, and `Profit` were all `NaN`.
  - Imputed `11` missing `Postal Code` values using median imputation.
  - Trimmed whitespace on `Region`, `Category`, and `Sub-Category`, resulting in **`9,994` clean orders**.

---

## Installation & Execution

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the FastAPI server
uvicorn main:app --reload
```

Once running, open:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

---

## API Endpoints & Custom Actions

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Welcome message, data cleaning report, and column list |
| `GET` | `/sales/summary` | Overall sales, profit, and category breakdown (optional `?region=` filter) |
| `POST` | `/actions/discount-bleed` | **Custom Action 1:** Finds loss-making orders above a discount threshold and ranks worst sub-categories |
| `POST` | `/actions/simulate-discount-cap` | **Custom Action 2:** Simulates how much profit would be recovered by capping discounts at `max_discount` |

---

## Sample Inputs & Outputs

### 1. `POST /actions/discount-bleed`
**Input:**
```json
{
  "min_discount": 0.2,
  "top_n": 3
}
```
**Output:**
```json
{
  "min_discount_pct": 20.0,
  "loss_making_orders": 1850,
  "total_profit_lost": -155773.31,
  "worst_subcategories": [
    {
      "Sub-Category": "Binders",
      "loss_orders": 613,
      "total_sales": 36140.61,
      "total_profit_lost": -38510.5,
      "avg_discount": 0.74
    },
    {
      "Sub-Category": "Tables",
      "loss_orders": 203,
      "total_sales": 104978.55,
      "total_profit_lost": -32412.15,
      "avg_discount": 0.37
    },
    {
      "Sub-Category": "Machines",
      "loss_orders": 44,
      "total_sales": 72456.25,
      "total_profit_lost": -30118.67,
      "avg_discount": 0.58
    }
  ]
}
```

### 2. `POST /actions/simulate-discount-cap`
**Input:**
```json
{
  "max_discount": 0.15,
  "category": "Furniture"
}
```
**Output:**
```json
{
  "category_filter": "Furniture",
  "max_discount_cap_pct": 15.0,
  "orders_affected": 1157,
  "current_profit": 18451.27,
  "projected_profit": 105599.54,
  "profit_recovered": 87148.27
}
```

### 3. Error Handling Example (`404 Not Found`)
Sending `"category": "string"` returns:
```json
{
  "detail": "Category 'string' not found. Choose from: ['Furniture', 'Office Supplies', 'Technology']"
}
```

---

## Results & Learning Outcomes
- Built and tested a 4-endpoint FastAPI service with automatic Pydantic validation (`422`) and custom `404` handling.
- Identified **`1,850` loss-making discounted orders** costing **`$155,773.31`** in profit, and showed that capping `Furniture` discounts at `15%` recovers **`$87,148.27`**.
- Understood how FastAPI generates `/openapi.json` and interactive Swagger UI documentation directly from Python type hints.

---

## Learning Reflection (Summary)
Built through a step-by-step guided workflow—from verifying a downloadable retail dataset (`superstore.csv`) and practicing FastAPI/Pydantic syntax, to debugging a `500` error caused by `806` empty `NaN` rows, adding data preprocessing & imputation (`11` missing postal codes), and refactoring with KISS principles (`filter_by_column`).

👉 **[Read the full reflection in `reflection.md`](reflection.md)**

---

## Screenshots
- [Welcome Endpoint (`GET /`)](screenshots/01_welcome_endpoint.png)
- [Swagger UI Overview (`/docs`)](screenshots/02_swagger_ui_overview.png)
- [Discount Bleed Request](screenshots/03_discount_bleed_request.png)
- [Discount Bleed Response Schemas](screenshots/04_discount_bleed_responses_schema.png)
- [Simulate Discount Cap Input](screenshots/05_simulate_discount_cap_input.png)
- [404 Error Handling (`category="string"`)](screenshots/06_simulate_discount_cap_404_error.png)
- [OpenAPI Schemas](screenshots/07_openapi_schemas.png)

---

## Learning Reflection (Summary)
Built through a step-by-step guided workflow—from verifying a downloadable retail dataset (`superstore.csv`) and practicing FastAPI/Pydantic syntax, to debugging a `500` error caused by `806` empty `NaN` rows, adding data preprocessing & imputation (`11` missing postal codes), and refactoring with KISS principles (`filter_by_column`).

👉 **[Read the full reflection in `reflection.md`](reflection.md)**

---

## Screenshots
- [Welcome Endpoint (`GET /`)](screenshots/01_welcome_endpoint.png)
- [Swagger UI Overview (`/docs`)](screenshots/02_swagger_ui_overview.png)
- [Discount Bleed Request](screenshots/03_discount_bleed_request.png)
- [Discount Bleed Response Schemas](screenshots/04_discount_bleed_responses_schema.png)
- [Simulate Discount Cap Input](screenshots/05_simulate_discount_cap_input.png)
- [404 Error Handling (`category="string"`)](screenshots/06_simulate_discount_cap_404_error.png)
- [OpenAPI Schemas](screenshots/07_openapi_schemas.png)
