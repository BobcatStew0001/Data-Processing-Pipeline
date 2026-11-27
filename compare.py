import sys

import pandas as pd

from pipeline import DataPipeline

CATEGORY_COLS = ["department", "office_location"]  # Few unique values: show the mapping


def build_comparison(pipeline, column):
    """Return a before/after DataFrame for rows that survived cleaning."""
    return pd.DataFrame({
        "before": pipeline.df_raw.loc[pipeline.df.index, column],  # Align raw rows to cleaned rows
        "after": pipeline.df[column],
    })


def show_changes(comparison, column, limit=15):
    """Print only the rows whose value changed during cleaning."""
    changed = comparison[comparison["before"].astype(str) != comparison["after"].astype(str)]
    print(f"\n=== {column}: {len(changed)} of {len(comparison)} rows changed ===")
    print(changed.head(limit).to_string())


def show_mapping(comparison, column):
    """Print every raw spelling and the standard name it became."""
    print(f"\n=== {column}: raw value -> cleaned value (count) ===")
    print(comparison.value_counts().sort_index().to_string())


def main():
    column = sys.argv[1] if len(sys.argv) > 1 else "salary"

    try:
        pipeline = DataPipeline("data/messy_employee_survey.csv").clean()
    except (FileNotFoundError, ValueError):
        print("Could not load the data.")
        return

    if column not in pipeline.df.columns:
        print(f"Unknown column '{column}'. Choose from: {', '.join(pipeline.df.columns)}")
        return

    comparison = build_comparison(pipeline, column)
    if column in CATEGORY_COLS:
        show_mapping(comparison, column)
    else:
        show_changes(comparison, column)


if __name__ == "__main__":
    main()
