# Chicago Taxi Market Analysis — Zuber

End-to-end data analysis of Chicago taxi rides, combining SQL, exploratory data analysis, web-scraped weather records, and statistical hypothesis testing.

> Portfolio case study built from the Zuber / Chicago taxi market project. The supplied course datasets are not included in this repository; see Data setup below.

## Business questions

- Which taxi companies recorded the highest number of trips on November 15–16, 2017?
- Which Chicago neighborhoods had the highest average number of daily drop-offs during November 2017?
- On Saturdays, does the duration of trips from the Loop to O'Hare differ between good and bad weather conditions?

## Approach

**1. SQL data extraction**

The queries join trips to taxi companies, neighborhoods, and hourly weather records. They extract company-level trip counts, neighborhood-level daily averages, and the Loop-to-O'Hare Saturday trip sample.

**2. Exploratory analysis**

Python and Pandas validate the exported datasets, parse timestamps, review missing values, compare distributions, and generate charts for the most active companies and drop-off neighborhoods.

**3. Hypothesis testing**

A two-sided Welch independent-samples t-test compares ride duration on Saturdays classified as GOOD or BAD. Welch's test does not assume equal population variances.

- **H0:** Mean ride duration is equal for good and bad weather conditions.
- **H1:** Mean ride duration differs between good and bad weather conditions.
- **Significance level:** 0.05.
- The script reports both groups' sample sizes and means, the test statistic, p-value, and a 95% confidence interval for the mean difference (Bad minus Good).

The conclusion is calculated from the data supplied at runtime. No numeric result is hard-coded into this README.

## Repository structure

~~~text
zuber-chicago-analysis/
├── data/
│   └── README.md
├── reports/
│   └── .gitkeep
├── sql/
│   └── analysis_queries.sql
├── src/
│   └── analyze.py
├── tests/
│   └── test_analysis.py
├── .gitignore
└── requirements.txt
~~~

## Data setup

The analysis expects the three CSV files exported from the SQL work:

| File | Expected columns |
|---|---|
| project_sql_result_01.csv | company_name, trips_amount |
| project_sql_result_04.csv | dropoff_location_name, average_trips |
| project_sql_result_07.csv | start_ts, weather_conditions, duration_seconds |

Place these files in the data/ directory. They are intentionally not committed here. Do not upload course-provided data unless redistribution is permitted.

## Run locally

Requires Python 3.10 or later.

~~~bash
python -m venv .venv
~~~

Activate the environment:

**Windows (PowerShell)**

~~~powershell
.venv\Scripts\Activate.ps1
~~~

**macOS / Linux**

~~~bash
source .venv/bin/activate
~~~

Install dependencies and run the analysis:

~~~bash
pip install -r requirements.txt
python src/analyze.py
~~~

The script saves summary tables and figures in reports/. Run the automated tests with:

~~~bash
pytest
~~~

## Tools

SQL · Python · Pandas · Matplotlib · SciPy · pytest

## Limitations

The analysis describes one market and period in 2017. Weather groups are based on the source query's classification: descriptions containing “rain” or “storm” are labelled BAD, while other recorded conditions are labelled GOOD. Results should be interpreted as associations, not proof that weather alone caused a change in trip duration.
