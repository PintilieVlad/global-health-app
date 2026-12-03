# Global Health Data Platform

A web application that imports public global health data (WHO Global Health Observatory,
World Bank, Our World in Data) into its own PostgreSQL database through an ETL pipeline,
and shows it in a server-side rendered web page (FastAPI + Jinja2, Lab 3) and through a
REST API with a client-side rendered page (JavaScript + Chart.js, Lab 4). Lab 5 adds
statistics and machine learning on the stored data, in two more client-side pages with
Plotly figures.

**Status:** Lab 5 – two analyses of the stored data, each with a REST endpoint and a
page: the relationship between access to clean cooking fuels and the death rate
attributed to air pollution, with GDP per capita as a control (SciPy, statsmodels), and a
classification of the countries whose exposure to PM2.5 fell by at least 10% from
2000–2004 to 2015–2019 (scikit-learn: k-nearest neighbours and a support vector machine
against a baseline, validated by hold-out and leave-one-out)
([results](docs/lab5_results.md)). Lab 4 added a documented REST API that returns JSON and
a page rendered in the browser ([results](docs/lab4_results.md)). Lab 3 showed the stored
data in a page with filters and pagination that the server builds for every request,
organized in layers (presentation → service → data access), each tested in the way that
suits it ([results](docs/lab3_results.md)). Lab 2 downloaded, cleaned and stored the data
([results](docs/lab2_results.md)); Lab 1 set up the environment, the architecture and the
five tables.

## Topic

**Air pollution and respiratory disease.** Is long-term exposure to fine particulate
matter (PM2.5) associated with higher death rates from chronic respiratory diseases
across countries, after accounting for income and smoking?

- Users: public health students and analysts, environmental NGOs
- Machine learning (Lab 5): which countries cut their exposure to PM2.5 by at least 10%
  between 2000–2004 and 2015–2019, predicted from their exposure, access to clean cooking
  and wealth at the start. The regression of the respiratory death rate planned in Lab 1
  was dropped: that rate exists for about 100 countries only, most of them in Europe, and
  a first classification of its change did not beat the baseline.

## Data sources and indicators

| Source | Code in the database | Indicator | Unit | Raw file in `data/raw/` |
| --- | --- | --- | --- | --- |
| World Bank | `EN.ATM.PM25.MC.M3` | PM2.5 air pollution, mean annual exposure | µg/m³ | `worldbank/EN.ATM.PM25.MC.M3_2000-2024.json` |
| World Bank | `SH.STA.AIRP.P5` | Mortality rate attributed to household and ambient air pollution, age-standardized | per 100,000 population | `worldbank/SH.STA.AIRP.P5_2000-2024.json` |
| World Bank | `SH.PRV.SMOK` | Prevalence of current tobacco use | % of adults | `worldbank/SH.PRV.SMOK_2000-2024.json` |
| World Bank | `EG.CFT.ACCS.ZS` | Access to clean fuels and technologies for cooking | % of population | `worldbank/EG.CFT.ACCS.ZS_2000-2024.json` |
| World Bank | `NY.GDP.PCAP.CD` | GDP per capita | current US$ | `worldbank/NY.GDP.PCAP.CD_2000-2024.json` |
| World Bank | – | Country list (becomes the `country` table) | – | `worldbank/countries.json` |
| WHO GHO | `SDGPM25` | Concentrations of fine particulate matter (PM2.5), urban / rural / total | µg/m³ | `who/SDGPM25_from2000.json` |
| WHO GHO | `SDGAIRBODA` | Age-standardized death rate attributed to household and ambient air pollution | per 100,000 population | `who/SDGAIRBODA_from2000.json` |
| Our World in Data | `OWID_CRD_DEATH_RATE` | Chronic respiratory diseases death rate, age-standardized (WHO Mortality Database) | deaths per 100,000 people | `owid/chronic-respiratory-diseases-death-rate-who-mdb_full.csv` |
| Our World in Data | `OWID_PM25_EXPOSURE` | Outdoor air pollution exposure, population-weighted PM2.5 (SatPM) | µg/m³ | `owid/outdoor-air-pollution-exposure_full.csv` |

