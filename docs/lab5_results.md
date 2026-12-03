# Lab 5 – Results

This file holds the plan of the analyses (Task 5.1) and, once the code is written, their
results and interpretation (Task 5.5). The analyses follow the topic of the project, air
pollution and respiratory disease, and use only indicators that are already in the
database (Lab 2).

## Task 5.1 – Plan of the analyses

The handout asks for at least two analyses: one statistical analysis and one machine
learning task. This plan follows two patterns of the lab: a relationship between two
indicators, with a control (step 3), and a classification against a baseline (steps 4 and
5).

Before choosing, the coverage of every indicator was checked in the database, for the
periods 2000–2004 and 2015–2019:

| Indicator | Code | Countries with values |
| --- | --- | --- |
| Access to clean fuels and technologies for cooking (% of population) | `EG.CFT.ACCS.ZS` | 192 |
| PM2.5 air pollution, mean annual exposure (µg/m³) | `EN.ATM.PM25.MC.M3` | 200 (until 2023) |
| GDP per capita (current US$) | `NY.GDP.PCAP.CD` | 209–213 |
| Mortality rate attributed to household and ambient air pollution, age-standardized (per 100,000) | `SH.STA.AIRP.P5` | 183, for 2019 only |
| Prevalence of current tobacco use (% of adults) | `SH.PRV.SMOK` | 166, in a few years only (2000, 2005, 2010, 2015, …) |
| Chronic respiratory diseases death rate, age-standardized (WHO Mortality Database) | `OWID_CRD_DEATH_RATE` | 99–101, only countries with death registration |

### Analysis 1 – Clean cooking fuels and air-pollution mortality (statistics)

| Item | Plan |
| --- | --- |
| Question | Do countries where more people cook with clean fuels have a lower death rate attributed to air pollution, and does the relationship remain among countries with the same GDP per capita? |
| Indicators | **x:** access to clean fuels and technologies for cooking, `EG.CFT.ACCS.ZS`. **y:** mortality rate attributed to household and ambient air pollution, `SH.STA.AIRP.P5`, which is SDG indicator 3.9.1. **Control:** GDP per capita, `NY.GDP.PCAP.CD`, entered as log10, because it ranges from a few hundred to more than 100,000 US$. |
| Unit of analysis and years | One value per country: the mean of each indicator over 2015–2019, the last five years before COVID-19. The database holds `SH.STA.AIRP.P5` for 2019 only, so for this indicator the mean is the 2019 value. Only both-sexes values are used. The regional and world aggregates are not in the `country` table, so they are left out. Countries that lack one of the values are left out, and the page shows how many countries remain. |
| Method | Pearson r and Spearman ρ, with their p-values, and the OLS slope of y on x with its 95% confidence interval (SciPy, statsmodels). The slope of x is then estimated again with the control, in the model y ~ x + log10(GDP). A Plotly scatter plot shows one point per country, in one colour, with the fitted line; the region of each country is in its hover text. |
| What a result would mean | *A negative slope whose 95% interval does not contain 0:* countries with more clean cooking have a lower air-pollution death rate. *Spearman ρ clearly larger than r in absolute value:* the relation is curved, or a few countries distort r. *A controlled slope much smaller than the simple slope:* part of the simple relation is due to wealth, because richer countries both cook with clean fuels and have better health care. *A controlled slope still clearly negative:* the relation holds at equal GDP. Even then, the result is an association between countries, not a causal effect. Also, y is a modelled estimate: WHO uses household fuel use as one of the inputs of its model. |
| Other runs | The form lets the user choose x, y and the control among all the indicators. One example is PM2.5 exposure (`EN.ATM.PM25.MC.M3`) against the chronic respiratory disease death rate (`OWID_CRD_DEATH_RATE`). That death rate is measured through death registration, not modelled, but only for about 100 countries. |

### Analysis 2 – Which countries reduced their exposure to PM2.5? (machine learning)

