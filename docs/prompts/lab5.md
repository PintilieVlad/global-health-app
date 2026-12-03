# Prompts – Lab 5

This file lists, in order, every prompt I sent to an AI assistant for Lab 5. The assistant
was Claude in the Claude desktop app, and it worked agentically:

- It read the lab handout and the reference repository linked in its annex.
- It explored my data in its own workspace, in a copy of my PostgreSQL database loaded from
  the same raw files, and it wrote and tested the code there.
- It prepared the commits and a helper script, which is not committed. I ran the script in
  the VS Code terminal on my Mac.

I did not write any Lab 5 code without the assistant. As the handout asks, every commit
contains the prompts that produced it, so this file grows with the commits.

## Prompt 1 – The plan of the analyses

- Tool and model: Claude (Anthropic), Claude desktop app, model `claude-opus-5-5`
- Date: 2026-12-02
- Prompt: no text, only the handout attached
  (`Lab_5___CSP_in_Global_Health_Data_analysis_visualization_classification.pdf`)
- Result: commit **"Lab 5: plan of the analyses"**, with `docs/lab5_results.md`
  (Task 5.1) and this file.
  - Before writing the plan, the assistant checked how many countries have values for each
    indicator.
  - For the statistical analysis, it compared two candidate questions on the data:
    clean cooking fuels against air-pollution mortality (183 countries), and PM2.5
    against the chronic respiratory disease death rate (100 countries, no clear
    relationship).
  - For the classification task, it compared two targets: whether the respiratory death
    rate fell by at least 15%, which no model predicted better than the baseline on 91
    countries, and whether PM2.5 exposure fell by at least 10%, which did.
  - It chose the analyses whose questions the data can answer, and it kept the other
    question as an example run.
- Your changes: none, the plan is used as written.

## Prompt 2 – The code of the two analyses

- Tool and model: Claude (Anthropic), Claude desktop app, model `claude-opus-5-5`
- Date: 2026-12-02
- Prompt: the answer *Write the code now*, to the assistant's question about the plan.
  Task 5.1 asks for the plan to be checked before the code is written, so the assistant
  asked whether to wait. The plan stays the first commit of the lab.
- Result: the code of the commits below, with their tests. Each commit passes all the
  tests on its own.
  - **"Lab 5: domain errors shared by all services (refactor)".** `UnknownIndicatorError`
    and `InvalidQueryError` move from `period_average_service.py` to `app/errors.py`, so
    that the new services can raise them too. `domain_errors_as_http()` in
    `app/controllers/api/errors.py` turns them into 404 and 422 for every REST
    controller, and the Lab 4 controller now uses it. `tests/test_architecture.py`
    also checks `app/errors.py`.
  - **"Lab 5: country means and relationship statistics (backend)".** `scipy` and
    `statsmodels` in `requirements.txt`. The domain types `CountryValue`,
    `SlopeEstimate`, `Correlation`, `RelationshipQuery`, `RelationshipPoint` and
    `Relationship`. `AnalysisRepository.country_means()` (the mean per country and
    indicator, computed in PostgreSQL; both sexes, whole country). `analysis_table.py`
    (long rows to one row per country; GDP per capita as log10).
    `AnalysisService.relationship()`: Pearson r and Spearman ρ with their p-values, the
    OLS slope with its 95% interval, and the slope with the control. Tests:
    `test_analysis_table.py`, `test_analysis_repository.py` (PostgreSQL) and
    `test_analysis_service.py` (a fake repository, with data whose answer is known).
  - **"Lab 5: relationship REST endpoint with a Plotly figure (backend)".** `plotly` in
    `requirements.txt`. `GET /api/analysis/relationship?x=…&y=…&control=…` in
    `app/controllers/api/analysis_api.py`, its DTOs in `schemas.py`, and
    `figures.scatter_with_line()`: one point per country, in one colour, with the OLS
    line of the service; long axis titles are broken into lines. `get_analysis_service()`
    in `app/dependencies.py`, and the router in `app/main.py`. Tests:
    `test_analysis_api.py` (a fake service, and the full stack for 404 and 422), and the
    new path in the OpenAPI test.
  - **"Lab 5: analysis page with its form (frontend)".** The route `/analysis`
    (`app/controllers/analysis_page_controller.py`), the template
    `app/templates/analysis.html` with the form and the explanation of every number for
    a reader who is not a statistician, and the *Analysis* link in the navigation bar.
    In `app/static/js/`: `dom.js` (shared by the views), `analysis-model.js` (the
    defaults of the plan), `analysis-view.js` and `analysis-page.js`, which fill the
    drop-down lists from `GET /api/indicators`. Test:
    `tests/test_analysis_page_controller.py`.
  - **"Lab 5: analysis page draws the statistics and the figure (frontend)".**
    `PLOTLY_JS` in `app/controllers/templating.py` (the plotly.js version of the
    installed Python package) and its `<script>` in the template;
    `fetchRelationship()` in `api-client.js`; `format.js` (shared by the models); the
    table of the statistics in `analysis-model.js` (p-values, slopes with their 95%
    intervals); `Plotly.react()` in `analysis-view.js`; and the run of every form in
    `analysis-page.js`, with the defaults right away. The assistant also checked the page
    in a headless Chrome: the defaults, a run without the control, the error for x = y,
    and another question.
  - **"Lab 5: classification algorithms and metrics (backend)".** `scikit-learn` in
    `requirements.txt`. The package `app/ml/`: `algorithms.py` describes the baseline
    (`DummyClassifier`), KNN and the SVM with their parameters (`ParameterSpec`), checks
    the values and builds the pipeline (imputer, scaler, classifier); `metrics.py`
    computes the confusion matrix and its ratios. The defaults were chosen on my data:
    k = 5, and an rbf kernel with C = 1 and gamma = 0.3. The types `ParameterValue`
    and `BinaryMetrics` in `app/domain.py`. Tests: `test_ml_algorithms.py`,
    `test_ml_metrics.py`, and `tests/test_architecture.py` now also checks `app/ml/`.
  - **"Lab 5: classification data set and validation (backend)".**
    `app/services/classification_service.py`: the data set of the plan (target: the
    PM2.5 exposure fell by at least 10% from 2000–2004 to 2015–2019; features averaged
    over 2000–2004 only; countries without the target dropped; missing features left
    for the imputer of the pipeline), and the two validation methods, hold-out and
    leave-one-out. The domain types `Validation`, `ImputerStrategy`,
    `ClassificationRequest`, `CountryPrediction` and `ClassificationResult`, and
    `UnknownAlgorithmError` in `app/errors.py`. Tests: `tests/synthetic_countries.py`
    (180 synthetic countries) and `tests/test_classification_service.py`.
  - **"Lab 5: classification REST endpoints (backend)".**
    `app/controllers/api/ml_api.py`: `GET /api/ml/algorithms` (the algorithms with the
    description of their parameters) and `POST /api/ml/classification/evaluations`
    (one evaluation; it stores nothing, so 200 OK). The request and response DTOs in
    `schemas.py`; an unknown algorithm gives 404, invalid settings 422. Tests:
    `tests/test_ml_api.py`, on the synthetic countries.
  - **"Lab 5: classification page with its settings (frontend)".** The page shell
    `/classification` (`classification_page_controller.py`, `classification.html`, a
    link in the navigation) with the settings of the data and of the validation, and
    the modules `classification-view.js` and `classification-page.js`: they list the
    algorithms from `GET /api/ml/algorithms` and build one input per parameter from its
    description (a number input with its range, or a select of its choices). Tests:
    `tests/test_classification_page_controller.py`.
  - **"Lab 5: classification page runs and compares the models (frontend)".**
    `evaluateClassifier()` (a POST) in `api-client.js`; `classification-model.js` (the
    request built from the form, the runs of the visit, the settings each run changed,
    the data of the comparison chart); in the view, the confusion matrix, the metrics,
    the countries the model got wrong, the table of the runs and a Plotly chart with one
    panel per metric, the baseline in gray. Under the result, every metric is explained
    for a reader who is not a statistician. Tests: the page test, extended.
