import pandas as pd
from pipeline import DataPipeline

data_pipeline = DataPipeline("data/messy_employee_survey.csv")
data = data_pipeline.df
pd.set_option('display.max_columns', None)
# print(data.head())
pd.set_option("display.width", 200)          # characters per line before wrapping
pd.set_option("display.max_colwidth", 40)    # trim long text, like comments
# print("\n---Data Types---")
# print(data.dtypes)
# print("\n---Data Shape---")
# print(data.isnull().sum())
# print("\n---Dept Counts---")
# print(data["department"].value_counts())
# print("\n---Office Loc. Counts---")
# print(data["office_location"].value_counts())

# print(data["office_location"].value_counts())
# print(data["department"].value_counts())
# print(data[text_cols].head(10))
# print(data[text_cols].describe())


text_cols = ["name", "department", "office_location", "survey_date", "comments"]
data[text_cols] = data[text_cols].apply(lambda col: col.str.strip().str.lower())
office_fixes = {"atx": "austin", "austin, tx": "austin", "chi": "chicago", "nyc":"new york", "sea": "seattle", "work from home": "remote"}
dept_fixes = {"h.r.":"human resources", "hr": "human resources", "fin": "finance","eng":"engineering", "mktg":"marketing"}
data['department'] = data['department'].replace(dept_fixes)
data['office_location'] = data['office_location'].replace(office_fixes)
titled_cols = ["name", "department", "office_location"]
data[titled_cols] = data[titled_cols].apply(lambda col: col.str.title())
data['comments'] = data['comments'].str.capitalize()
print(data.head(10))


