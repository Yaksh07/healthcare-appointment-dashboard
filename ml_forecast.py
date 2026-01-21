import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX
import plotly.express as px

def forecast_plot(forecast_df):
    fig = px.line(
        forecast_df,
        x="date",
        y="predicted_appointments",
        title="Next 30 Days Appointment Forecast"
    )
    return fig


def prepare_time_series(df):
    """
    Aggregate daily patient counts
    """
    ts = (
        df.groupby("visit_date")["patient_id"]
        .nunique()
        .reset_index()
        .rename(columns={"patient_id": "daily_patients"})
        .set_index("visit_date")
        .asfreq("D")
        .fillna(0)
    )
    return ts


def train_sarimax(ts):
    """
    Train SARIMAX model
    """
    model = SARIMAX(
        ts,
        order=(1, 1, 1),
        seasonal_order=(1, 1, 1, 7),
        enforce_stationarity=False,
        enforce_invertibility=False
    )
    results = model.fit(disp=False)
    return results


def forecast_next_30_days(model):
    """
    Forecast next 30 days
    """
    forecast = model.get_forecast(steps=30)
    forecast_df = forecast.predicted_mean.reset_index()
    forecast_df.columns = ["date", "predicted_appointments"]
    return forecast_df


def generate_monthly_forecast(df):
    """
    Full pipeline
    """
    ts = prepare_time_series(df)
    model = train_sarimax(ts)
    forecast_df = forecast_next_30_days(model)
    return forecast_df