| Item | Plan |
| --- | --- |
| Question | From a country's PM2.5 exposure, access to clean cooking and wealth in 2000–2004, can we tell whether its PM2.5 exposure fell by at least 10% by 2015–2019? |
| Case (one row) | A country, so the same country is never in the training data and in the test data at once. |
| Target y | 1 if the mean of `EN.ATM.PM25.MC.M3` over 2015–2019 is at least 10% lower than its mean over 2000–2004, otherwise 0. The threshold is a setting of the page. At 10%, the 200 countries with both means split about in half: 94 positive, 106 negative. |
| Features X | The means over 2000–2004 of PM2.5 exposure (`EN.ATM.PM25.MC.M3`), access to clean cooking fuels (`EG.CFT.ACCS.ZS`) and log10 GDP per capita (`NY.GDP.PCAP.CD`). |
| Why no information from the future leaks in | The features are measured in 2000–2004 only, before the end period that defines y. Countries without y are dropped, because there is nothing to learn from or to check against. Countries with some missing features are kept: the imputer of the pipeline fills them in, fitted on the training countries only. The scaler is inside the pipeline too. |
| Baseline | `DummyClassifier(strategy="most_frequent")`. It always predicts the larger class, "did not fall by 10%", so its accuracy is about 53% and its sensitivity is 0. A model is useful only if it clearly beats it. |
| Algorithms | k-nearest neighbours (k, weights, distance) and a support vector machine (C, kernel, gamma). Each algorithm is described with its parameters, so the page builds its inputs from the descriptions. |
| Validation | Hold-out: one stratified train/test split, with the test share and the random state as settings. Leave-one-out: every country is predicted once, by a model trained on all the others. Both report the confusion matrix, sensitivity, specificity, precision (PPV), NPV and accuracy. |
| What a result would mean | Sensitivity is the share of the countries whose exposure fell by at least 10% that the model finds; specificity is the share of the other countries that it correctly leaves out. With 200 countries, a hold-out test set holds only 40 of them, so a single split is noisy; leave-one-out uses every country, so it gives the main result. A model that beats the baseline still predicts from associations: it says nothing about why the exposure fell. PM2.5 exposure is itself a modelled estimate, built from satellite data and models. |

### Planned commits

Each analysis is split into backend and frontend commits, and each commit carries its own
tests:

| Commit | Layer |
| --- | --- |
| data and statistics (backend) | the repository, the wide table, the service and the domain types, with their tests |
| REST endpoint (backend) | the API controller, the DTOs, the Plotly figure and the error mapping (404, 422), with the API tests |
| page (frontend) | the template, the page controller and the JavaScript modules, with the page tests |

A commit that would touch more than about eight files is split again, for example into a
page shell and its client code, as in Lab 4.

## Task 5.5 – Results on the real data

The results below were produced on 2 and 3 December 2026 on my Mac (Python 3.14.8,
FastAPI 0.162.0, pandas 3.1.0, NumPy 2.5.4, SciPy 1.18.1, statsmodels 0.15.0, scikit-learn
1.9.1, plotly 7.2.0), against the PostgreSQL database loaded in Lab 2, with the
application at <http://127.0.0.1:8000>. The code is in the commits "Lab 5: …", and the
prompts are in [`prompts/lab5.md`](prompts/lab5.md).

### Tests

`python -m pytest -v` on my Mac: **237 passed**, compared with 127 at the end of Lab 4.
Each Lab 5 commit was also tested on its own, in the assistant's workspace: 127, 128, 148,
157, 164, 166, 186, 206, 219, 227, 232 and 237 tests passed after commits 1 to 12.

| Test file | Tests | Layer, and how it is tested | Change in Lab 5 |
| --- | ---: | --- | --- |
| `test_analysis_table.py` | 3 | service helper: long rows to one row per country, log10 | new |
| `test_analysis_service.py` | 11 | service, with a fake repository and data whose answer is known | new |
| `test_analysis_repository.py` | 3 | data access, on PostgreSQL (seeded test schema) | new |
| `test_analysis_api.py` | 9 | REST controller: a fake service for the JSON and the figure; the full stack for 404 and 422 | new |
| `test_analysis_page_controller.py` | 9 | page shell and scripts, without a database | new |
| `test_ml_algorithms.py` | 14 | the parameter descriptions, their checks and the pipeline | new |
| `test_ml_metrics.py` | 3 | the metrics of the confusion matrix, including a division by zero | new |
| `test_classification_service.py` | 19 | service, on 180 synthetic countries: the data set without leakage, both validations, the models against the baseline, the invalid settings | new |
| `test_ml_api.py` | 13 | REST controller on the synthetic countries: the algorithms, an evaluation, 404 and 422 | new |
| `test_classification_page_controller.py` | 13 | page shell, the defaults of the service, the explanations and the scripts | new |
| `test_layout.py` | 5 | the look shared by every page: the light theme, the stylesheet after Pico, the header | new |
| `test_architecture.py` | 16 | the dependency rule | +8: the new lower-layer modules are checked automatically |
| `test_reference_data_api.py` | 8 | the OpenAPI description | the three new paths are listed |

The pages were also checked in a headless Chrome in the assistant's workspace (the
defaults, the runs, an error message, unticking a run, a phone-sized screen) and in the
browser of the Claude desktop app on my Mac.

