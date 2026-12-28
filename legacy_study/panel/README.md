# Which cited answers would a review list reach?

This directory covers the 40-project panel in the main article and Supplement S7. The unit is a pull or merge request that cites a single eligible Stack Overflow answer.

## Reproduce the frozen calculations

Run in this directory with Python assertions enabled. Only pandas and NumPy are required for the offline run. The tested versions were Python 3.14.5, pandas 3.0.6 and NumPy 2.5.3.

```text
python -B analyze.py
python -B paired.py
python -B verify.py
python -B capacity.py
python -B capacity_check.py
```

The first command recreates the descriptive summaries and individual rank intervals. The second recalculates the entire set of 258 inclusion probabilities with integer sums and fractions, compares the results and computes paired differences. The third checks panel membership, denominators, effort availability, path and text coding, and the reported counts. The fourth command produces the budget comparisons and Figure 1. It also needs Matplotlib. Use the root requirements file for pinned versions. The final command checks direction ranges by testing the endpoints of every linear segment with rational arithmetic. No external API or credential is needed.

## Sampling and timing

The [local plan](PLAN.md) preceded matching and outcome analysis. The initial search counts for some projects and the original GitLab study were known. This follow-up is observational, purposive and unregistered. The fixed panel lists 20 GitHub repositories and 20 projects on six public GitLab installations. We used the canonical project react/react-native for the selected facebook/react-native (same repository 29028775). GitLab.com was inaccessible in this collection. The earlier gitlab-org/gitlab results stay separate. All 40 searches completed, including nine returning no hits. Zero hits cannot distinguish missing references from incomplete indexing.

