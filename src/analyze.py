"""Exploratory analysis and Welch's t-test for the Zuber Chicago project."""

from pathlib import Path
import math

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
REPORTS_DIR = ROOT_DIR / "reports"
TABLES_DIR = REPORTS_DIR / "tables"
FIGURES_DIR = REPORTS_DIR / "figures"

RESULT_01 = "project_sql_result_01.csv"
RESULT_04 = "project_sql_result_04.csv"
RESULT_07 = "project_sql_result_07.csv"


def load_csv(filename: str, required_columns: set[str]) -> pd.DataFrame:
    """Load a project export and validate the expected column names."""
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Missing input file: {path}\n"
            "Place the three project_sql_result_*.csv files in the data/ directory. "
            "See data/README.md for the expected schema."
        )

    frame = pd.read_csv(path)
    missing = required_columns.difference(frame.columns)
    if missing:
        raise ValueError(
            f"{filename} is missing required columns: {', '.join(sorted(missing))}"
        )
    return frame


def prepare_weather_data(weather_data: pd.DataFrame) -> pd.DataFrame:
    """Validate, normalize and limit trip records to Saturdays."""
    required = {"start_ts", "weather_conditions", "duration_seconds"}
    missing = required.difference(weather_data.columns)
    if missing:
        raise ValueError(
            "Weather dataset is missing required columns: "
            + ", ".join(sorted(missing))
        )

    frame = weather_data.copy()
    frame["start_ts"] = pd.to_datetime(frame["start_ts"], errors="coerce")
    frame["duration_seconds"] = pd.to_numeric(
        frame["duration_seconds"], errors="coerce"
    )
    frame["weather_conditions"] = (
        frame["weather_conditions"].astype("string").str.strip().str.title()
    )

    frame = frame.dropna(
        subset=["start_ts", "duration_seconds", "weather_conditions"]
    )
    frame = frame[frame["duration_seconds"] > 0]
    frame = frame[frame["start_ts"].dt.day_of_week == 5]
    frame = frame[frame["weather_conditions"].isin(["Good", "Bad"])]

    if frame.empty:
        raise ValueError(
            "No valid Saturday records remain after validating dates, durations, "
            "and Good/Bad weather labels."
        )
    return frame.reset_index(drop=True)


def welch_weather_test(
    weather_data: pd.DataFrame, alpha: float = 0.05
) -> tuple[dict[str, float | int | bool | str], pd.DataFrame]:
    """Run a two-sided Welch t-test and return metrics plus group summaries.

    H0: mean duration under Good weather equals mean duration under Bad weather.
    H1: the two population means differ.
    """
    if not 0 < alpha < 1:
        raise ValueError("alpha must be between 0 and 1.")

    frame = prepare_weather_data(weather_data)
    good = frame.loc[
        frame["weather_conditions"] == "Good", "duration_seconds"
    ].to_numpy(dtype=float)
    bad = frame.loc[
        frame["weather_conditions"] == "Bad", "duration_seconds"
    ].to_numpy(dtype=float)

    if len(good) < 2 or len(bad) < 2:
        raise ValueError(
            "At least two valid Saturday trips are required in each weather group."
        )

    test_result = stats.ttest_ind(bad, good, equal_var=False, alternative="two-sided")

    good_variance = float(np.var(good, ddof=1))
    bad_variance = float(np.var(bad, ddof=1))
    standard_error_squared = bad_variance / len(bad) + good_variance / len(good)
    standard_error = math.sqrt(standard_error_squared)

    denominator = (
        (bad_variance / len(bad)) ** 2 / (len(bad) - 1)
        + (good_variance / len(good)) ** 2 / (len(good) - 1)
    )
    degrees_freedom = (
        standard_error_squared ** 2 / denominator
        if denominator > 0
        else float("nan")
    )
    critical_value = stats.t.ppf(1 - alpha / 2, degrees_freedom)
    mean_difference = float(np.mean(bad) - np.mean(good))
    ci_low = mean_difference - float(critical_value) * standard_error
    ci_high = mean_difference + float(critical_value) * standard_error
    p_value = float(test_result.pvalue)

    metrics: dict[str, float | int | bool | str] = {
        "alpha": float(alpha),
        "n_good": int(len(good)),
        "n_bad": int(len(bad)),
        "mean_good_seconds": float(np.mean(good)),
        "mean_bad_seconds": float(np.mean(bad)),
        "mean_difference_bad_minus_good_seconds": mean_difference,
        "t_statistic": float(test_result.statistic),
        "p_value": p_value,
        "welch_degrees_freedom": float(degrees_freedom),
        "ci95_low_seconds": float(ci_low),
        "ci95_high_seconds": float(ci_high),
        "reject_null": bool(p_value < alpha),
        "decision": (
            "Reject H0: evidence of a difference in mean ride duration."
            if p_value < alpha
            else "Do not reject H0: insufficient evidence of a difference in mean ride duration."
        ),
    }

    group_summary = (
        frame.groupby("weather_conditions")["duration_seconds"]
        .agg(["count", "mean", "median", "std"])
        .reindex(["Good", "Bad"])
        .rename(
            columns={
                "count": "trips",
                "mean": "mean_duration_seconds",
                "median": "median_duration_seconds",
                "std": "std_duration_seconds",
            }
        )
    )
    return metrics, group_summary


