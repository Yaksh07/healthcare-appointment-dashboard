import pandas as pd

def load_data():
    df = pd.read_excel(
        "patient_visits_dummy.xlsx",
        parse_dates=["visit_date", "check_in_time"]
    )

    df["day_name"] = df["visit_date"].dt.day_name()
    df["visit_hour"] = df["check_in_time"].dt.hour

    return df
