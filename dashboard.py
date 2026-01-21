from flask import Blueprint, render_template, session, redirect, url_for, request
from data_loader import load_data
from ml_forecast import generate_monthly_forecast, forecast_plot
import plotly.express as px
import pandas as pd

dashboard_bp = Blueprint("dashboard", __name__)

@dashboard_bp.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "username" not in session:
        return redirect(url_for("auth.login"))

    df = load_data()

    role = session.get("role")
    username = session.get("username")

    # -------------------------
    # ROLE-BASED FILTERING
    # -------------------------
    if role == "Doctor":
        df = df[df["doctor_name"] == username]

    # -------------------------
    # USER FILTERS
    # -------------------------
    selected_clinic = request.form.get("clinic")
    selected_doctor = request.form.get("doctor")
    start_date = request.form.get("start_date")
    end_date = request.form.get("end_date")

    if selected_clinic and selected_clinic != "All":
        df = df[df["clinic_name"] == selected_clinic]

    if selected_doctor and selected_doctor != "All":
        df = df[df["doctor_name"] == selected_doctor]

    if start_date:
        df = df[df["visit_date"] >= start_date]

    if end_date:
        df = df[df["visit_date"] <= end_date]

    # -------------------------
    # KPIs
    # -------------------------
    total_patients = df["patient_id"].nunique()

    avg_waiting_time = round(df["waiting_time_minutes"].mean(), 2) if not df.empty else 0

    if not df["last_7_days_avg_patients"].dropna().empty:
        next_day_prediction = int(df["last_7_days_avg_patients"].dropna().iloc[-1])
    else:
        next_day_prediction = int(df["daily_patient_count"].mean()) if not df.empty else 0

    clinic_utilization = (
        round(
            (df["appointments_scheduled"].sum() /
             df["doctor_available_count"].sum()) * 100,
            2
        )
        if df["doctor_available_count"].sum() > 0
        else 0
    )

    # -------------------------
    # CHARTS (2 × 3 GRID)
    # -------------------------
    disease_counts = df["disease_category"].value_counts().reset_index()
    disease_counts.columns = ["disease_category", "count"]
    fig_disease = px.bar(
        disease_counts, x="count", y="disease_category",
        orientation="h", title="Top Disease Categories", text="count"
    )

    avg_wait = df["waiting_time_minutes"].mean()
    fig_waiting = px.histogram(
        df, x="waiting_time_minutes", nbins=20,
        title="Waiting Time Distribution"
    )
    fig_waiting.add_vline(
        x=avg_wait, line_dash="dash", line_color="red",
        annotation_text=f"Avg: {avg_wait:.1f} min"
    )

    heat = df.groupby(["day_name", "visit_hour"]).size().reset_index(name="count")
    fig_heatmap = px.density_heatmap(
        heat, x="visit_hour", y="day_name", z="count",
        title="Patient Volume Heatmap (Day vs Hour)",
        color_continuous_scale="Blues"
    )

    df["age_group"] = pd.cut(
        df["age"],
        bins=[0, 18, 30, 45, 60, 120],
        labels=["0–18", "19–30", "31–45", "46–60", "60+"]
    )
    age_dist = df["age_group"].value_counts().sort_index().reset_index()
    age_dist.columns = ["age_group", "count"]
    fig_age = px.bar(
        age_dist, x="age_group", y="count",
        title="Patient Age Distribution", text="count"
    )

    fig_gender = px.pie(
        df, names="gender", hole=0.45,
        title="Gender Distribution"
    )

    severity = df["severity_level"].value_counts().sort_index().reset_index()
    severity.columns = ["severity_level", "count"]
    fig_severity = px.bar(
        severity, x="severity_level", y="count",
        title="Condition Severity", text="count"
    )

    # -------------------------
    # ML FORECAST (NEXT 30 DAYS)
    # -------------------------
    forecast_df = generate_monthly_forecast(df)
    forecast_fig = forecast_plot(forecast_df)

    # -------------------------
    # FILTER OPTIONS
    # -------------------------
    clinics = sorted(df["clinic_name"].dropna().unique())
    doctors = sorted(df["doctor_name"].dropna().unique())

    return render_template(
        "dashboard.html",
        username=username,
        role=role,
        clinics=clinics,
        doctors=doctors,
        selected_clinic=selected_clinic,
        selected_doctor=selected_doctor,
        start_date=start_date,
        end_date=end_date,
        total_patients=total_patients,
        avg_waiting_time=avg_waiting_time,
        next_day_prediction=next_day_prediction,
        clinic_utilization=clinic_utilization,
        disease_chart=fig_disease.to_html(full_html=False),
        waiting_chart=fig_waiting.to_html(full_html=False),
        heatmap_chart=fig_heatmap.to_html(full_html=False),
        age_chart=fig_age.to_html(full_html=False),
        gender_chart=fig_gender.to_html(full_html=False),
        severity_chart=fig_severity.to_html(full_html=False),
        monthly_forecast_chart=forecast_fig.to_html(full_html=False),
    )
