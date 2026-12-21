import pandas as pd
import pytest

from src.analyze import prepare_weather_data, welch_weather_test


def sample_weather_data() -> pd.DataFrame:
    """Small deterministic fixture for testing, not real project data."""
    return pd.DataFrame(
        {
            "start_ts": [
                "2017-11-04 08:00:00",
                "2017-11-04 09:00:00",
                "2017-11-04 10:00:00",
                "2017-11-04 11:00:00",
                "2017-11-04 12:00:00",
                "2017-11-04 13:00:00",
                "2017-11-04 14:00:00",
                "2017-11-04 15:00:00",
                "2017-11-05 10:00:00",  # Sunday should be excluded.
            ],
            "weather_conditions": [
                "Good",
                "Good",
                "Good",
                "Good",
                "Bad",
                "Bad",
                "Bad",
                "Bad",
                "Good",
            ],
            "duration_seconds": [1800, 1900, 2000, 2100, 2400, 2500, 2600, 2700, 1600],
        }
    )


def test_prepare_weather_data_keeps_saturdays_and_valid_groups():
    cleaned = prepare_weather_data(sample_weather_data())

    assert len(cleaned) == 8
    assert (cleaned["start_ts"].dt.day_of_week == 5).all()
    assert set(cleaned["weather_conditions"]) == {"Good", "Bad"}
    assert (cleaned["duration_seconds"] > 0).all()


def test_welch_weather_test_returns_reproducible_metrics():
    metrics, group_summary = welch_weather_test(sample_weather_data(), alpha=0.05)

    assert metrics["n_good"] == 4
    assert metrics["n_bad"] == 4
    assert metrics["mean_difference_bad_minus_good_seconds"] > 0
    assert 0 <= metrics["p_value"] <= 1
    assert metrics["ci95_low_seconds"] < metrics["ci95_high_seconds"]
    assert list(group_summary.index) == ["Good", "Bad"]


def test_welch_weather_test_rejects_invalid_alpha():
    with pytest.raises(ValueError, match="alpha"):
        welch_weather_test(sample_weather_data(), alpha=1)


def test_welch_weather_test_requires_both_groups():
    only_good = pd.DataFrame(
        {
            "start_ts": [
                "2017-11-04 08:00:00",
                "2017-11-04 09:00:00",
            ],
            "weather_conditions": ["Good", "Good"],
            "duration_seconds": [1800, 2000],
        }
    )

    with pytest.raises(ValueError, match="each weather group"):
        welch_weather_test(only_good)
