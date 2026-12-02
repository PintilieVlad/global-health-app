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
