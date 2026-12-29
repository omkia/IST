# Which selection rule, and which unit of evidence?

This extension implements the [locally recorded plan](PLAN.md) (private workspace commit 5c6e261). The plan preceded retrieval of the 2026 records, after the v1.3.0 results. There was no public preregistration. The release-note comparison, additional title rotations, application of the third rule to the earlier samples, and some sensitivity subsets were added during analysis. No participants or policy assignment were involved.

## Reproduce the comparisons

Use the root runner or run the following in a fresh checkout. These four scripts use standard Python and frozen inputs. They require no credentials.

~~~powershell
python legacy_study/context/draw.py
python legacy_study/context/tie.py
python legacy_study/context/replay.py
python legacy_study/context/verify.py
~~~

**Shared list.** Full uses 2023 upvotes. Posted first restricts the pool to owners who posted in 2023. Tie gives their answers priority only within equal scores. A hard screen can promote a lower-scoring answer. Tie never does. We hold fixed the [earlier inventory](../temporal/README.md) of 33,948,150 answers. The separate annual checks use the corresponding site-year score groups.

**Title search.** Each request gets a different ranking. Strip URLs, lowercase the title and scan ASCII letter/digit runs containing a letter and at least two characters. Find whole-token matches to whole question tags in the April 2024 archive. Choose the most frequent qualifying tag by eligible answer count, breaking equal counts in alphabetical order. Require at least 1,000 answers. Give matching answers priority, applying the three rules within the two tiers. A missing match gives the fixed ordering. This diagnostic uses no request body to construct a query. Title availability at the beginning of a task is unknown. A team paying for a shared list and one searching for each separate task face different total costs.

**Ties.** Within a tier, if b precede the target score and t candidates tie, the probability of inclusion is max(0, min(K−b, t))/t. Count all preceding tiers in b. Posted assigns zero to ineligible authors. Tie subdivides each score group by prior posting before uniform selection. Apply the same latent order within ties when comparing lists. Each answer from a recently posting author can only gain from the screen. Its expected gain is the difference of inclusion probabilities. A loss equals the Full probability of an answer from the excluded group. These are counts of references, including fractions. They are not time savings.

**Sampling.** Search blocks are the sampling units. In each of ten months we sampled four of eight consecutive blocks. Each calendar day had inclusion probability 1/2. For a contrast, let y be a block sum of paired differences, n its eligible count, and r the total difference divided by the combined count. For each month take the sample variance of y − r n over its four blocks. Multiply by 8² × (1 − 4/8) / 4 and sum across months. Divide the square root by twice the combined eligible count. Multiply by 100 for percentage points. This linearization targets the finite indexed month frame conditional on the retained records, not all maintenance work. Few blocks and rare links can give unstable standard errors or zeros. Title rotation is a diagnostic that depends on the realized sequence. Do not treat its standard errors as design inference or an exact test. Do not pool the three project study designs.

## Inputs and outputs

| Path | Meaning |
|---|---|
| blocks.csv, data/manifest.csv, data/flow.csv | Inclusive UTC blocks, public search page sizes and fingerprints, then domain, explicit link, type, unique-answer and historical eligibility checks. |
| data/targets.csv | One request per row in opening order. Cluster is the sampled block index. Repository, answer and tag numbers are local codes. Score is the eligible answer’s 2023 upvotes. Posted indicates a 2023 question or answer. Maintenance and early_update reuse the earlier definitions. Bot is the API account type, not a person detector. Prior_repo flags the original 20 GitHub projects or 95 calendar repositories. Prior_answer uses the calendar sample only. Bodyless means the literal domain is absent from the title. Key is the selected tag, probe is the next chronological request’s tag with wraparound. Zero means no match. The match flags indicate whether that tag belongs to the target’s parent. |
| data/frequencies.csv, data/matches.csv | Score counts by tag, all (n) and recently posting (m). Positive intersections between target and selected tags in the subgroup without the Bot label. All other intersections in that subgroup are zero. |
| data/duplicate_check.csv, data/visible_check.csv | Checks of the recurring JsDiff reference, in two selected January blocks. Page totals and fingerprints, count with the link, bot count, and counts matching 15 tokens immediately before, after or on both sides. The initial raw markup check is retained. The second strips HTML tags before tokenization to remove duplicated anchor text. Both compare lexical runs, not semantic similarity. |
| results/tie_year.csv, results/tie_summary.csv, results/earlier.csv | Yearly and pooled votes under all three rules, recent-owner answer counts, and earlier citation comparisons. Tie preserves the selected prior score distribution by construction. Differences in subsequent votes are empirical. |
| results/coverage.csv | Expected citations reached by each rule, gains, losses and overlap. Task fixed uses one ranking. Key uses each title separately. Probe uses the next title assigned before subset filtering. A distinct answer contributes its first chronological record. Subsets overlap. No_bot removes only accounts marked Bot. |
| results/uncertainty.csv, results/omissions.csv | Paired differences in percentage points with linearization errors, and raw count differences after omitting a unit at a time. |
| results/rotations.csv | Offset zero uses the observed non-Bot title order. Offsets 1 to 98 use every nonzero cyclic shift within that subgroup. There is no exchangeability assumption or randomization claim. |
| results/capacity_bounds.csv | Exploratory check added after v1.4.0. In each calendar sample, omit requests with a Bot label. For each fixed-list capacity from 1,000 to 10,000, count a citation as certain if its worst rank fits and possible if its best rank fits. Declare a strict ordering only when the certain count of one exceeds the possible count of the other. Unresolved intervals do not imply equivalence. Bounds hold for all tie orders within the observed samples. Adjacent capacities reuse the same data. The final interval favoring Full starts at 8,432 in 2024–2025 and 1,187 in 2026. These endpoints are not deployment thresholds. |
| results/independent.csv, results/cluster_summary.csv | Independent slot-by-slot group allocation with consistency checks against the previous study, and repeated-reference counts. |

## Optional source reconstruction

Use a separate private folder outside version control for raw data. You need the prior Stack Overflow posts cache (BASE), the [temporal extraction](../temporal/README.md) with its private linked records and frozen.parquet (PREVIOUS), Python with pandas, DuckDB and requests, and a new local CACHE. Use distinct directories. In the following commands substitute their paths for the upper-case placeholders. The full pipeline reads the public GitHub API and may be slow. The online stage is optional for numerical reproduction.

~~~powershell
python legacy_study/context/collect.py CACHE
python legacy_study/context/index_tags.py CACHE BASE PREVIOUS
python legacy_study/context/link.py CACHE BASE PREVIOUS
python legacy_study/context/trace_notes.py CACHE
python legacy_study/context/trace_notes.py CACHE --visible
~~~

Use the earlier frozen extract for comparing exact results. The [search API](https://docs.github.com/en/rest/search/search) indexes surviving text. It can change. Direct URLs and titles are excluded from the numbered request data. The diagnostic code names one public documentation link to verify its provenance against the [JsDiff 8.0.0 release notes](https://github.com/kpdecker/jsdiff/blob/v8.0.0/release-notes.md). The repeated-reference check requires the same search membership as the cached collection. Never interpret absence of the Bot label as confirmed human authorship, a release-note link as proof of use, or a match in the query experiment as evidence of deployment.