APIs: <https://api.worldbank.org/v2>, <https://ghoapi.azureedge.net/api> and
<https://ourworldindata.org/grapher/{chart}.csv>. The WHO GHO API answered HTTP 500 and
503 on 2–4 November 2026; while it is down, the WHO import skips its indicators and the
other sources are imported as usual.

## Architecture

```
External sources (WHO GHO, World Bank, Our World in Data)
        │  HTTP requests            etl/extract_*.py
        ▼
Raw files  data/raw/<source>/  (+ <file>.source.json: URL and download time)
        │  transform → clean        etl/transform_*.py, etl/clean.py
        ▼
Normalized, cleaned table (country, indicator, year, sex, residence area, value)
        │  insert or update (upsert)   etl/load.py, etl/import_*.py
        ▼
PostgreSQL database (own schema)  ◄── the single source of truth
        │  SQL queries
        ▼
Web application  app/ (FastAPI)  ◄──► statistics (app/services) and ML (app/ml), Lab 5
        │                                         │
        │ HTML built on the server                │ JSON from the REST API under /api
        │ for every request (Lab 3)               │ (Labs 4–5), documented at /api/docs
        ▼                                         ▼
Browser: /  observations page            Browser: /period-averages, /analysis and
         (app/templates/, Jinja2)                 /classification: page shells filled in
                                                  by app/static/js/ (tables, Chart.js and
                                                  Plotly charts)
```

Only the import pipeline writes to the database. The web pages and the API only read from
it; the two buttons of the observations page start the same pipeline (Extract,
Transform & load). The evaluations of the classifiers are computed on request and stored
nowhere.

### Layers of the web application (Labs 3 to 5)

Dependencies point one way only: presentation → service → data access. Each layer knows
only the layer below it, and a lower layer never imports from an upper one;
[`tests/test_architecture.py`](tests/test_architecture.py) checks this automatically. The
server-side page and the REST API are two presentations of the same services and
repositories.

| Layer | Code | Responsibility | Never contains |
| --- | --- | --- | --- |
| Presentation (HTML) | `app/controllers/`, `app/templates/` | parse the query string or form, call one service method, render a template | SQL, business decisions |
| Presentation (REST) | `app/controllers/api/` | read the path and query parameters, call one service method, return a DTO (`schemas.py`) as JSON; turn the service's errors into 404 and 422 | SQL, business decisions |
| Service | `app/services/` | paging rules, filter choices, per-period averages (validation, periods, rounding), the statistics of a relationship, the classification data set and its validation, running the ETL steps | HTTP, templates |
| Machine learning | `app/ml/` | the algorithms with the description of their parameters, the pipeline (imputer, scaler, model), the metrics of the confusion matrix | HTTP, SQL |
| Data access | `app/repositories/` | all the queries, including the averages and the country means computed in SQL; returns the plain types of `app/domain.py` | business rules, HTTP, commits |
| Model | `app/models.py`, `app/database.py` | tables as Python classes, database sessions | anything about the web |

The browser code of the client-side page is split the same way, in
[`app/static/js/`](app/static/js/):

| Layer | Module | Responsibility |
| --- | --- | --- |
| Data access | `api-client.js` | the only module that calls `fetch()`; one function per endpoint; HTTP errors become `ApiError` |
| Model | `period-averages-model.js` | defaults, selection rules, a stable color per country, report → table rows and chart lines; no DOM, no `fetch()` |
| View | `period-averages-view.js` | draws the drop-downs, the table and the Chart.js chart, only with `textContent`; decides nothing |
| Controller | `period-averages-page.js` | reacts to the filters, cancels outdated requests (`AbortController`), connects the other modules |

The two pages of Lab 5 follow the same split: `analysis-model.js`, `analysis-view.js`,
`analysis-page.js` and `classification-model.js`, `classification-view.js`,
`classification-page.js`, with `dom.js` and `format.js` shared. The figure of a
relationship is built on the server with plotly.py and drawn by plotly.js; the chart that
compares the classifier runs is built in the browser.

