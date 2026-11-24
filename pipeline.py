import pandas as pd

class DataPipeline:
    """Loads and Manages Data in the Employee Survey"""
    def __init__(self, csv_path):
        self.csv_path = csv_path
        self.cleaning_log = {}
        try:
            self.df = pd.read_csv(csv_path)
        except FileNotFoundError:
            print(f"Error: {csv_path} is not found")
            raise # Stop the pipeline. no data nothing to process.
        except pd.errors.EmptyDataError:
            print(f"Error: {csv_path} is empty")
            raise
        else:
            print(f"Successfully loaded {len(self.df)} records from {csv_path}")
            self.df_raw = self.df.copy() # Keep raw data for before/after comparison