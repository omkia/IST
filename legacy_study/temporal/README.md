# Later GitHub sample and alternative rankings

The [local plan](PLAN.md) and 40 UTC dates were committed privately before the first API call for this sample (workspace revision 42f7fb8). This was a retrospective study after seeing the initial 40-project analysis. It was never publicly preregistered. The calendar-weighted uncertainty diagnostic was added after the plan.

## What was held fixed

Freeze the retained April 2024 Stack Overflow inventory, require positive ownership and an answer written before 2023, and define Posted from questions and answers in 2023. Rank by 2023 upvotes or by cumulative upvotes through 2023, breaking ties uniformly. The cumulative check omits 24 votes dated before their answer across 16 answers. Both rankings use the same 33,948,150 answers before filtering and 12,828,055 after filtering. One list is evaluated across the entire observation period without annual refreshing. Snapshot ownership and survival are observed in the April release.

The day draw covers May 2024 through December 2025, two dates sampled without replacement per calendar month with seed 20260407. We used the [GitHub search API](https://docs.github.com/en/rest/search/search) with no repository qualifier. Search indexed merged pull requests created on each sampled UTC day. Check the literal domain, dates and status, require exactly one distinct valid matched answer, and check its owner and age. We did not limit searches to particular repositories or languages. All 40 searches completed. Search indexing and post-opening edits may change the observed set. The earlier cohort and this later sample use different selection frames and must never be combined as a random or annual time series.

## Run offline

Use Python 3.14 with assertions enabled in this folder. These three commands require only the standard library.

```text
python -B dates.py
python -B replay.py
python -B weighted.py
```

The root reproduction command invokes them after the baseline checks. The results directory contains a complete sensitivity table, including ties, switches, impact of omitting individual months or repositories, and a comparison using the earlier requests regardless of integration. Sampling and linkage stages are recorded in data/flow.csv. File data/manifest.csv records query URLs and hashes of returned pages, which may change on a new retrieval. File data/requests.csv uses local ordinal identifiers for answers and repositories. Day is an index into dates.csv. No account names, direct request identifiers or URLs of individual answers are provided. Public information can remain indirectly linkable.

- old marks a project from the initial GitHub panel. None of the 95 eligible records was from those projects. There is one record per repository in this sample. Consequently repository-weighted and pooled coverage coincide.
- bot uses only the API submitter type Bot, not a behavior classifier. maintenance matches the original title-or-label pattern. early_update requires a last update no later than one day after the merge. Restriction cannot date the first appearance of the link.
- recent is the 2023 score and lifetime counts upvotes from answer creation through 2023. The histogram stores score frequencies among all eligible answers and among those passing Posted. Files panel_scores.csv and panel_items.csv are unchanged inputs from the annual panel.
- Differences are Posted minus Full unless explicitly labeled. For each request, promoted sums positive probability changes and excluded_weight sums losses. A retained answer cannot be demoted when restricting the inventory at the same score and capacity. The lower and upper differences in temporal.csv are conservative bounds using individually guaranteed and possible inclusion, not sampling intervals.
- The weighted analysis uses date as the sampling unit and month as the stratum. Each sampled day represents half the number of days in its month. Let d be the sum of paired indicator differences or fractional equivalents on a day and n its number of eligible requests. Estimate R by the ratio of weighted totals of d and n. For each month of N days with two observations define e = d − Rn. Divide the sum of N²(1−2/N)(e1−e2)²/4 across months by the squared weighted denominator for an approximate variance. Include empty days. Output rates and linearized standard errors in percentage points. This diagnostic treats indexed records as fixed, uses only two days per month and does not address index omissions, textual misclassification, different calendar windows or the general population of software projects. A zero estimate of variability for a sparse comparison does not imply certainty.

## Optional reconstruction from sources

Use a separate copy and a private empty CACHE directory. In order, run the following commands. SNAPSHOT is the folder containing posts.parquet and votes.parquet from the original source preparation. The optional steps require requests, DuckDB and pandas, and previously generated article inputs. Do not mix different retrieval dates.

```text
python -B prepare_snapshot.py SNAPSHOT CACHE
python -B collect_days.py CACHE
python -B match_days.py SNAPSHOT CACHE ../panel/data/flow.csv
```

The collector checks pagination, query failures and duplicate IDs and pauses between calls. It keeps matching metadata in CACHE. Do not publish this private directory. Rerunning the live queries can yield different counts from the frozen files. Link parsing follows the original panel’s documented direct URL forms. A bare question, a comment anchor or an answer absent from the April release is insufficient. We neither inspected project code nor treated the citation as proof of successful reuse.