**Where the screenshots come from.** All the runs below were made on my Mac on
2 December, with the same numbers as in the tables. On 3 December the pages got a new
look (commit "Lab 5: a new look for the pages"), which changes colours and typeface but
no number, so the screenshots were taken again: Figure 1 in the browser of the Claude
desktop app on my Mac, and Figures 2 to 4 in a headless Chrome in the assistant's
workspace, against the same code and a copy of my database loaded from the same raw
files.

### Analysis 1 – Clean cooking fuels and air-pollution mortality

![The analysis page with its default settings](img/lab5-1-relationship.jpg)

*Figure 1. `/analysis` with the defaults of the plan: x = access to clean fuels and
technologies for cooking, y = mortality rate attributed to household and ambient air
pollution, control = GDP per capita (log10), means over 2015–2019.*

| Statistic | Value |
| --- | --- |
| Countries | 181 |
| Pearson r | −0.875 (p < 0.001) |
| Spearman ρ | −0.833 (p < 0.001) |
| Slope of y on x | −1.810 deaths per 100,000 per percentage point (95%: −1.957 to −1.662) |
| Slope of x, with log10 GDP per capita as the control | −1.202 (95%: −1.431 to −0.973) |

**What the numbers say.** Across countries, the more people cook with clean fuels, the
lower the death rate attributed to air pollution. On average, one percentage point more of
the population with clean cooking goes with 1.81 fewer deaths per 100,000 (age-standardized):
the fitted line falls from about 220 deaths per 100,000 where almost nobody cooks with
clean fuels to about 39 where everybody does. Spearman's ρ (−0.833) is almost as strong as
Pearson's r, so the relationship does not rest on a few extreme countries. Among countries
with the same GDP per capita, the slope shrinks by a third, to −1.20: part of the simple
relationship comes from wealth (richer countries both cook cleanly and have better health
care and cleaner outdoor air), but most of it remains at an equal level of income.

**How sure.** The relationship is measured on 181 countries; both p-values are far below
0.001, and neither 95% interval comes near 0. Without the control, 183 countries have both
values, and the result is the same (r = −0.878, slope −1.82). The intervals assume
independent countries, which neighbours sharing climate, policies and data sources are
not, so they are somewhat too narrow; even an interval twice as wide would stay far
from 0.

**Limits.**

