### 📅 14-Day Data Analyst Skills Accelerator Plan for Riya
**Target:** Close priority skill gaps in 2 weeks, 2–3 hours/day (~14–21 hours total)  
**Format:** Markdown | Daily focus + small practice task | Designed for final-year B.Tech → Data Analyst transition  

---

#### 🔑 Legend
- **🐍** Python / Pandas / NumPy  
- **💾** SQL  
- **📊** EDA & Statistics  
- **📊** Excel (Pivot Tables / VLOOKUP-XLOOKUP)  
- **⏱️** Estimated time per day: 2–2.5 hours focused practice + 30 min review/reflection  

---

### **Day 1: Python → Pandas Foundations**
**Focus:** Setting up the environment; Pandas Series basics; creating & inspecting data structures  
**Practice Exercise:**  
1. Install `anaconda` or use Google Colab.  
2. Import pandas as `pd`; create a Series from a list of 10 numbers; print `.head()`, `.tail()`, `.index`, `.values`.  
3. Read a CSV of your choice (e.g., `iris.csv` or a public dataset) into a DataFrame; print shape, columns, and first 5 rows.  
**🔍 Tip:** Bookmark the official Pandas 10-minute tutorial for quick reference.

### **Day 2: Pandas DataFrames & Indexing**
**Focus:** DataFrame creation, column selection, row indexing (`loc`, `iloc`), filtering rows  
**Practice Exercise:**  
1. From the same CSV, select a single column as a Series, then as a DataFrame.  
2. Use `loc` to select rows 2–4 and columns `'sepal_length'` and `'species'`.  
3. Use `iloc` to select every other row.  
4. Filter the DataFrame to keep only rows where `'sepal_length' > 5.0`.  
**🔍 Tip:** Write one clean line of code for each task; avoid loops where Pandas methods apply.

### **Day 3: Data Cleaning & Transformation**
**Focus:** Handling missing values, dropping duplicates, renaming columns, type conversion  
**Practice Exercise:**  
1. Introduce `None`/NaN values artificially in your DataFrame; use `.isnull().sum()` to count them.  
2. Fill missing numeric values with the median; drop rows with missing categorical values.  
3. Remove duplicate rows (`duplicated()`, `drop_duplicates()`).  
4. Rename columns to snake_case; convert a column from string to datetime using `pd.to_datetime()`.  
**🔍 Tip:** Real-world datasets are messy; practice identifying and fixing common messes.

### **Day 4: Pandas Merging & Concatenating**
**Focus:** `merge()`, `concat()`, joining datasets on keys (like SQL JOINs)  
**Practice Exercise:**  
1. Create two small DataFrames: one with `[id, name]` and another with `[id, age]`.  
2. Perform an inner join, left join, right join, and outer join on `id`; observe differences.  
3. Use `pd.concat()` to stack the two DataFrames vertically and horizontally.  
4. Load two real CSV files (e.g., `train.csv` and `test.csv` from a Kaggle competition) and merge them on a common column.  
**🔍 Tip:** Notice how merge keys behave like SQL primary/foreign keys.

### **Day 5: NumPy Array Operations**
**Focus:** Creating arrays; basic math; broadcasting; `np.arange`, `np.reshape`, `np.mean`, `np.std`  
**Practice Exercise:**  
1. Create a 1D array of 20 values; compute mean, median, standard deviation without using Pandas.  
2. Create a 3x3 matrix; perform element-wise multiplication with another 3x3 matrix.  
3. Use broadcasting to add a row vector to every row of a matrix.  
4. Generate a random array of shape (4,5) and find min/max per column.  
**🔍 Tip:** NumPy is the engine under Pandas; fluency here speeds up data wrangling drastically.

### **Day 6: Python + SQL Lite Integration**
**Focus:** Using `sqlite3` in Python to load/query databases; executing Pandas `read_sql_query`  
**Practice Exercise:**  
1. Create an in-memory SQLite database; create a table `employees` with columns `id, name, department, salary`.  
2. Insert 5–6 rows of sample data.  
3. Use `pd.read_sql_query("SELECT * FROM employees WHERE salary > 50000", conn)` to load data into a Pandas DataFrame.  
4. Practice: `GROUP BY department` with `.groupby()` in Pandas to replicate the SQL aggregation.  
**🔍 Tip:** This bridges the #1 and #2 priority gaps—real analysts often query databases directly from Python.

