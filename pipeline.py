
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


class DataPipeline:
    """A reusable data processing pipeline for the employee survey."""

    # --- Cleaning settings (kept in one place so they're easy to find and change) ---

    # Text columns that get whitespace stripped and lowercased before mapping
    TEXT_COLS = ["name", "department", "office_location", "survey_date", "comments"]

    # Columns displayed as proper names in the final data and charts
    TITLE_COLS = ["name", "department", "office_location"]

    # Lowercase variations -> standard lowercase name (applied after lowercasing)
    DEPT_FIXES = {
        "h.r.": "human resources",
        "hr": "human resources",
        "fin": "finance",
        "eng": "engineering",
        "mktg": "marketing",
    }
    OFFICE_FIXES = {
        "atx": "austin",
        "austin, tx": "austin",
        "chi": "chicago",
        "nyc": "new york",
        "sea": "seattle",
        "work from home": "remote",
    }

    # Chart styling
    CHART_COLOR = "#2a78d6"   # single-series blue
    TEXT_PRIMARY = "#0b0b0b"
    TEXT_SECONDARY = "#52514e"
    GRID_COLOR = "#e4e3df"

    # Valid ranges for numeric columns
    SATISFACTION_MIN = 1
    SATISFACTION_MAX = 10
    EXPERIENCE_MAX = 50

    def __init__(self, csv_path):
        """Load the raw data from a CSV file."""
        self.csv_path = csv_path
        self.cleaning_log = {}
        try:
            self.df = pd.read_csv(csv_path)
        except FileNotFoundError:
            print(f"Error: {csv_path} is not found")
            raise  # Stop the pipeline: no data means nothing to process
        except pd.errors.EmptyDataError:
            print(f"Error: {csv_path} is empty")
            raise
        else:
            print(f"Successfully loaded {len(self.df)} records from {csv_path}")
            self.df_raw = self.df.copy()  # Keep raw data for before/after comparison

    # ------------------------------------------------------------------
    # Cleaning
    # ------------------------------------------------------------------

    def clean(self):
        """Run all cleaning steps in order. Returns self for chaining."""
        self._remove_duplicates()
        self._standardize_text()
        self._normalize_categories()
        self._format_text()
        self._fix_salary()
        self._fix_invalid_values()
        self._convert_dates()
        self._handle_missing_values()
        self._print_cleaning_summary()
        return self

    def _remove_duplicates(self):
        """Drop rows with a repeated employee_id, keeping the first occurrence.

        Note: the repeated IDs in this file belong to different employees (ID collisions).
        Following the spec, the first occurrence is kept; in production these should be
        flagged to the data owner instead of dropped.
        """
        before = len(self.df)
        self.df = self.df.drop_duplicates(subset="employee_id", keep="first")
        self.cleaning_log["duplicates_removed"] = before - len(self.df)

    def _standardize_text(self):
        """Strip whitespace and lowercase text columns so variations can be matched."""
        self.df[self.TEXT_COLS] = self.df[self.TEXT_COLS].apply(
            lambda col: col.str.strip().str.lower()
        )

    def _normalize_categories(self):
        """Map department and office abbreviations to one standard name each."""
        old_dept = self.df["department"].copy()
        self.df["department"] = self.df["department"].replace(self.DEPT_FIXES)
        self.cleaning_log["department_abbreviations_fixed"] = int(
            (old_dept != self.df["department"]).sum()
        )

        old_office = self.df["office_location"].copy()
        self.df["office_location"] = self.df["office_location"].replace(self.OFFICE_FIXES)
        self.cleaning_log["office_abbreviations_fixed"] = int(
            (old_office != self.df["office_location"]).sum()
        )

    def _format_text(self):
        """Title-case names and categories; sentence-case comments."""
        self.df[self.TITLE_COLS] = self.df[self.TITLE_COLS].apply(lambda col: col.str.title())
        self.df["comments"] = self.df["comments"].str.capitalize()

    def _fix_salary(self):
        """Convert salary text like '$87,122.30' to numbers and fix negative values."""
        missing_before = self.df["salary"].isnull().sum()

        cleaned = self.df["salary"].astype(str).str.replace(r"[$,]", "", regex=True)
        self.df["salary"] = pd.to_numeric(cleaned, errors="coerce")

        # Values that existed but couldn't be read as numbers
        unreadable = int(self.df["salary"].isnull().sum() - missing_before)
        self.cleaning_log["salaries_unreadable"] = unreadable
        if unreadable:
            print(f"Warning: {unreadable} salary values could not be read as numbers and were set to NaN")

        # Negative salaries had normal magnitudes, so they're treated as sign typos
        negatives = self.df["salary"] < 0
        self.cleaning_log["negative_salaries_fixed"] = int(negatives.sum())
        self.df["salary"] = self.df["salary"].abs()

    def _fix_invalid_values(self):
        """Set out-of-range satisfaction and experience values to NaN."""
        score = self.df["satisfaction_score"]
        bad_score = (score < self.SATISFACTION_MIN) | (score > self.SATISFACTION_MAX)
        self.cleaning_log["invalid_satisfaction_set_to_nan"] = int(bad_score.sum())
        self.df["satisfaction_score"] = score.mask(bad_score)

        exp = self.df["years_experience"]
        bad_exp = (exp < 0) | (exp > self.EXPERIENCE_MAX)
        self.cleaning_log["invalid_experience_set_to_nan"] = int(bad_exp.sum())
        self.df["years_experience"] = exp.mask(bad_exp)

    def _convert_dates(self):
        """Parse survey_date from its three formats into real datetimes."""
        raw = self.df["survey_date"]
        iso = pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce")   # 2023-06-28
        dash = pd.to_datetime(raw, format="%d-%m-%Y", errors="coerce")  # 22-07-2024 (day first)
        us = pd.to_datetime(raw, format="%m/%d/%Y", errors="coerce")    # 11/15/2024 (month first)
        self.df["survey_date"] = iso.fillna(dash).fillna(us)

        unparsed = int(self.df["survey_date"].isnull().sum())
        self.cleaning_log["dates_unparsed"] = unparsed
        if unparsed:
            print(f"Warning: {unparsed} survey dates matched no known format and were set to NaT")

    def _handle_missing_values(self):
        """Fill or keep missing values, one strategy per column.
        - salary: filled with the department median (pay differs by department;
          median isn't skewed by extreme values)
        - comments: filled with 'No comments' (text only, not used in analysis)
        - years_experience, satisfaction_score: left as NaN on purpose; pandas skips
          NaN in mean() and corr(), so guessed values would only distort results
        """
        salary_missing = int(self.df["salary"].isnull().sum())
        dept_median = self.df.groupby("department")["salary"].transform("median")
        self.df["salary"] = self.df["salary"].fillna(dept_median)
        self.cleaning_log["missing_salaries_filled"] = salary_missing

        comments_missing = int(self.df["comments"].isnull().sum())
        self.df["comments"] = self.df["comments"].fillna("No comments")
        self.cleaning_log["missing_comments_filled"] = comments_missing

        self.cleaning_log["missing_experience_left_nan"] = int(
            self.df["years_experience"].isnull().sum()
        )
        self.cleaning_log["missing_satisfaction_left_nan"] = int(
            self.df["satisfaction_score"].isnull().sum()
        )

    def _print_cleaning_summary(self):
        """Print every count recorded during cleaning."""
        print("\n=== Cleaning Summary ===")
        print(f"Rows: {len(self.df_raw)} -> {len(self.df)}")
        for step, count in self.cleaning_log.items():
            label = step.replace("_", " ").capitalize()
            print(f"  {label}: {count}")

    # ------------------------------------------------------------------
    # Analysis
    # ------------------------------------------------------------------

    def analyze(self):
        """Perform analysis and return a summary dictionary.

        NaN values in satisfaction_score and years_experience are skipped
        automatically by mean() and corr().
        """
        by_dept = self.df.groupby("department")

        avg_salary = by_dept["salary"].mean().round(2).sort_values(ascending=False)
        avg_satisfaction = by_dept["satisfaction_score"].mean().round(2).sort_values(ascending=False)
        headcount = self.df["office_location"].value_counts()
        exp_salary_corr = self.df["years_experience"].corr(self.df["salary"])

        # Additional insight: which office has the happiest employees
        office_satisfaction = (
            self.df.groupby("office_location")["satisfaction_score"]
            .mean().round(2).sort_values(ascending=False)
        )

        self.results = {
            "avg_salary_by_department": avg_salary.to_dict(),
            "avg_satisfaction_by_department": avg_satisfaction.to_dict(),
            "headcount_by_office": headcount.to_dict(),
            "experience_salary_correlation": round(float(exp_salary_corr), 3),
            "avg_satisfaction_by_office": office_satisfaction.to_dict(),
            "most_satisfied_office": office_satisfaction.idxmax(),
        }
        return self.results

    # ------------------------------------------------------------------
    # Visualization
    # ------------------------------------------------------------------

    def visualize(self, output_path="output/charts.png"):
        """Generate and save visualizations. Returns self for chaining.

        Chart 1: bar chart of average salary by department
        Chart 2: histogram of satisfaction scores (1-10)
        """
        if not hasattr(self, "results"):
            self.analyze()  # Charts reuse the analysis numbers

        fig, (ax_bar, ax_hist) = plt.subplots(1, 2, figsize=(13, 5.5))

        # --- Chart 1: average salary by department (highest at top) ---
        salaries = pd.Series(self.results["avg_salary_by_department"]).sort_values()
        bars = ax_bar.barh(salaries.index, salaries.values, color=self.CHART_COLOR, height=0.6)
        ax_bar.bar_label(
            bars, labels=[f"${v / 1000:,.1f}K" for v in salaries.values],
            padding=4, color=self.TEXT_SECONDARY, fontsize=9,
        )
        ax_bar.set_title("Average salary by department", loc="left",
                         color=self.TEXT_PRIMARY, fontsize=12, fontweight="bold")
        ax_bar.xaxis.set_major_formatter(lambda x, _: f"${x / 1000:,.0f}K")
        ax_bar.set_xlim(0, salaries.max() * 1.15)  # Room for the value labels
        ax_bar.grid(axis="x", color=self.GRID_COLOR, linewidth=0.8)

        # --- Chart 2: satisfaction score distribution (one bin per score) ---
        scores = self.df["satisfaction_score"].dropna()
        bins = range(self.SATISFACTION_MIN, self.SATISFACTION_MAX + 2)  # edges 1..11
        ax_hist.hist(scores, bins=bins, align="left", rwidth=0.85, color=self.CHART_COLOR)
        ax_hist.set_xticks(range(self.SATISFACTION_MIN, self.SATISFACTION_MAX + 1))
        ax_hist.set_title(f"Satisfaction score distribution (n={len(scores)})", loc="left",
                          color=self.TEXT_PRIMARY, fontsize=12, fontweight="bold")
        ax_hist.set_xlabel("Satisfaction score", color=self.TEXT_SECONDARY)
        ax_hist.set_ylabel("Employees", color=self.TEXT_SECONDARY)
        ax_hist.yaxis.get_major_locator().set_params(integer=True)  # Whole-number counts only
        ax_hist.grid(axis="y", color=self.GRID_COLOR, linewidth=0.8)

        # Shared recessive styling: grid behind bars, no box, muted ticks
        for ax in (ax_bar, ax_hist):
            ax.set_axisbelow(True)
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.spines["bottom"].set_color(self.GRID_COLOR)
            ax.tick_params(colors=self.TEXT_SECONDARY, length=0)

        fig.tight_layout()

        try:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(output_path, dpi=150)
            print(f"Charts saved to {output_path}")
        except OSError as error:
            print(f"Error: could not save charts to {output_path} ({error})")
        finally:
            plt.close(fig)  # Free memory even if saving failed

        return self

    def export(self, output_path="output/clean_data.csv"):
        """Save the cleaned data to a CSV file. Returns self for chaining."""
        try:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)  # Create output/ if missing
            self.df.to_csv(output_path, index=False)  # index=False: no extra unnamed column
            print(f"Cleaned data saved to {output_path} ({len(self.df)} rows)")
        except OSError as error:
            print(f"Error: could not save data to {output_path} ({error})")
        return self

    def run(self):
        """Run the full pipeline: clean -> analyze -> visualize -> export.
        Returns the analysis results dictionary so main.py can print it."""
        self.clean()  # must run first: every later step needs clean data
        results = self.analyze()  # returns a dict, so it can't be chained
        self.visualize()  # reuses self.results; saves output/charts.png
        self.export()  # saves output/clean_data.csv
        return results
