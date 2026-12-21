# Data setup

Place the three CSV exports from the SQL analysis in this directory:

- project_sql_result_01.csv — company_name, trips_amount
- project_sql_result_04.csv — dropoff_location_name, average_trips
- project_sql_result_07.csv — start_ts, weather_conditions, duration_seconds

These files are course-provided project outputs and are not included in the repository. Do not redistribute raw datasets unless the source terms permit it.

To reproduce the weather collection step, run:

    python src/scrape_weather.py

The script downloads the hourly Chicago weather table for November 2017 and saves data/weather_records.csv. This weather table can be used to populate the weather_records table in the SQL environment before running the SQL extract for the hypothesis test.

The analysis script expects the three project_sql_result_*.csv files above, not weather_records.csv.
