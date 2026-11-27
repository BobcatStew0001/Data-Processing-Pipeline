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