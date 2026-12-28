# Revision history and original citation audit

## Offline verification

Extract the entire ZIP. In the directory containing this file, run the commands below with assertions enabled. Tests used Python 3.14.5 and NumPy 2.5.3. The first script needs only the Python standard library. The second uses NumPy. No content or account identifiers need to be downloaded.

```sh
python -B diagnostics.py
python -B tie_checks.py
python -B check_results.py
```

All derived tables under results/ should regenerate. The release manifest lists the distributed files.

## Empirical inputs

- data/body_counts.csv is the new aggregate extract from April 2024 Software Engineering and Code Review data. It has one row per site, evaluation year, prior upvote count and owner posting status. Only identified owners with positive IDs and answers predating the scoring year are eligible. An owner qualifies for Posted with at least one retained question or answer during the previous calendar year. Data are dates and counts. No identities, full post bodies or revision comments are redistributed.
- data/site_lists.csv, data/scores.csv, data/field_counts.csv and data/trace_coverage.csv are aggregate inputs or reference outputs from the original project. Their counterparts are in legacy_study/audit/results, legacy_study/ist_review/results and legacy_study/field/results. In scores.csv, n is the eligible inventory and m is the subset passing the posting screen. field_counts.csv groups field items, so repeated requests in one row must be weighted by items.
- Optional reconstruction uses DuckDB 2.0.1. Run `python -B prepare_body.py PATH_TO_SITES` where PATH_TO_SITES contains codereview and softwareengineering subdirectories. Each requires original PostHistory.xml plus the corresponding April 2024 date-only CSV extracts with columns Posts(Id, PostTypeId, OwnerUserId, dt), Votes(Id, VoteTypeId, PostId, dt), PostHistory(Id, PostHistoryTypeId, UserId, PostId, dt). The local inputs were produced from [Stack Exchange dumps](https://archive.org/download/stackexchange). The script compares Community IDs, associated posts and calendar years between XML and CSV. It regenerates body_counts.csv and source_hashes.csv. This optional step needs the original files and writes a new fingerprint manifest. The offline checks do not prove completeness of the underlying archive.

## Revision audit

A unit is one answer in an evaluation year. The history fields capture body edits and rollbacks (5 and 8). The original broader check covered types 4–9. They agree on the analysed answer years. [Code Review](https://codereview.stackexchange.com/users/-1/community) and [Software Engineering](https://softwareengineering.stackexchange.com/users/-1/community) identify account −1 as Community, which can also own anonymous edits. A negative identifier alone is insufficient to identify an automated change.

After the initial editor split, we inspected frequently occurring account −1 comments and added two exact marker checks. We removed account −1 body records whose normalized comment either equalled “commonmark migration” or matched the complete URL replacement pattern in prepare_body.py. This was an exploratory refinement after looking at the data. A later addition examines common tie orders and omitting both 2017 and 2020, prompted by the concentration of these markers. DESIGN.md preserves the earlier stage of the plan.

- body counts any body change. residual retains an answer-year if any unmarked event survives. link_only, markup_only and both_ops count disjoint excluded answer-years. A retained year can include a marked event. It is counted once.
- selfbody and otherbody record an owner event and an event by another positive ID. They may overlap. known counts the union. unknown_only has no positive editor ID. community_only requires exclusively −1 among recorded body editors. missing_without_known has a missing or other nonpositive ID besides −1. selfedit and otheredit exclude rollbacks.
- edit_years.csv and edit_pooled.csv contain fractional expected counts for 100 and 1,000 annual places. Full admits all identified owners. Posted requires prior-year posting. The same-score comparator assigns Posted's number of slots per score uniformly among all answers with that score. The sign of posted_minus_full is the reverse of the loss percentage in Table 7. The per_1000 column divides differences by all seven annual budgets and multiplies by 1,000.
- tie_sensitivity.csv contains exact feasible bounds for each outcome and the middle 95% of 50,000 common tie orders (seed 413903). Priorities are common across rules within a year, independent across years and simulated separately for each outcome. The ranges measure ordering uncertainty on a fixed archive. They are neither sampling intervals nor effects of deploying a rule. The check script verifies 560 annual counts by reusing the original cutoff table. The calculation itself also checks 168 earlier vote and revision values.

## Citation coverage

merge_rank_groups.csv gives the first and last rank positions at the cited answer's prior-year score. An item excluded for owner status has no rank. merge_diagnostics.csv partitions all 17 confirmed requests into excluded, below cutoff, partly covered at a tie, and guaranteed. All six expected counts reproduce the published inputs. An explicit reference cannot establish code adoption or developer productivity. The covered unit is a request and repeated citations may refer to the same answer.