def save_company_chart(company_data: pd.DataFrame) -> pd.DataFrame:
    """Save a horizontal bar chart and return the top ten companies."""
    frame = company_data.copy()
    frame["trips_amount"] = pd.to_numeric(frame["trips_amount"], errors="coerce")
    frame = frame.dropna(subset=["company_name", "trips_amount"])
    top_ten = frame.sort_values("trips_amount", ascending=False).head(10)

    if top_ten.empty:
        raise ValueError("No valid company trip-count records are available.")

    plot_data = top_ten.sort_values("trips_amount")
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.barh(plot_data["company_name"], plot_data["trips_amount"])
    ax.set_title("Top 10 taxi companies by number of trips")
    ax.set_xlabel("Number of trips")
    ax.set_ylabel("Taxi company")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "top_taxi_companies.png", dpi=160)
    plt.close(fig)
    return top_ten


def save_neighborhood_chart(neighborhood_data: pd.DataFrame) -> pd.DataFrame:
    """Save a horizontal bar chart and return the top ten neighborhoods."""
    frame = neighborhood_data.copy()
    frame["average_trips"] = pd.to_numeric(
        frame["average_trips"], errors="coerce"
    )
    frame = frame.dropna(subset=["dropoff_location_name", "average_trips"])
    top_ten = frame.sort_values("average_trips", ascending=False).head(10)

    if top_ten.empty:
        raise ValueError("No valid neighborhood average records are available.")

    plot_data = top_ten.sort_values("average_trips")
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.barh(plot_data["dropoff_location_name"], plot_data["average_trips"])
    ax.set_title("Top 10 neighborhoods by average daily drop-offs")
    ax.set_xlabel("Average trips per day")
    ax.set_ylabel("Drop-off neighborhood")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "top_dropoff_neighborhoods.png", dpi=160)
    plt.close(fig)
    return top_ten


def save_weather_chart(weather_data: pd.DataFrame) -> None:
    """Save a boxplot comparing Saturday trip durations by weather group."""
    frame = prepare_weather_data(weather_data)
    good = frame.loc[
        frame["weather_conditions"] == "Good", "duration_seconds"
    ].to_numpy(dtype=float)
    bad = frame.loc[
        frame["weather_conditions"] == "Bad", "duration_seconds"
    ].to_numpy(dtype=float)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.boxplot([good, bad], showfliers=False)
    ax.set_xticks([1, 2], ["Good", "Bad"])
    ax.set_title("Loop to O'Hare trip duration by Saturday weather")
    ax.set_xlabel("Weather condition")
    ax.set_ylabel("Trip duration (seconds)")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "duration_by_weather.png", dpi=160)
    plt.close(fig)


def write_hypothesis_report(metrics: dict, group_summary: pd.DataFrame) -> None:
    """Write a compact text report of the hypothesis test."""
    lines = [
        "Zuber Chicago — Welch's independent-samples t-test",
        "",
        "H0: The mean ride duration is the same in Good and Bad weather.",
        "H1: The mean ride duration differs between Good and Bad weather.",
        f"Significance level (alpha): {metrics['alpha']:.3f}",
        "",
        "Descriptive statistics:",
        group_summary.round(2).to_string(),
        "",
        "Test results:",
        f"Good-weather sample size: {metrics['n_good']}",
        f"Bad-weather sample size: {metrics['n_bad']}",
        f"Good-weather mean duration (seconds): {metrics['mean_good_seconds']:.2f}",
        f"Bad-weather mean duration (seconds): {metrics['mean_bad_seconds']:.2f}",
        (
            "Mean difference, Bad minus Good (seconds): "
            f"{metrics['mean_difference_bad_minus_good_seconds']:.2f}"
        ),
        f"Welch t-statistic: {metrics['t_statistic']:.4f}",
        f"Welch degrees of freedom: {metrics['welch_degrees_freedom']:.2f}",
        f"Two-sided p-value: {metrics['p_value']:.6g}",
        (
            "95% CI for mean difference (seconds): "
            f"[{metrics['ci95_low_seconds']:.2f}, "
            f"{metrics['ci95_high_seconds']:.2f}]"
        ),
        "",
        str(metrics["decision"]),
        "",
        "This statistical test evaluates association, not causation.",
    ]
    (REPORTS_DIR / "hypothesis_test_summary.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main() -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    companies = load_csv(
        RESULT_01, {"company_name", "trips_amount"}
    )
    neighborhoods = load_csv(
        RESULT_04, {"dropoff_location_name", "average_trips"}
    )
    weather = load_csv(
        RESULT_07, {"start_ts", "weather_conditions", "duration_seconds"}
    )

    top_companies = save_company_chart(companies)
    top_neighborhoods = save_neighborhood_chart(neighborhoods)
    metrics, group_summary = welch_weather_test(weather)
    save_weather_chart(weather)

    top_companies.to_csv(TABLES_DIR / "top_taxi_companies.csv", index=False)
    top_neighborhoods.to_csv(
        TABLES_DIR / "top_dropoff_neighborhoods.csv", index=False
    )
    group_summary.to_csv(TABLES_DIR / "weather_group_summary.csv")
    pd.DataFrame([metrics]).to_csv(
        TABLES_DIR / "hypothesis_test_results.csv", index=False
    )
    write_hypothesis_report(metrics, group_summary)

    print("\nTop taxi companies:")
    print(top_companies.to_string(index=False))
    print("\nTop drop-off neighborhoods:")
    print(top_neighborhoods.to_string(index=False))
    print("\nWelch t-test:")
    for key, value in metrics.items():
        print(f"{key}: {value}")
    print(f"\nReports saved in: {REPORTS_DIR}")


if __name__ == "__main__":
    main()
