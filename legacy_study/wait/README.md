# When is it worth waiting for clarification on older software answers?

**Replication release 2.1.0** · Omid Mohammadi Kia and Mahmood Neshati · Shahid Beheshti University

This study concerns a choice after someone questions an older software answer. The forecast estimates whether its owner will comment or edit. A separate simulation asks how long it might be worth waiting. No participants were recruited, surveyed or assigned to an intervention. No helpfulness, repair time or productivity observation was fabricated. Counts of simulation draws do not increase the empirical sample.

[Protocol](PLAN.md) · [Input sources](sources.csv) · [Forecast scores](results/forecast.csv) · [Decision scenarios](results/hypothetical_grid.csv) · [Simulation check](results/simulation.csv) · [Timing figure](results/waiting.pdf)

## Feedback and transfer across thirteen communities

The [feedback extension](feedback/README.md) tests the fixed forecasts on eight additional sites, with both case and site weights. It links timely owner actions on all thirteen sites to later reports from the same prompting account. [Outcome counts](results/evidence.csv) distinguish working results from clarification and polite acknowledgments. Unobserved feedback remains unknown. See the [paired differences](results/site_contrasts.csv), [credit scenarios](results/report_scenarios.csv) and [additional source manifest](feedback/sources.csv). The calculator and original five-site results are unchanged from v2.0.0. The archive instructions below describe the initial five sites.

## Reproduce the study

Use this directory as the working directory. In a clone of the broader project, first change into `legacy_study/wait`. Python 3.14.5 and the supplied pins were used on Windows. The standard run requires no internet after dependency installation. It verifies all checksums, runs in a temporary directory, compares CSVs and reports exact equality. Strict mode also requires byte equality of the rendered files. Other platforms may differ in rendering and floating-point details.

~~~bash
python -m pip install -r requirements.txt
python run.py
python run.py --strict
~~~

Open `results/calculator.html` in a browser to explore the fitted model offline. The controls set assumed costs and sufficiency. It uses no test outcomes and sends no data anywhere. The option of selecting the deadline is exploratory.

| Source | Role |
|---|---|
| study.py | Development estimates, later and external tests, owner bootstrap, 75 scenarios and paired Monte Carlo decisions |
| checks.py | Independent grouped probability calculations, policy disagreements, misspecification, alternative smoothing and deadline choice |
| deadlines.py | Extension costs, contrasts with one day, plot data and a vector and raster figure |
| calculator.py and template.html | Offline calculator built from eight training groups per deadline |
| extract.py and windows.py | Optional independent extraction paths. Rebuilding the reduced inputs requires the five source archives. |

## From the archives to cases

Use the April 2024 releases in [sources.csv](sources.csv). This manifest lists the official Internet Archive URL, bytes and SHA-1 recorded in the catalog. Cite Stack Exchange and contributors. Check the original [source terms](https://archive.org/details/stackexchange) and [schema](https://meta.stackexchange.com/questions/2677/database-schema-documentation-for-the-public-data-dump-and-sede) before reuse. No source text, public account IDs or permanent post keys are distributed. Account codes are site-local pseudonyms for repeated observations. They are not guaranteed anonymous. Do not try to identify contributors.

For a fresh extraction work on a copy. Place each archive in a private folder ROOT as SITE.stackexchange.com.7z. Extract Posts.xml, PostHistory.xml and Comments.xml into ROOT/SITE. Use the site names below. Both scripts write to the data directory. The first checks the compressed archives. The second reconstructs event times with joins and checks the joint distribution of outcomes by year, distinct from the direct chronological algorithm.

~~~bash
python extract.py ROOT softwareengineering codereview sqa devops dba
python windows.py ROOT softwareengineering codereview sqa devops dba
~~~

### Reduced observations

For each of the five sites, data/SITE.csv contains one answer at its first qualifying prompt in 2017–2023. A prompt is a comment with an ASCII question mark from another positive account on an answer at least 365 days old. Reference time is the retained timestamp. Only strictly earlier activity is eligible as input.

| Variables | Meaning |
|---|---|
| owner, year, embargo | Shuffled site-local code, prompt year, and exclusion from training in the final 30 days of 2020 |
| posted, recency, focal | Any question or answer by the owner on site in 365 days, recency of any comment (2 within 30 days, 1 over 30 through 365, 0 otherwise), and comment on this answer within 30 days |
| old3, wording, clean | Answer at least 1,095 days old, case-insensitive word screen in extract.py, and a question mark surviving URL removal |
| next7, edit7, comment7 | Owner made the unique next comment in seven days, any owner body edit in seven days, and any owner comment in seven days |
| action1, action7, action30 | At least one owner comment or owner type 5 edit on the answer in the indicated number of 24-hour days |
| minutes | Time to first action rounded up to a minute and capped at 43,200. Use the separate event indicators to distinguish a censored case. |

Flow files give all answers, positive owners, comments on those answers in 2017–2023, age-eligible comments, other known accounts, punctuation matches and retained answers. Window files report activity during the seven days before and after each prompt, with both and after-only counts. The preceding week is descriptive.

## Reading the outputs

- **profiles, forecast, calibration, contrasts, sensitivity, shrinkage, windows.** Empirical results only. The temporal test uses Software Engineering and Code Review in 2022–2023. Transfer uses SQA, DevOps and DBA in the same years. The pooled rates weight cases. An owner is identified within site. The Brier contrast is Combined (cross) minus the named comparator. Bounds are paired owner bootstrap percentiles on the test frame.
- **model.** Cell probabilities and mean capped waiting days for each horizon from 2017–2020 only. Cross cell number is six times posted plus twice recency plus focal. The smoothing weight is 20. The 2021 validation set does not update the model.
- **hypothetical_grid, paired, stress, robustness.** Conditional decisions and net value per case, expressed in units of one independent review. Value is q times the action indicator minus c times waiting days for a delayed review and zero for immediate investigation. The reference setting uses q=0.5, c=0.02 and seven days. The strongest fixed policy here uses the better of always and never waiting at that deadline in hindsight. The denominator for break-even is the number of timely actions under the fixed reference choices.
- **simulation.** Heterogeneous hypothetical decisions under 60 equally weighted positive-q profiles and three adherence levels. Ten thousand simulated decisions per profile per test set. Reuse cases and random values across policies. Exact means and Monte Carlo standard errors check implementation conditional on inputs.
- **horizons, frontier, misspecification, deadlines, extras, figure_values.** Exploratory diagnostics. The first compares decisions allowing immediate, one-, seven- or 30-day deadlines. The hindsight fixed policy is recomputed once from the observed frame. Bounds on this comparison hold the chosen comparator fixed. Frontier uses disagreements between fixed reference policies and permits arbitrary sufficiency by action. A blank threshold means the denominator is zero. Deadlines reports the incremental cost threshold of extending a uniform wait. Figure values are in units per 100 cases.

The [local protocol](PLAN.md) was fixed in the research workspace (b31a0c5) before event extraction. It was not publicly preregistered. The authors had used the first two sites in earlier studies of answer ranking. The first four extracts were inspected before the DBA download finished. The alternative deadline analysis, pre-prompt comparison, policy bounds, expanded sufficiency stress tests and smoothing checks followed inspection. None changed the forecast or the primary contrast. The older ranking release [v1.4.1](https://github.com/omkia/IST/tree/v1.4.1) is separate. Its Stack Overflow, GitHub, GitLab, Jira and technical rating records are not inputs here.