### **Day 7: SQL Intermediate – GROUP BY & Aggregations**
**Focus:** `GROUP BY`, `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `HAVING` clause  
**Practice Exercise:**  
1. Using the same `employees` table (or a new `sales` table), write a query to find total salary per department.  
2. Add a `HAVING` clause to show only departments where total salary > 100000.  
3. Write a query to find the top 3 highest salaries using `ORDER BY ... LIMIT 3`.  
4. Create a view `v_high_salaries` that filters employees with salary > 60000.  
**🔍 Tip:** Views simplify recurring reports; practice writing them as if for a real stakeholder.

### **Day 8: SQL Subqueries, UNIONs & Query Automation**
**Focus:** Subqueries in `WHERE`/`HAVING`; `UNION` vs `UNION ALL`; basic query optimization (indexing concepts)  
**Practice Exercise:**  
1. Write a query to find employees who earn more than the average salary (use a subquery).  
2. Create two separate result sets (e.g., employees in ‘HR’ and employees in ‘Engineering’) and combine them using `UNION` (remove duplicates) and `UNION ALL` (keep duplicates).  
3. Optimize a slow query conceptually: explain why `SELECT *` on large tables is costly, and suggest selecting only needed columns.  
**🔍 Tip:** `UNION` is essential for combining datasets from different tables/sources without duplicates.

### **Day 9: EDA Fundamentals – Descriptive Statistics & Visualization**
**Focus:** Distributions, central tendency, spread; matplotlib/seaborn intro; histograms, boxplots  
**Practice Exercise:**  
1. Using your cleaned Pandas DataFrame from Day 3–4, generate descriptive statistics with `.describe()`.  
2. Plot a histogram of a numeric column using `.hist()` or seaborn `displot`.  
3. Create a boxplot to visualize distribution and spot outliers for the same column.  
4. Add titles, axis labels, and a color palette to make the plot presentation-ready.  
**🔍 Tip:** Always label your axes and add a title; a naked plot is hard to interpret in reports.

### **Day 10: EDA – Correlation, Relationships & Insight Generation**
**Focus:** Correlation matrix, scatter plots, identifying linear relationships; writing 2–3 insight sentences  
**Practice Exercise:**  
1. Compute the correlation matrix for all numeric columns; annotate a heatmap using seaborn.  
2. Plot a scatter plot between two columns; add a regression line (`np.polyfit` or seaborn `regplot`).  
3. Write 3 brief business insights: e.g., “Column A shows a strong positive correlation with Column B, suggesting …”  
**🔍 Tip:** Correlation ≠ causation; practice framing findings cautiously.

### **Day 11: Basic Statistical Hypothesis Testing (Part 1 – t-Tests)**
**Focus:** Null/alternative hypotheses; one-sample & two-sample t-tests; p-value interpretation; using `scipy.stats`  
**Practice Exercise:**  
1. Generate two random samples from normal distributions (different means) using `np.random.normal`.  
2. Perform a two-sample t-test using `scipy.stats.ttest_ind`; note the p-value and interpret at α=0.05.  
3. Perform a one-sample t-test: test if the mean of a sample differs from a known population mean (e.g., 50).  
4. Write a sentence: “Since p > 0.05, we fail to reject the null hypothesis; there’s no statistically significant difference between …”  
**🔍 Tip:** t-tests are the most common hypothesis test in analyst interviews; understand when to use them.

### **Day 12: Excel – Pivot Tables for Summarization**
**Focus:** Building Pivot Tables; rows, columns, values; value field settings (sum, count, average); slicers  
**Practice Exercise:**  
1. Take a clean CSV (or use the dataset from Day 3–4); import into Excel.  
2. Insert a Pivot Table; put ‘Department’ in Rows, ‘Salary’ in Values (set to Sum).  
3. Add ‘Gender’ to Columns to compare salaries side-by-side.  
4. Use a Slicer to filter the Pivot Table dynamically for a specific department.  
**🔍 Tip:** Pivot Tables are the fastest way to summarize >10k rows without coding; employers love this skill.

### **Day 13: Excel – VLOOKUP / XLOOKUP & Data Matching**
**Focus:** Vertical lookup basics; `XLOOKUP` (newer, more flexible); handling #N/A errors; two-way lookups  
**Practice Exercise:**  
1. Create two tables: one with `[Employee ID, Name]` and another with `[Employee ID, Department]`.  
2. Use `VLOOKUP` (or `XLOOKUP`) to pull the Department name into the first table based on Employee ID.  
3. Intentionally break the lookup (e.g., mismatched ID); use `IFERROR` to display “Not Found” instead of an error.  
4. Practice a two-way lookup: match both Row and Column headers using `INDEX-MATCH` or `XLOOKUP` with two criteria.  
**🔍 Tip:** `XLOOKUP` is Microsoft’s modern replacement; learn both but prioritize `XLOOKUP` for new workbooks.

### **Day 14: Capstone Mini-Project – End-to-End Analysis**
**Focus:** Integrate Python/Pandas, SQL, EDA, and Excel insights on one dataset; produce a 1-page “insights summary”  
**Practice Exercise:**  
1. Choose one dataset (e.g., a Kaggle dataset, or the combined CSV you’ve been cleaning).  
2. **Python:** Load, clean, transform (merge, pivot, handle missing values).  
3. **EDA:** Generate descriptive stats, at least 2 visualizations, and compute one correlation.  
4. **Statistics:** Perform a t-test or chi-square test (choose based on data type); interpret the result.  
5. **Excel:** Export the cleaned DataFrame to CSV; open in Excel; create one Pivot Table and one chart summarizing a key metric.  
6. **Deliverable:** Write 3–4 bullet-point insights (what the data tells us, any outliers, statistical test result, business implication). Save as a PDF or Markdown note.  
**🔍 Tip:** This mimics a take-home assignment or interview task. Focus on clarity, not perfection.

---

### 📦 Post-Plan & Resources
- **Daily:** Spend the last 15–30 minutes reviewing what you learned; jot 1 thing you’ll remember/use in an interview.  
- **Resources:**  
  - Python/Pandas: freeCodeCamp Pandas tutorial; Pandas Cookbook (specific problems)  
  - SQL: Mode Analytics SQL Tutorial; Practice on [SQLZoo](https://sqlzoo.net/) or [Mode’s practice DB]  
  - EDA/Stats: Coursera “Data Analysis” week 2–3; “Statistics for Data Analysts” (free audit)  
  - Excel: Excel’s own “Pivot Table” and “XLOOKUP” guided tutorials  
- **Weekly Check-in:** After Day 7, assess which topics need an extra hour; after Day 14, decide if you want to explore Power BI/Tableau lightly or move to interview prep.  

**💡 Remember:** Consistency > intensity. 2 hours daily for 14 days will outpace 14 hours in one weekend. Keep showing up, code/run daily, and you’ll close the gaps with confidence. Good luck, Riya! 🚀