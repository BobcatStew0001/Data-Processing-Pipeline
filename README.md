# Employee Survey Data Pipeline

A reusable `DataPipeline` class that cleans a messy employee survey CSV, analyzes it,
charts it, and exports the cleaned data.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## Usage

```bash
python main.py            # run the full pipeline
python test_pipeline.py   # run the verification checks
```

Outputs:
- `output/clean_data.csv` - cleaned data
- `output/charts.png` - average salary by department (bar) + satisfaction distribution (histogram)
- Cleaning summary and analysis results printed to the terminal

## Pipeline steps

`run()` executes `clean() -> analyze() -> visualize() -> export()`.
`clean()`, `visualize()` and `export()` return `self` so they can be chained.

### Cleaning

| Step | What it does |
|------|--------------|
| Duplicates | Drops repeated `employee_id` rows, keeping the first |
| Text | Strips whitespace, lowercases for matching, then title-cases names/categories |
| Departments | Maps `HR`, `H.R.`, `Eng`, `Fin`, `Mktg` to standard names |
| Offices | Maps `NYC`, `ATX`, `Austin, TX`, `CHI`, `SEA`, `Work From Home` to standard names |
| Salary | Removes `$` and commas, converts to numbers; negatives treated as sign typos (`abs`) |
| Invalid values | Satisfaction outside 1-10 and experience outside 0-50 set to NaN |
| Dates | Parses `YYYY-MM-DD`, `DD-MM-YYYY` and `MM/DD/YYYY` into datetimes |

### Missing-value strategy

| Column | Strategy | Why |
|--------|----------|-----|
| `salary` | Fill with department median | Pay differs by department; the median isn't skewed by outliers |
| `comments` | Fill with `"No comments"` | Text only, not used in calculations |
| `years_experience` | Leave as NaN | `mean()` and `corr()` skip NaN; guessed values would distort results |
| `satisfaction_score` | Leave as NaN | Same reason: a fake score would bias department averages |

### Analysis

- Average salary by department
- Average satisfaction by department
- Headcount by office location
- Correlation between years of experience and salary
- Extra insight: average satisfaction by office and the most satisfied office

## Error handling

- Missing or empty CSV: clear message, pipeline stops cleanly
- Unreadable salaries / unparseable dates: warning printed, value set to NaN/NaT
- Chart and CSV saving: `OSError` caught and reported instead of crashing