- The relationship is partly built into the data. The mortality attributed to air
  pollution is not a count of deaths: WHO estimates it from exposure, and for household
  air pollution the exposure used is SDG indicator 7.1.2, the proportion of the population
  relying on clean fuels and technologies, which is x itself
  ([SDG 3.9.1 metadata](https://mdgs.un.org/sdgs/metadata/files/Metadata-03-09-01.docx)).
  The strong correlation therefore partly reflects how y is computed, not only what
  happens to people.
- The units are countries: the result says nothing about individual households, and an
  association between countries is not a cause.
- The database holds the mortality for 2019 only, so its "2015–2019 mean" is the 2019
  value, while x and the control are 2015–2019 means. GDP per capita is in current US$,
  not in purchasing power.

**The question of the project.** The same page answers the question set in Lab 1 (is
PM2.5 exposure associated with the chronic respiratory disease death rate, after
accounting for smoking?), with x = PM2.5 exposure, y = the death rate of the WHO Mortality
Database and the control = tobacco use:

![The analysis page for PM2.5 and the chronic respiratory disease death rate](img/lab5-2-relationship-topic.jpg)

*Figure 2. PM2.5 exposure against the chronic respiratory disease death rate, with the
prevalence of tobacco use as the control, 2015–2019.*

Only 91 countries have the three values: r = −0.097 (p = 0.359), ρ = −0.047 (p = 0.660),
slope −0.080 (95%: −0.253 to 0.092), and −0.097 with the control (95%: −0.271 to 0.077).
Both intervals contain 0, so these data show no relationship. This is an absence of
evidence, not evidence of absence. The 91 countries are those with death registration in
the WHO Mortality Database: 45 are in Europe and Central Asia, and only 3 in Sub-Saharan
Africa and 2 in South Asia, the regions with the highest exposure. 80 of them have a mean
exposure below 30 µg/m³ (median 16.8), and the four most exposed are Qatar, Kuwait, the
United Arab Emirates and Iraq, where desert dust makes up much of the PM2.5, and their
death rates (7 to 16 per 100,000) are below the median of the sample. In such a sample, a moderate effect of PM2.5 would be hidden by the other causes
of chronic respiratory disease. This is why the plan chose the first relationship, which
covers 181 countries.

### Analysis 2 – Which countries reduced their exposure to PM2.5?

The data set holds 200 countries; the exposure of 94 of them (47%) fell by at least 10%
from 2000–2004 to 2015–2019. The features are the 2000–2004 means of PM2.5 exposure,
access to clean cooking and log10 GDP per capita; 8 countries lack the clean-cooking share
and 2 the GDP per capita, and the median of the training countries fills them in.

![The classification page after the support vector machine](img/lab5-3-classification-svm.jpg)

*Figure 3. `/classification` after run 6: the support vector machine (C = 1, RBF kernel,
gamma = 0.3) on scaled features, validated by leave-one-out.*

Starting from the baseline, each run changed **one** setting of the run before it:

| Run | Setting changed | Accuracy | Sensitivity | Specificity | Precision (PPV) | NPV |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | baseline (most frequent class), leave-one-out | 53.0% | 0.0% | 100.0% | — | 53.0% |
| 2 | algorithm: k-nearest neighbours, k = 1 | 63.5% | 66.0% | 61.3% | 60.2% | 67.0% |
| 3 | k: 1 → 5 | 68.5% | 63.8% | 72.6% | 67.4% | 69.4% |
| 4 | scaling: on → off | 63.0% | 66.0% | 60.4% | 59.6% | 66.7% |
| 5 | algorithm: SVM (C = 1, RBF, gamma = 0.3) | 64.0% | 45.7% | 80.2% | 67.2% | 62.5% |
| 6 | scaling: off → on | **69.5%** | 67.0% | 71.7% | 67.7% | 71.0% |
| 7 | validation: hold-out (20% of the countries, random state 42, stratified) | 57.5% | 68.4% | 47.6% | 54.2% | 62.5% |
| 8 | random state: 42 → 7 | 75.0% | 68.4% | 81.0% | 76.5% | 73.9% |

![The runs of the visit and their comparison](img/lab5-4-classification-runs.jpg)

*Figure 4. The eight runs, with the setting each one changed marked, and the chart that
compares them metric by metric (the baseline in gray).*

**What the numbers say.**

- The baseline always answers "did not fall", the larger class: it is right for 53.0% of
  the countries and finds none of those whose exposure fell (sensitivity 0, precision not
  defined).
- With k = 1, KNN copies the single most similar country and follows its noise (41 false
  positives). Five neighbours smooth the noise: the accuracy rises by 5 points, to 68.5%,
  mostly through the specificity (61.3% → 72.6%).
- Without scaling, the accuracy of KNN falls back to 63.0%. The distance between countries
  is then measured in raw units: the PM2.5 exposure (µg/m³) and the clean-cooking share (%)
  span tens of units, log10 GDP per capita only about three, so wealth hardly counts.
- The SVM depends even more on scaling: without it, its RBF kernel works on the same raw
  distances, and it finds fewer than half of the countries whose exposure fell
  (sensitivity 45.7%). With scaling it gives the best leave-one-out result, 69.5%: it finds
  63 of the 94 countries whose exposure fell, correctly leaves out 76 of the 106 others,
  and when it predicts "fell" it is right in 67.7% of the cases.
- The same SVM validated by hold-out scores 57.5% with one random split and 75.0% with
  another: 17.5 points apart, from the choice of the 40 test countries alone.

**How sure.** With 200 countries, an accuracy near 70% has a binomial standard error of
about 3.2 points, so about ±6 points at 95%. KNN with k = 5 (68.5%) and the SVM (69.5%)
cannot be told apart, but both are about 15 points above the baseline, well beyond that
margin. With the 40 countries of a hold-out test set the margin is about ±14 points, so
both hold-out results agree with an accuracy near 70%, and neither is reliable alone; this
is why leave-one-out gives the main result. The settings were compared on the same
leave-one-out predictions, so the best of them is slightly optimistic; nested
cross-validation, an optional extension of the handout that was not done, would correct
this.

**Limits.**

- The model predicts from associations: it does not say why the exposure of a country
  fell. Among its errors, it misses several countries of Southeast Asia whose exposure fell
  (Viet Nam, Indonesia, Cambodia, Lao PDR, Myanmar), and it predicts a fall for some
  middle- and high-income countries where there was none (Japan, the Republic of Korea,
  Mexico, Iran). Features that describe a country's own development cannot capture, for
  example, pollution carried from neighbouring countries or desert dust.
- PM2.5 exposure is a modelled estimate, built from satellite data and models; its errors
  enter both the target and one of the features.
- The 10% threshold is a choice: a country whose exposure fell by 9.9% and one at 10.1%
  are in different classes. The page lets the threshold be changed.
- The countries are not independent: neighbours share trends, so the evidence is weaker
  than 200 separate cases would give.
