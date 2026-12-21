"""Download and normalize hourly Chicago weather records for November 2017."""

from io import StringIO
from pathlib import Path
import re

import pandas as pd
import requests

WEATHER_URL = (
    "https://practicum-content.s3.us-west-1.amazonaws.com/"
    "data-analyst-eng/moved_chicago_weather_2017.html"
)
ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
OUTPUT_PATH = DATA_DIR / "weather_records.csv"


def normalize_column_name(value: object) -> str:
    """Convert a table heading into a stable lowercase identifier."""
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def scrape_weather(url: str = WEATHER_URL) -> pd.DataFrame:
    """Fetch the HTML table, validate its columns, and normalize its types."""
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    tables = pd.read_html(StringIO(response.text))
    if not tables:
        raise ValueError("No HTML table was found on the weather data page.")

    weather = tables[0].copy()
    weather.columns = [normalize_column_name(column) for column in weather.columns]

    aliases = {
        "date_and_time": "ts",
        "date_time": "ts",
        "datetime": "ts",
        "date": "ts",
        "ts": "ts",
        "temperature": "temperature",
        "description": "description",
    }
    weather = weather.rename(
        columns={column: aliases[column] for column in weather.columns if column in aliases}
    )

    required = {"ts", "temperature", "description"}
    if not required.issubset(weather.columns):
        # The source table has three fields; positional normalization allows
        # minor changes to its visible header text without guessing values.
        if len(weather.columns) == 3:
            weather.columns = ["ts", "temperature", "description"]
        else:
            missing = sorted(required.difference(weather.columns))
            raise ValueError(
                "Unexpected weather table schema. Missing columns: "
                + ", ".join(missing)
            )

    weather = weather[["ts", "temperature", "description"]].copy()
    weather["ts"] = pd.to_datetime(weather["ts"], errors="coerce")
    weather["temperature"] = pd.to_numeric(weather["temperature"], errors="coerce")
    weather["description"] = weather["description"].astype("string").str.strip()
    weather = weather.dropna(subset=["ts", "temperature", "description"])

    if weather.empty:
        raise ValueError("The weather table contained no valid records.")

    weather = weather.sort_values("ts").drop_duplicates(subset=["ts"])
    weather.insert(0, "record_id", range(1, len(weather) + 1))
    return weather.reset_index(drop=True)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    weather = scrape_weather()
    weather.to_csv(OUTPUT_PATH, index=False, date_format="%Y-%m-%d %H:%M:%S")

    print(f"Saved {len(weather):,} hourly weather records to {OUTPUT_PATH}")
    print(f"Date range: {weather['ts'].min()} to {weather['ts'].max()}")
    print("Preview:")
    print(weather.head().to_string(index=False))


if __name__ == "__main__":
    main()
