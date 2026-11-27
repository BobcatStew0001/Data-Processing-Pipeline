from pipeline import DataPipeline

def main():
    """Run the employee survey pipeline and print the results."""
    try:
        pipeline = DataPipeline("data/messy_employee_survey.csv")  # load the raw CSV
    except (FileNotFoundError, ValueError):
        # __init__ already printed the specific error; EmptyDataError is a ValueError
        print("Pipeline stopped: could not load the data.")
        return

    results = pipeline.run()   # clean -> analyze -> visualize -> export

    print("\n=== Analysis Results ===")
    for key, value in results.items():
        label = key.replace("_", " ").capitalize()   # "avg_salary_by_department" -> "Avg salary by department"
        print(f"{label}: {value}")


if __name__ == "__main__":
    main()

