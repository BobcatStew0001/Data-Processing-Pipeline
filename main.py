import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from pipeline import DataPipeline

csv_path = Path("data/messy_employee_survey.csv")
pipeline = DataPipeline("data/messy_employee_survey.csv")
pipeline.clean()



