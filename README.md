# Northeast TN Econ Data — Power BI Fetcher

Fetches economic data for the 8 Northeast Tennessee counties from the [FRED API](https://fred.stlouisfed.org/) and merges it with TN Department of Revenue monthly tax collection data, producing an Excel file ready for Power BI.

## Setup

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Configure environment variables**

Create a `.env` file in the project root (or copy and edit the existing one):

```env
FRED_API_KEY="your_key_here"
FRED_BASE_REQUEST_URL="https://api.stlouisfed.org/fred/"
FRED_OBSERVATIONS_ENDPOINT="series/observations"

FRED_EXCEL_FILE_NAME="FRED_County_Metrics"
TN_DEPT_REVENUE_MONTHLY_TAX_EXCEL_FILE_NAME="TN_Monthly_Tax_Collection_By_County"
FINAL_OUTPUT_FILENAME="NortheastTN_Metrics_ALL"
```

A FRED API key can be obtained for free at https://fred.stlouisfed.org/docs/api/api_key.html

## CLI Usage

```bash
python cli.py <command> [options]
```

### Commands

#### `fetch` — Download latest FRED data

Preloads any existing data from disk, then fetches all missing observations up to the end of last month.

```bash
python cli.py fetch
python cli.py fetch --start-year 2020
```

| Option | Default | Description |
|---|---|---|
| `--start-year` | 7 years ago | Earliest year to include |

Output: `data/FRED_County_Metrics.xlsx` (per-series sheets) and `data/FRED_County_Metrics_Merged.xlsx`

---

#### `import-tax` — Import TN Monthly Tax CSV

Transforms a CSV downloaded from the [TN Dept of Revenue dashboard](https://www.tn.gov/revenue/tax-resources/tax-collections-information/tax-collections-dashboards/monthly-tax-collection-by-county.html) and saves it to disk.

```bash
python cli.py import-tax path/to/taxes.csv
python cli.py import-tax path/to/taxes.csv --start-year 2020
```

| Argument | Description |
|---|---|
| `tax_file` | Path to the downloaded TN Monthly Tax CSV |
| `--start-year` | Earliest year to include (default: 7 years ago) |

Output: `data/TN_Monthly_Tax_Collection_By_County.xlsx`

---

#### `merge` — Merge sources into final Power BI file

Merges the saved FRED and TN tax Excel files into a single output file. Both datasets must already be saved to disk (run `fetch` and `import-tax` first).

```bash
python cli.py merge
```

Output: `data/NortheastTN_Metrics_ALL.xlsx`

---

#### `run-all` — Run all three steps in sequence

Convenience command that runs `fetch`, `import-tax`, and `merge` in one go.

```bash
python cli.py run-all path/to/taxes.csv
python cli.py run-all path/to/taxes.csv --start-year 2020
```

---

## GUI Usage

The original tkinter GUI is still available:

```bash
python PowerBIDataLoader.py
```

## Output Files

All output files are written to the `data/` directory (created automatically).

| File | Description |
|---|---|
| `FRED_County_Metrics.xlsx` | Raw FRED data, one sheet per series |
| `FRED_County_Metrics_Merged.xlsx` | FRED data merged across all series |
| `TN_Monthly_Tax_Collection_By_County.xlsx` | Transformed TN tax data |
| `NortheastTN_Metrics_ALL.xlsx` | Final merged file for Power BI |

## FRED Series Tracked

All series are tracked at the county level for Carter, Greene, Hancock, Hawkins, Johnson, Sullivan, Unicoi, and Washington counties.

| Series | Description |
|---|---|
| Unemployment Rate (%) | Monthly unemployment rate |
| Unemployment | Unemployed persons count |
| Employment | Employed persons count |
| Labor Force | Total labor force count |
