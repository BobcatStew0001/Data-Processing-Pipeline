"""Verification script for DataPipeline. Run with: python test_pipeline.py"""

from pathlib import Path

import pandas as pd

from pipeline import DataPipeline

pipeline = DataPipeline("data/messy_employee_survey.csv")

# ----------------------------------------------------------------------
# Verification helpers
# ----------------------------------------------------------------------

results = []  # (label, passed) for the final summary


def check(label, condition):
    """Record and print one PASS/FAIL line without stopping the script."""
    results.append((label, bool(condition)))
    print(f"  [{'PASS' if condition else 'FAIL'}] {label}")


# ----------------------------------------------------------------------
# clean()
# ----------------------------------------------------------------------

returned = pipeline.clean()
df = pipeline.df

print("\n=== Verifying clean() ===")
check("clean() returns the pipeline (chainable)", returned is pipeline)
check("No duplicate employee_id values", not df["employee_id"].duplicated().any())
check("Departments are standardized",
      set(df["department"]) <= {"Engineering", "Finance", "Marketing", "Human Resources", "Sales"})
check("Offices are standardized",
      set(df["office_location"]) <= {"New York", "Seattle", "Chicago", "Remote", "Austin"})
check("Salary is numeric", pd.api.types.is_numeric_dtype(df["salary"]))
check("No negative salaries", (df["salary"] >= 0).all())
check("No missing salaries", df["salary"].notnull().all())
check("Satisfaction scores within 1-10 (NaN allowed)",
      df["satisfaction_score"].dropna().between(DataPipeline.SATISFACTION_MIN,
                                                DataPipeline.SATISFACTION_MAX).all())
check("Experience within 0-50 (NaN allowed)",
      df["years_experience"].dropna().between(0, DataPipeline.EXPERIENCE_MAX).all())
check("survey_date is datetime", pd.api.types.is_datetime64_any_dtype(df["survey_date"]))
check("No missing comments", df["comments"].notnull().all())
check("Raw data left untouched", len(pipeline.df_raw) >= len(df))

# ----------------------------------------------------------------------
# analyze()
# ----------------------------------------------------------------------

print("\n=== Verifying analyze() ===")
if hasattr(pipeline, "analyze"):
    results_dict = pipeline.analyze()
    check("analyze() returns a dictionary", isinstance(results_dict, dict))
    required_keys = {
        "avg_salary_by_department",
        "avg_satisfaction_by_department",
        "headcount_by_office",
        "experience_salary_correlation",
    }
    check("All required analysis keys present", required_keys <= results_dict.keys())
    check("Headcount totals match cleaned rows",
          sum(results_dict["headcount_by_office"].values()) == len(df))
    check("Correlation is between -1 and 1",
          -1 <= results_dict["experience_salary_correlation"] <= 1)
    for key, value in results_dict.items():
        print(f"    {key}: {value}")
else:
    check("analyze() exists as a DataPipeline method", False)

# ----------------------------------------------------------------------
# visualize()
# ----------------------------------------------------------------------

print("\n=== Verifying visualize() ===")
chart_path = Path("output/charts.png")
chart_path.unlink(missing_ok=True)  # Remove an old file so the check is real
returned = pipeline.visualize(chart_path)
check("visualize() returns the pipeline (chainable)", returned is pipeline)
check("charts.png was created", chart_path.exists() and chart_path.stat().st_size > 0)

# ----------------------------------------------------------------------
# Summary
# ----------------------------------------------------------------------

passed = sum(ok for _, ok in results)
print(f"\n{passed}/{len(results)} checks passed")