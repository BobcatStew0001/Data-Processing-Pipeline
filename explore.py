import pandas as pd
from pipeline import DataPipeline

data_pipeline = DataPipeline("data/messy_employee_survey.csv")
data = data_pipeline.df
pd.set_option('display.max_columns', None)
print(data.head())

print("\n---Data Types---")
print(data.dtypes)
print("\n---Data Shape---")
print(data.isnull().sum())