[`app/dependencies.py`](app/dependencies.py) wires the layers with FastAPI `Depends`: for
every request, `get_db()` opens a session, the repository receives it, and the service
receives the repository.

## Database

| Table | Role |
| --- | --- |
| `source` | Where data comes from |
| `country` | Countries only (no aggregates), keyed by ISO3 |
| `indicator` | What is measured, with its unit and source |
| `observation` | One value per country, indicator, year, sex and residence area (fact table), with the IQR outlier flag `is_outlier` |
| `import_log` | Audit trail of every import (source URL, rows loaded, time) |

Design reference: [`db/schema.sql`](db/schema.sql). SQLAlchemy models:
[`app/models.py`](app/models.py). The schema is created and changed by the Alembic
migrations in [`alembic/versions/`](alembic/versions/): `0001` creates the five tables of
Lab 1, `0002` adds `observation.is_outlier` (Lab 2, Task 2.2).

## Setup from scratch

Requirements: Python 3.12–3.14, Git and PostgreSQL 16 or newer. The commands are for macOS
(Terminal); the Windows differences are noted below each step.

1. **Install and start PostgreSQL.** On macOS, install [Postgres.app](https://postgresapp.com),
   open it, click *Initialize* and add its tools to the PATH:
   ```bash
   echo 'export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"' >> ~/.zprofile
   source ~/.zprofile
   ```
   The first time a program connects, Postgres.app asks whether to allow it: click *OK*.
   On Windows, use the installer from <https://www.postgresql.org/download/windows/>.
   Alternative: PostgreSQL in Docker with `docker compose up -d` (it creates the user and
   the database of step 3 itself).

2. **Get the code:**
   ```bash
   git clone https://github.com/PintilieVlad/global-health-app.git
   cd global-health-app
   ```

3. **Create the project user and database** (once):
   ```bash
   psql -d postgres -c "CREATE USER gh_user WITH PASSWORD 'gh_pass';"
   psql -d postgres -c "CREATE DATABASE global_health OWNER gh_user ENCODING 'UTF8';"
   ```
   On Windows add `-U postgres -h localhost` (the password of the `postgres` user is asked).

4. **Create the virtual environment and install the dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
   On Windows: `python -m venv .venv` and `.venv\Scripts\activate`.

5. **Configure the connection:** copy `.env.example` to `.env` (`copy` on Windows). If you
   chose another password in step 3, change it in `DATABASE_URL` in `.env`. The `.env`
   file stays on your computer and is never committed.
   ```bash
   cp .env.example .env
   ```

6. **Create the tables** (runs the Alembic migrations; a database created in Lab 1 is
   upgraded and keeps its data):
   ```bash
   python -m app.create_tables
   ```
   Same as `alembic upgrade head`. Check with `alembic current`, which prints `0002 (head)`.

7. **Import the data and start the web application** (sections below):
   ```bash
   uvicorn app.main:app --reload
   ```
   Open <http://127.0.0.1:8000>, click **Extract fresh data from sources**, then
   **Transform & load data from local JSON/CSV files**. The page
   <http://127.0.0.1:8000/period-averages> and the API documentation
   <http://127.0.0.1:8000/api/docs> then show the same data.

All the commands below are run from the project folder with the virtual environment
active (`source .venv/bin/activate`) and PostgreSQL running.

## Extracting the data

The extractors only download the data and save the raw response, unchanged, in
`data/raw/who/`, `data/raw/worldbank/` and `data/raw/owid/`. Next to each file, a
`<file>.source.json` records the request URL and the download time. The extractors have no
command of their own: run them from the project folder in a Python shell or a notebook.

The notebook [`notebooks/lab2_exploration.ipynb`](notebooks/lab2_exploration.ipynb)
(Task 2.1) calls every extractor and inspects the result. Open it in VS Code or Jupyter
and run all cells, or run it from the terminal (about a minute):

```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/lab2_exploration.ipynb
```

The same downloads from a Python shell (`python`, started in the project folder):

```python
from etl.extract_owid import download_owid_chart
from etl.extract_who import download_who_indicator
from etl.extract_worldbank import download_worldbank_countries, download_worldbank_indicator

download_worldbank_countries()
for code in ("EN.ATM.PM25.MC.M3", "SH.STA.AIRP.P5", "SH.PRV.SMOK",
             "EG.CFT.ACCS.ZS", "NY.GDP.PCAP.CD"):
    download_worldbank_indicator(code)            # years 2000:2024
for code in ("SDGPM25", "SDGAIRBODA"):
    download_who_indicator(code)                  # from 2000
for slug in ("chronic-respiratory-diseases-death-rate-who-mdb",
             "outdoor-air-pollution-exposure"):
    download_owid_chart(slug)
```

Each function returns the path of the saved file and the request URL. A source that cannot
be reached raises an error: `requests.HTTPError`, `WhoApiError` or `WorldBankApiError`.
Every extractor also has a `*_for_year()` variant that downloads a single year. The
downloaded files are not committed (`data/raw/` is in `.gitignore`).

## Importing the data

Run the World Bank import first: it loads the `country` table, and the WHO and OWID imports
take the list of valid countries from it.

```bash
python -m etl.import_worldbank
python -m etl.import_who
python -m etl.import_owid
```

The same imports run from the web page (**Transform & load**). For every indicator the
import transforms the saved file (`etl/transform_*.py`), cleans it (`etl/clean.py`),
upserts it (`etl/load.py`) and writes a row to `import_log`, in one transaction per
indicator (`etl/import_runner.py`). Each indicator ends as a typed result
(`etl/step_result.py`: `ok`, `skip` or `failed`), printed one per line together with the
log lines of the cleaning rules:

```
INFO etl.clean: dropped 1225 observation rows: not a known country (aggregate, region or missing code)
INFO etl.clean: dropped 625 observation rows: missing or non-numeric year/value
INFO etl.clean: flagged 197 of 4800 observation rows as IQR outliers (kept)
World Bank         EN.ATM.PM25.MC.M3      ok      raw=6650 clean=4800 loaded=4800 outliers=197
...
WHO GHO            SDGPM25                skip    missing SDGPM25_from2000.json
```

`skip` means the raw file is missing: run the extraction first. A script exits with an
error if any indicator `failed`.
The imports can be run again at any time: the upsert (`INSERT ... ON CONFLICT DO UPDATE` on
country, indicator, year, sex and residence area) updates the existing rows instead of
creating duplicates.

### Cleaning rules (`etl/clean.py`)

| Rule | What it does |
| --- | --- |
| Valid entities | keeps only codes that are in the `country` table (drops `WLD`, `OWID_EUR`, ...) |
| Standard identifiers | trims and upper-cases codes; maps OWID's `OWID_KOS` to `XKX` (Kosovo) |
| Type conversion | `pd.to_numeric(..., errors="coerce")` for year, value and the uncertainty interval |
| Missing values | drops rows with a missing year or value (never stored as 0) |
| Whole years | drops fractional years before the conversion to `int` |
| Year window | keeps 2000–2024 |
| Categories | `SEX_*` codes to `BTSX`/`MLE`/`FMLE` (missing: `BTSX`); `RESIDENCEAREATYPE_*` to `TOTL`/`URB`/`RUR` (missing: `TOTL`); unknown codes dropped |
| Range checks | per-indicator bounds: PM2.5 in (0, 500], death rates in [0, 1000], percentages in [0, 100], GDP per capita in (0, 500,000] |
| Duplicates | one row per natural key, the last one kept |
| IQR outliers | flags (does not drop) values outside [Q1 − 1.5 × IQR, Q3 + 1.5 × IQR] of their indicator in `is_outlier` |

## Checking the stored data

[`db/quality_checks.sql`](db/quality_checks.sql) holds the overview queries and the data
quality checks of section 2.5, each with its expected result. Run them in pgAdmin: open the
file in the Query Tool on `global_health` and run one query at a time. Or run them all in
the terminal:

```bash
psql -h localhost -U gh_user -d global_health -f db/quality_checks.sql
```

The results of Lab 2 and their explanation are in [`docs/lab2_results.md`](docs/lab2_results.md).

## Web application

```bash
uvicorn app.main:app --reload
```

The terminal shows `Application startup complete`; with `--reload`, the server restarts
when a file is saved. Open <http://127.0.0.1:8000>:

| Method and path | Controller | Page |
| --- | --- | --- |
| `GET /` | `show_observations()` in `app/controllers/observation_controller.py` | `observations.html`: filters, table, pagination, the two buttons |
| `POST /actions/extract` | `extract()` in `app/controllers/etl_controller.py` | `action_result.html`, one row per downloaded file |
| `POST /actions/load` | `transform_and_load()` in `app/controllers/etl_controller.py` | `action_result.html`, one row per imported indicator |
| `GET /period-averages` | `show_period_averages()` in `app/controllers/period_average_page_controller.py` | `period_averages.html`: the page shell, filled in by `app/static/js/` from the REST API |
| `GET /analysis` | `show_analysis()` in `app/controllers/analysis_page_controller.py` | `analysis.html`: the relationship between two indicators, filled in from the REST API |
| `GET /classification` | `show_classification()` in `app/controllers/classification_page_controller.py` | `classification.html`: the settings of a run, the last result and the runs of the visit, filled in from the REST API |

A navigation bar links the four pages: **Observations** (server-side rendering), and
**Averages per period**, **Analysis** and **Classification** (client-side rendering).
Every page has the same look: Pico CSS, with
[`app/static/css/app.css`](app/static/css/app.css) on top of it (a pale grey-blue
background, petrol-blue links and buttons, the very legible typeface Atkinson Hyperlegible
Next, and the six colours of the air quality index as a band across the top).

The filters form of the observations page uses `method="get"`, so the filters become part
of the URL, for example `/?country=ROU&sex=BTSX&year_from=2010&page=2`: the page can be
bookmarked, shared and reloaded. Blank fields, unparseable years and unknown sex codes are
ignored. The two buttons use `method="post"`, so a link click or a crawler never starts a
download; a `GET` to these paths answers HTTP 405. Each action runs synchronously and may
take 30 to 90 seconds.

The page **Averages per period** opens with the chronic respiratory disease death rate
of Romania, France, Germany, Italy and Poland (region Europe & Central Asia), in 5-year
periods for both sexes. Changing the indicator, the region, the countries (at most 8),
the sex or the period length (1, 2, 5 or 10 years) sends one request to the API (two for
a region: the country list, then the averages) and redraws only the table and the chart;
the page is never reloaded.

The page **Analysis** opens with the relationship between access to clean cooking fuels
(x) and the death rate attributed to air pollution (y) over 2015–2019, with GDP per
capita as the control: a table gives the correlations and the slopes, every number is
explained under it, and a figure shows one point per country with the fitted line. Any
two indicators and an optional control can be chosen.

The page **Classification** builds the inputs of each algorithm from the description of
its parameters (`GET /api/ml/algorithms`). **Run** sends the settings to the API and
shows the confusion matrix, the metrics and the countries the model got wrong; every run
of the visit stays in a table, with the settings it changed marked, and a chart compares
the ticked runs, metric by metric.

## REST API

The API never changes the stored data. Every endpoint that reads is a `GET`: safe (it
changes nothing on the server) and idempotent. The one `POST`,
`/api/ml/classification/evaluations`, runs an evaluation whose settings are a JSON
document; it stores nothing either, so it answers `200 OK` with the result, not
`201 Created`. The resources are nouns under `/api`; the path identifies a resource, and
the query string only narrows or shapes the answer. Every request carries
everything the server needs (there is no session), and the answer is plain JSON, shaped by
the DTOs in [`app/controllers/api/schemas.py`](app/controllers/api/schemas.py).

| Request | Answer |
| --- | --- |
| `GET /api/regions` | region names |
| `GET /api/countries?region=Europe%20%26%20Central%20Asia` | countries (`iso3`, `name`), all or of one region |
| `GET /api/indicators` | indicators (`code`, `name`) |
| `GET /api/indicators/{code}` | one indicator (`code`, `name`, `unit`) |
| `GET /api/sexes` | the sex codes (`code`, `name`): `BTSX`, `MLE`, `FMLE` |
| `GET /api/indicators/{code}/period-averages?country=ROU&country=FRA&first_year=2000&last_year=2024&period_years=5&sex=BTSX` | the indicator's average per country for each period (values of one sex, both sexes by default, for the whole country; rounded to 2 decimals; `null` where a country has no value in a period) |
| `GET /api/analysis/relationship?x=EG.CFT.ACCS.ZS&y=SH.STA.AIRP.P5&control=NY.GDP.PCAP.CD&first_year=2015&last_year=2019` | Pearson r and Spearman ρ with their p-values, the OLS slope of y on x with its 95% interval and the slope with the control, the number of countries, and the Plotly figure (JSON) |
| `GET /api/ml/algorithms` | the baseline and the classifiers (`key`, `label`), each parameter with its `kind`, `default`, `minimum`, `maximum`, `choices` and `help` |
| `POST /api/ml/classification/evaluations` with a JSON body such as `{"algorithm": "knn", "parameters": {"n_neighbors": 5}, "validation": "loo"}` | the confusion matrix, sensitivity, specificity, precision, NPV and accuracy, and the prediction for each evaluated country; the fields left out take their defaults (threshold 10%, scaling, median imputation, hold-out with 20% of the countries) |

The parameters that are left out take their defaults: 2000–2024, 5-year periods, both
sexes, no country. Example: `GET /api/indicators/OWID_CRD_DEATH_RATE/period-averages?country=ROU&country=FRA`

```json
{
  "indicator": {"code": "OWID_CRD_DEATH_RATE",
                "name": "Chronic respiratory diseases death rate, age-standardized (WHO Mortality Database)",
                "unit": "deaths per 100,000 people"},
  "periods": [{"start": 2000, "end": 2004, "label": "2000–2004"}, "…",
              {"start": 2020, "end": 2024, "label": "2020–2024"}],
  "series": [
    {"country_iso3": "FRA", "country_name": "France", "averages": [14.33, 12.64, 12.29, 13.06, 12.74]},
    {"country_iso3": "ROU", "country_name": "Romania", "averages": [24.8, 20.9, 19.26, 20.58, 22.36]}
  ]
}
```

| Status code | When |
| --- | --- |
| `200 OK` | every successful request; an unknown region gives an empty list |
| `404 Not Found` | an unknown indicator code (in the path, or in `x`, `y` or `control`) or an unknown algorithm |
| `422 Unprocessable Content` | `period_years` below 1, text where a year is expected, an unknown sex code, a threshold outside 0–100% or a test share outside 0.1–0.5 (checked by FastAPI); `first_year` after `last_year`, more than 20 countries or more than 100 periods; the same indicator twice in a relationship, fewer than 5 countries with all the values or an indicator with one value everywhere; a parameter of an algorithm outside its range, or a threshold that leaves one class (checked by the services) |

With the application running, the OpenAPI description is at
<http://127.0.0.1:8000/api/openapi.json>, and <http://127.0.0.1:8000/api/docs> lets you
try every endpoint (*Try it out*, then *Execute*). Only the JSON routes are described
there; the HTML pages are left out with `include_in_schema=False`.

## Tests

```bash
python -m pytest
```

| Layer | Test file | How it is tested |
| --- | --- | --- |
| Service | `test_observation_service.py`, `test_etl_service.py`, `test_period_average_service.py`, `test_analysis_table.py`, `test_analysis_service.py`, `test_classification_service.py` | unit tests with a fake repository or stub jobs, data whose answer is known, or 180 synthetic countries (`synthetic_countries.py`): no database, no network |
| Machine learning | `test_ml_algorithms.py`, `test_ml_metrics.py` | the checks of the parameters, the pipeline and the metrics on small known cases |
| Data access | `test_observation_repository.py`, `test_period_average_repository.py`, `test_analysis_repository.py` | against real PostgreSQL, in a temporary schema with seed data |
| Presentation (HTML) | `test_observation_controller.py`, `test_etl_controller.py` | requests with FastAPI's `TestClient`; the layers below replaced through `dependency_overrides` |
| Presentation (REST) | `test_period_average_api.py`, `test_reference_data_api.py`, `test_analysis_api.py`, `test_ml_api.py` | a fake or synthetic service for the JSON shape, the parameters and the status codes; full-stack requests on the seed data; the OpenAPI paths |
| Page shell | `test_period_average_page_controller.py`, `test_analysis_page_controller.py`, `test_classification_page_controller.py`, `test_layout.py` | the HTML, the shared look and the scripts are served, without a database |
| Architecture | `test_architecture.py` | the dependency rule (Task 3.4) |

The JavaScript is checked by hand in the browser (see [`docs/lab4_results.md`](docs/lab4_results.md)
and [`docs/lab5_results.md`](docs/lab5_results.md)).

The database tests use `TEST_DATABASE_URL`, or `DATABASE_URL` if that is not set, but never
touch the application data: each run creates a temporary `test_<random>` schema, rolls back
every test and drops the schema at the end. Without a reachable database they are skipped.

## Project structure

```
global-health-app/
├── .env.example          # connection string template (.env itself is not in Git)
├── requirements.txt, pytest.ini
├── docker-compose.yml    # optional: PostgreSQL in Docker
├── alembic.ini, alembic/ # database migrations (0001 Lab 1 tables, 0002 is_outlier)
├── db/
│   ├── schema.sql          # database design reference
│   ├── schema_dump.sql     # schema exported from PostgreSQL (Lab 1)
│   └── quality_checks.sql  # overview queries and data quality checks
├── data/raw/             # downloaded raw files (not in Git)
├── etl/                  # import pipeline
│   ├── extract_who.py, extract_worldbank.py, extract_owid.py      # download
│   ├── transform_who.py, transform_worldbank.py, transform_owid.py  # normalize
│   ├── clean.py          # cleaning rules and the IQR outlier flag
│   ├── load.py           # upserts and import_log
│   ├── import_worldbank.py, import_who.py, import_owid.py  # sources and indicators, import_all()
│   ├── import_runner.py  # the Transform & Load loop shared by the import scripts
│   ├── step_result.py    # typed results of the ETL steps
│   └── json_types.py, raw_files.py
├── app/
│   ├── main.py           # create the app, include the routers
│   ├── dependencies.py   # wire the layers with FastAPI Depends
│   ├── domain.py         # plain data types passed between the layers
│   ├── database.py       # settings, engine and sessions
│   ├── models.py         # SQLAlchemy ORM models, Sex and ResidenceArea
│   ├── create_tables.py  # run the migrations
│   ├── controllers/      # presentation: routes and form parsing
│   │   └── api/          # REST controllers and the DTOs (schemas.py)
│   ├── templates/        # presentation: Jinja2 views and the page shell
│   ├── static/css/app.css  # the look of every page, on top of Pico CSS
│   ├── static/js/        # client-side pages: data access, models, views, controllers
│   ├── services/         # business rules, statistics, the classification data set
│   ├── ml/               # classification algorithms, pipeline and metrics (Lab 5)
│   └── repositories/     # data access
├── notebooks/lab2_exploration.ipynb   # Task 2.1
├── docs/
│   ├── lab2_results.md … lab5_results.md, img/   # task results and screenshots
│   └── prompts/lab2.md … prompts/lab5.md         # prompts sent to the AI assistant
└── tests/                # one test file per layer, plus the architecture test
```
