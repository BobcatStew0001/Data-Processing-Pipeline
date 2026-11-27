import pandas as pd
from pipeline import DataPipeline

data_pipeline = DataPipeline("data/messy_employee_survey.csv")
data = data_pipeline.df
pd.set_option('display.max_columns', None)
pd.set_option("display.width", 200)          # characters per line before wrapping
pd.set_option("display.max_colwidth", 40)    # trim long text, like comments

text_cols = ["name", "department", "office_location", "survey_date", "comments"]
data[text_cols] = data[text_cols].apply(lambda col: col.str.strip().str.lower())
office_fixes = {"atx": "austin", "austin, tx": "austin", "chi": "chicago", "nyc":"new york", "sea": "seattle", "work from home": "remote"}
dept_fixes = {"h.r.":"human resources", "hr": "human resources", "fin": "finance","eng":"engineering", "mktg":"marketing"}

data['department'] = data['department'].replace(dept_fixes)
data['office_location'] = data['office_location'].replace(office_fixes)
titled_cols = ["name", "department", "office_location"]
data[titled_cols] = data[titled_cols].apply(lambda col: col.str.title())

data['comments'] = data['comments'].str.capitalize()

data['salary'] = data['salary'].astype(str)
data['salary'] = data['salary'].str.replace(r"[$,]", "", regex=True)
data['salary'] = pd.to_numeric(data["salary"], errors='coerce')
data['salary'] = data['salary'].abs()  # Removed the 10 negative salaries

too_low = data["satisfaction_score"] < 1
too_high = data["satisfaction_score"] > 10
data["satisfaction_score"] = data["satisfaction_score"].mask(too_low | too_high)

too_old = data["years_experience"] > 50

data["years_experience"] = data["years_experience"].mask(too_old)


dupes = data[data["employee_id"].duplicated(keep=False)]
data = data.drop_duplicates(subset='employee_id', keep='first')


us_date = pd.to_datetime(data['survey_date'], format = "%m/%d/%Y", errors="coerce")
iso_date = pd.to_datetime(data['survey_date'], format = "%Y-%m-%d", errors="coerce")
dash_date = pd.to_datetime(data['survey_date'], format = "%d-%m-%Y", errors="coerce")
data['survey_date'] = iso_date.fillna(dash_date).fillna(us_date)

data['comments'] = data['comments'].fillna('No comments')
salary_median = data.groupby('department')['salary'].transform('median')
data['salary'] = data['salary'].fillna(salary_median)
print(data.isnull().sum())
