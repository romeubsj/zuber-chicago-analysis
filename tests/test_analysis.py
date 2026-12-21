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



def test_scrape_weather_normalizes_html_table(monkeypatch):
    from src.scrape_weather import scrape_weather

    html = """
    <table>
      <thead>
        <tr><th>Date and time</th><th>Temperature</th><th>Description</th></tr>
      </thead>
      <tbody>
        <tr><td>2017-11-01 01:00:00</td><td>275.7</td><td>scattered clouds</td></tr>
        <tr><td>2017-11-01 00:00:00</td><td>276.15</td><td>broken clouds</td></tr>
      </tbody>
    </table>
    """

    class FakeResponse:
        text = html

        @staticmethod
        def raise_for_status():
            return None

    monkeypatch.setattr(
        "src.scrape_weather.requests.get",
        lambda url, timeout: FakeResponse(),
    )

    weather = scrape_weather("https://example.test/weather.html")

    assert list(weather.columns) == [
        "record_id",
        "ts",
        "temperature",
        "description",
    ]
    assert len(weather) == 2
    assert weather["ts"].is_monotonic_increasing
    assert weather["record_id"].tolist() == [1, 2]
    assert weather["temperature"].dtype.kind in {"f", "i"}