- The [GitHub search API](https://docs.github.com/en/rest/search/search) queried PR titles and bodies. See the [query syntax](https://docs.github.com/en/search-github/searching-on-github/searching-issues-and-pull-requests). We checked the recorded merge timestamps against separate merged-only searches across all 570 hits. Both lookups use GitHub indexing. This checks status consistency, without independent verification of commits.
- We searched [GitLab merge requests](https://docs.gitlab.com/api/merge_requests/) by title or description and used merged state for integration. Two older records in the unfiltered results lacked a merge timestamp. All six eligible merges had dates. Elapsed days run from opening to merge. Released durations are rounded to hundredths of a day. Thresholds were evaluated using the original timestamps. Within 30 days includes all eligible requests in the denominator here. Off-platform integration, discarded changes and later edits remain possible.
- We looked for [GitLab tracked time](https://docs.gitlab.com/user/project/time_tracking/) on merge requests, on issues designated for automatic closure by each of the six merges, and in separate [issue searches](https://docs.gitlab.com/api/issues/) across the 20 GitLab projects. These are distinct searches, potentially overlapping. The wider issue search audits availability only. No labor rate is estimable from the panel.
- The [Stack Exchange archive](https://archive.org/download/stackexchange) and [original replication repository](https://github.com/omkia/IST/tree/ad3cbd69f79452acf94ede2a9a10c8549d1b1300) provide the data source and processing context. Restrict to requests opened in 2015–2023. Verify the matched post is an answer, check any parent, require exactly one distinct valid answer, a positive owner ID and creation before January 1 of the previous year. Compute posting and upvotes in that previous calendar year. Ownership and survival come from the retained snapshot. Post-opening edits can introduce links.

## Inputs

| File under data | Interpretation |
|---|---|
| flow.csv | All projects, canonical name, hosting service, selection funnel and missing, zero and positive labor fields. Counts of distinct answers are per project. |
| manifest.csv | Search requests, response hashes, dates and page sizes from 28 December 2026 UTC. Live contents can change. |
| items.csv | One eligible request per row. Row numbers order openings chronologically. Answer numbers link repeats inside the extract only. P01–P20 are GitHub. P21–P40 are GitLab. |
| scores.csv | For each year and prior score, n and m count candidates under Full and Posted. Derived from the original grouped Stack Overflow score input. |
| crosscheck.csv, crosscheck_manifest.csv | Merged-only search agreement and fingerprints in blocks of four repositories, starting at index zero. |
| issue_time.csv | Row zero denotes separate domain searches. Positive row numbers refer to merge-specific closure lookups. A zero time entry is uninformative about actual work. |
| paths.csv | File counts for nine GitHub maintenance candidates and four accessible GitLab merges. Two GNOME detail lookups returned HTTP 406. Missing paths never count as observed absences. |
| context.csv | Exploratory single AI reading of all 43 merged references. Each positive flag records explicit credit for a specific contribution, including documentation. The brief rationale is an interpretation. |

In items.csv the merged and closed fields are mutually exclusive. The latter means closed without a recorded merge. An early update is a last update no later than one day after merge. Blank durations and blank update flags are inapplicable or unknown. The title field is a binary match. Maintenance includes titles or labels with the token variants in collect.py. A calendar delay includes queue time. It cannot measure hours of work. All direct account, answer and request identifiers and free-text excerpts are omitted from this release. These public traces may still be linkable.

## Reading the results

- In results/ranks.csv, best and worst are the first and last possible positions in the tied group. Empty ranks indicate exclusion before ranking. At capacity K, the inclusion probability is the fraction of these positions no larger than K. The expected count sums those fractions over the same merged requests under each rule.
- In results/paired.csv, the difference is Posted minus Full. Bounds use per-item guaranteed and possible inclusion, not sampling intervals. The paired_omissions file excludes one contributing project or opening year at a time. These checks do not model a population of repositories.
- The primary comparison uses 1,000 and 10,000 annual places. The 100,000-place list is a sensitivity. The sensitivity table reports the arithmetic mean of coverage fractions across projects contributing at least one included merge. The project table retains empty projects with undefined shares. Empty strata have zero total observations and no estimable rate. The distinct-answer check keeps the earliest opened merged request per answer and platform.
- The contextual reading, path analysis, merged-only verification, broader issue audit and year omissions were added after the original plan. Codex inspected a window of up to 165 preceding and 135 following characters around each answer URL, with whitespace collapsed. It could see prior results. Explicit credit for a method, example, inspiration or implementation counted. A bare cross-reference, general help, permission request or description of a problem did not. No claim is made about inter-rater reliability. The [study by Zampetti and colleagues](https://doi.org/10.1109/ICPC.2017.30) motivates separating references by purpose.
- The path audit used [GitHub file lists](https://docs.github.com/en/rest/pulls/pulls#list-pull-requests-files) and GitLab diff metadata. Regexes in verify_api.py classify likely test paths and non-test source extensions. No code ran. A matching filename does not establish reuse, test execution or correctness.

## Optional source reconstruction

Use a separate working copy and a new private cache. The acquisition scripts additionally used requests 2.34.2 and DuckDB 2.0.1. From this directory pass actual paths in place of CACHE, SNAPSHOT and ORIGINAL.

```text
python -B collect.py CACHE
python -B link.py CACHE SNAPSHOT ORIGINAL/legacy_study/ist_review/results/scores.csv
python -B verify_api.py CACHE
python -B issue_time.py CACHE
python -B context_audit.py CACHE
```

SNAPSHOT needs posts.parquet, legacy/answers.parquet and legacy/v2014.parquet through legacy/v2022.parquet as prepared by the [original study](https://github.com/omkia/IST/blob/ad3cbd69f79452acf94ede2a9a10c8549d1b1300/legacy_study/README.md). ORIGINAL points to that repository. Raw source preparation is outside the frozen offline analysis. Keep the cache private. The scripts write identifiers, reference fragments and inspection excerpts to it. Do not mix caches from different retrieval dates. Recheck row mappings, missing responses and context coding before comparing a fresh extract. Live API changes can invalidate row numbers and the checks tied to the frozen data. A hash fingerprints the response received and cannot reconstruct it.

## Interpretation

These are retrospective coverage calculations and recorded workflow events. The sample contains no policy assignment and no comparable positive labor observations. It supports no claim that either strategy increased verified repairs per person-hour.


## Additional comparisons

The full capacity curve uses all integer budgets from 1,000 through 100,000, evaluating rank intervals exactly at the slope changes and plotting linear segments on a logarithmic horizontal scale. The displayed series also samples the intervening budgets. At each score the score-matched benchmark draws as many slots as Posted would allocate, uniformly among all candidates with that score. The proportional rule uses one place per 1,000 Full candidates, rounded independently by year. The common budget is then applied to both lists and the benchmark. These are exploratory checks for the same merged requests. The central panel estimates are checked in verify.py.