- Your changes: none, the code is used as generated.

## Prompt 3 – A new look for the pages

- Tool and model: Claude (Anthropic), Claude desktop app, model `claude-opus-5-5`
- Date: 2026-12-02 (the prompt) and 2026-12-03 (my choice)
- Prompt, in Romanian: *hai sa schimbam doar aspectul aplicatiei putin* ("let's change
  only the look of the app a little"). The assistant proposed three directions, and I
  chose *Aer curat, luminos* ("clean air, light").
- Result: commit **"Lab 5: a new look for the pages (frontend)"**.
  - `app/static/css/app.css`, loaded after Pico CSS in `base.html`: a pale grey-blue
    background, very dark blue text, petrol-blue links and buttons, and the typeface
    Atkinson Hyperlegible Next, which the Braille Institute designed to be read easily,
    also with low vision. A thin band in the six colours of the air quality index runs
    across the top of every page. The header names the topic of the project under the
    name of the platform, marks the current page, and wraps on narrow screens. The pages
    always use the light theme.
  - The two Plotly charts use the same petrol blue and typeface (`figures.py`,
    `classification-view.js`), and the facts above a classification result are written as
    sentences.
  - Test: `tests/test_layout.py`.
- Your changes: none, the code is used as generated.

## Prompt 4 – The results on the real data (Task 5.5)

- Tool and model: Claude (Anthropic), Claude desktop app, model `claude-opus-5-5`
- Date: 2026-12-02 and 2026-12-03
- Prompts, in Romanian, before and after Prompt 3:
  - *gata* ("done"), after I had run `lab5.sh start` in the VS Code terminal;
  - *Da, apasă tu* ("yes, you press it"), my answer when the assistant asked whether it
    may press **Run** on the classification page of my local application;
  - *nu posta pe git nmc inca, intr o zi abia* ("do not push anything to Git yet, only in
    a day");
  - *gata, poti incepe* ("done, you can start"), after I had started the application
    again;
  - *deschide app ul* ("open the app") and *gata* ("done");
  - after Prompt 3, *gata* ("done"), once `lab5.sh start` had added the commit with the
    new look, and *putem da publish pe git* ("we can publish to Git").
- Result: commit **"Lab 5: results, prompts and README"**.
  - On 2 December the assistant made the runs in the browser of the Claude desktop app,
    against the application running on my Mac: the analysis with its defaults and for
    the question of the project, and the eight runs of the classification page. It
    pressed **Run** eight times; an evaluation only computes and stores nothing.
  - After the new look of Prompt 3, it took the screenshots again: the first on my Mac,
    the other three in its own workspace, with the same code and data and the same
    numbers.
  - It wrote the Task 5.5 section of `docs/lab5_results.md`: the tests, the screenshots,
    and for each analysis what the numbers say, how sure they are and what limits them.
  - It updated `README.md` for Lab 5 (status, topic, architecture, pages, REST API, tests,
    project structure) and added this prompt.
- Your changes: none. I asked for the push to wait a day; the commit is made and pushed
  by `lab5.sh finish`, which I run myself.
