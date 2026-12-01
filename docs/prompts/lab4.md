# Prompts – Lab 4

This file lists, in order, every prompt I sent to an AI assistant for Lab 4. The assistant
was Claude in the Claude desktop app, and it worked agentically:

- It read the lab handout and the reference repository linked in its annex.
- It wrote the code in its own workspace and tested it there, against a PostgreSQL
  database loaded from a copy of my raw data files.
- It prepared the commits and a helper script, which is not committed. I ran the script in
  the VS Code terminal on my Mac.

I did not write any Lab 4 code without the assistant. As the handout asks, every commit
contains the prompts that produced it, so this file grows with the commits.

## Prompt 1 – Lab 4 from the handout

- Tool and model: Claude (Anthropic), Claude desktop app, model `claude-opus-5-5`
- Date: 2026-12-01
- Prompt: `a venit lab 4` ("lab 4 has arrived"), with the handout attached
  (`Lab_4___CSP_in_Global_Health_Client_side_rendering_REST_API.pdf`)
- Result: the code of the commits below, adapted to my project: my indicators, and my
  years, 2000–2024.
  - **"Lab 4: REST API for the lookup lists (backend)".** The package
    `app/controllers/api/`: `__init__.py` with `API_DOCS_URL`, `schemas.py` with the first
    DTOs, and `reference_data_api.py`. `ObservationService` gained `list_countries(region)`,
    `list_indicators()` and `list_regions()`, and `ObservationRepository.list_countries`
    can filter by region. `app/main.py` publishes the OpenAPI description under `/api`,
    and the HTML routers are left out of it. Tests: `tests/test_reference_data_api.py`, and
    one new test each for the repository and the service.
  - **"Lab 4: REST API for per-period indicator averages (backend)".** The domain types
    `IndicatorInfo`, `PeriodAverageQuery` and `PeriodAverage` in `app/domain.py`;
    `app/repositories/period_average_repository.py` (averages computed in SQL);
    `app/services/period_average_service.py` (validation, periods, rounding, one series
    per country); `app/controllers/api/period_average_api.py` (404 and 422), the new DTOs
    in `schemas.py`, and `get_period_average_service()` in `app/dependencies.py`. Tests:
    `tests/test_period_average_service.py`, `tests/test_period_average_repository.py` and
    `tests/test_period_average_api.py`. Two adaptations to my project: the averages use
    only the whole-country values (my `residence_area` column) as well as the both-sexes
    ones, and a query with more than 100 periods is also answered with 422.
  - **"Lab 4: client-side rendered filters (frontend)".** The page shell: route
    `/period-averages` in `app/controllers/period_average_page_controller.py` and the
    template `app/templates/period_averages.html`. The navigation bar in
    `app/templates/base.html`, shared by both pages, and the static files mounted in
    `app/main.py`. The JavaScript modules in `app/static/js/`: `api-client.js` (the only
    module that calls `fetch()`), `period-averages-model.js` (defaults and selection
    rules), `period-averages-view.js` (draws the filters) and `period-averages-page.js`
    (the controller). The default is my topic's health outcome, the chronic respiratory
    disease death rate, for Romania, France, Germany, Italy and Poland. A region change
    also cancels an older request for the country list. Tests:
    `tests/test_period_average_page_controller.py`, and one navigation test for the
    observations page.
  - **"Lab 4: client-side rendered table and chart (frontend)".** `fetchPeriodAverages()`
    in `api-client.js`; `ColorSlots`, `toTable()`, `toChart()` and
    `countriesWithoutData()` in the model; the table and the Chart.js chart in the view;
    `refresh()` with `AbortController` in the page controller; and, in the template, the
    period length (1, 2, 5 or 10 years), the chart colors (with dark-mode values), the
    canvas, the table and Chart.js. My indicator names are long, so the chart shows the
    name as its title and the unit on the y axis, and the table repeats both in its
    caption. The assistant also checked the page in a headless Chrome: the defaults, a
    region change, the limit of 8 countries, a slow answer overtaken by a newer one, a
    server error, and a country without data.
- Your changes: none, the code is used as generated.
