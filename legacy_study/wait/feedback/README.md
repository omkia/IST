# Expanded transfer and feedback on owner actions

This extension keeps the five original archives, forecasts, 75 scenarios and calculator fixed at [v2.0.0](https://github.com/omkia/IST/tree/v2.0.0/legacy_study/wait). Eight further site archives appear in [sources.csv](sources.csv). All are drawn from the April 2024 [public Stack Exchange collection](https://archive.org/download/stackexchange). See the [extension plan](PLAN.md), recorded in the local research workspace at 06b1641 before inspecting the eight extracts or coding feedback. The initial test outcomes were known. This was an exploratory extension without public preregistration. The more detailed labels and optional mechanism examples were developed during the extension.

## Reproduce from reduced observations

Run `python run.py --strict` from the parent directory after installing its pinned packages. The program recreates the initial outputs, then calls additional.py and verify.py. The fixed text classifications are inputs. Re-running the calculations cannot independently validate judgments about meaning. Files under data follow the [parent dictionary](../README.md). Every site contributes its own histories, including pre-test activity. Only 2022 and 2023 observations enter the extension estimates.

| Output in ../results | Interpretation |
|---|---|
| expanded.csv | Case weights within frame. Site-local owner counts, Brier scores, event rates, combined predictions and reference policies per 100 cases. |
| site_contrasts.csv | Paired differences in Brier scores for Combined minus Posted or Recent. net_diff compares one day with selective seven days at q = 0.5 and c = 0.02 in units **per case**. Two post hoc comparisons are simple_diff (Recent minus Posted) and week_ceiling (maximum value of extending a universal day to a week at c = 0.02 per day with at most one unit per additional action and the same value of earlier actions). Both policy contrasts are per case. below counts sites with negative differences. |
| leave_site_out.csv | Omit one site and renormalize the remaining fixed weights. No estimates are refitted. |
| evidence.csv | One count per answer for owner action, feedback, acceptance and overlap. confirmed_by_both is the intersection of later and affirm. |
| report_slices.csv | Overlapping subsets of action cases. The later slice denotes a first action after day one. |
| report_scenarios.csv | Conditional replay. documented100 credits a whole review per strict report. all_affirm100 credits all W and C, potentially including later clarifications. required_extra is the share of the remaining eligible actions that would have to suffice for break-even with immediate review. Neither credit scheme measures review savings. |

The later frame contains the two original development sites at test time. original contains the three original external sites. new contains eight additional sites. external combines all eleven outside development. without_dba excludes Database Administrators from those eleven. combined includes all thirteen. The site estimand gives equal weight to included sites. The case estimand uses original site sample sizes. Interval endpoints are 2.5% and 97.5% quantiles of 5,000 paired owner draws stratified by site (seed 746128). They condition on sites and fitted values. The named comparisons share data.

## Outcome dictionary and reading instructions

Each line of ratings.csv links by site and **one-based data row**, excluding the header, to a seven-day owner action in the full site extract. No separate unlinked case was dropped. Later continuations require the prompting account on that same answer strictly after the first owner action, through 30 days thereafter.

- **again** marks any such return. **direct** requires a prompt, next owner action and next prompter comment in that order. Additional owner actions and other accounts break the sequence. Ties at feedback and additional comments at the index instant are excluded. The stream covers comments and owner body edits. Edits are marked as events without supplying a textual diff.
- **asker** requires the prompting account to own the parent question. **accepted** also requires a matching recorded accepted answer and a unique type 1 vote. **before**, **same_day** and **later** compare the vote day with the day of the first owner action. Later includes only days 1–30. An acceptance after day 30 can be outside all three. Acceptance is mutable and can concern an older part of the answer.
- **positive** and **difficulty** are nonexclusive, literal English phrase screens. The exact patterns are in link.py. A phrase can describe a failed attempt, another answer or a previous explanation. The screens are diagnostics, without human reference labels.
- **grade** records one OpenAI Codex reading per continuation. Inspect the same account’s feedback in context. Attribute positive credit only to the technical exchange. Exclude benefit clearly credited to an independent alternative, praise for the earlier answer alone and administrative redirection. If a distinct follow-up follows a clear resolution, retain that resolution. Unresolved difficulty on the same task after partial benefit is mixed. **early** indicates W or C already supported by the first returning message. Strict documentation requires early and direct. The reading view used opaque case keys, with forecasts, owner groups, site names and acceptance hidden. Cases entered in availability batches sorted by hashed key. Topic could still identify the community. The view shortened long context and masked links and account mentions. Longer feedback and uncertain cases were checked in more detail. No human annotation reliability is claimed.

| Code | Decision criterion |
|---|---|
| W | A reported working result consistent with the advice, including a tentative report that a change appears to work. |
| C | Clear understanding, resolution or acknowledgment of a specific useful correction, without an explicit working result. |
| T | Appreciation, assent or intent to try without a substantiated benefit. |
| M | Mixed or partial benefit with a material reservation or remaining issue. |
| N | Continuing difficulty, objection or rebuttal. |
| U | Other or indeterminate, including a different solution, further context or uncertain attribution. |
| - | No observed continuation. Usefulness is unknown. |

## Optional reconstruction from the archives

Use a separate working copy. For each of the 13 archives in the two sources.csv files, put SITE.stackexchange.com.7z in a private RAW directory and extract Posts.xml, PostHistory.xml, Comments.xml and Votes.xml under RAW/SITE. Use the site names from the CSVs. From the parent directory run `python -B feedback/link.py RAW PRIVATE emacs` and repeat for each other site, substituting the directories and site names. Keep PRIVATE and RAW outside the repository. This reads the frozen original site extracts and regenerates the new ones. It checks catalog digests, matches all test cases on owner, predictors and timing, and emits private reading files and machine-coded indicators. Do not distribute those private files. To audit, join the private indicator rows to ratings.csv on site and row. For a fresh reading, withhold identifiers and all outcomes other than the exchange. Retain the reduced labels separately. The archive is a snapshot and cannot recover deleted conversations.

## Optional technical checks

Two examples were selected after reading for testability. These original, isolated examples test mechanisms using new inputs. They provide no sample-wide success estimate. Run in an empty scratch directory with copies of the files from probes. No original comments or project files are required.

- With Node.js 24.10.0, run `npm install --ignore-scripts --no-save @electric-sql/pglite@0.3.15` and `node scope.mjs`. In embedded PostgreSQL 17.5, the invalid join scope raises 42P01. Reordering and an explicit cross join return the same two expected rows.
- With Vim 9.1 (patches through 2081), run `vim -Nu NONE -U NONE -i NONE -n -es -S options.vim` and read test.log. Unescaped whitespace raises E518. Both compact and escaped expressions return the expected string. The engine is Vim, not a reconstruction of another editor build.

The examples are outside the default Python run. Their code hashes are checked by the manifest. No user-supplied program from a thread is executed.
