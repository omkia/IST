# Does recent author activity help prioritize Stack Overflow answers for software maintenance?

[Omid Mohammadi Kia](https://orcid.org/0000-0003-2225-4450) and [Mahmood Neshati](https://orcid.org/0000-0002-3953-4857)

Faculty of Computer Science and Engineering, Shahid Beheshti University

[2026 replication](legacy_study/context/README.md) · [2024–2025 GitHub sample](legacy_study/temporal/README.md) · [Project panel](legacy_study/panel/README.md) · [Revision audit](legacy_study/revision/README.md) · [Source preparation](legacy_study/README.md) · [Citation](CITATION.cff)

A queue of older answers can be ranked by last year’s votes. Should answers be excluded if the author did not post last year? We compared both rules on the same historical records. The answer depends on the review budget and the outcome a team needs to cover.

![Coverage curves for 37 GitHub and six GitLab merge citations, showing the dependence of both rules on annual capacity](legacy_study/panel/results/capacity.png)

**40 projects, 43 qualifying merged requests.** At 1,000 places a year, requiring a prior-year post covered three of the 37 GitHub references and unrestricted ranking covered none. At 10,000 places the corresponding expected counts were seven and 9.69. Among six GitLab references they were one and zero. These observations measure citation coverage. They do not measure verified repairs or labor savings.

**A different sampling frame.** On 40 sampled days in 2024–2025, 95 GitHub merges from 95 other repositories qualified. We kept a single April 2024 inventory fixed. The early advantage of requiring author activity did not recur at 1,000 places. At 10,000, the unrestricted rule reached ten citations and the restricted rule eight. Four were shared. Six were unique to unrestricted ranking and four to the restricted list. The comparison became eight versus eight after restricting the last update date. No single sample establishes an advantage across projects. The annual and frozen-list designs remain separate.

**A 2026 check on repeated references.** Four sampled blocks per month in January–October yielded 1,227 eligible merged requests in 1,204 repositories, but only 109 distinct answers. One answer appeared in 1,110 requests marked Bot. In the 99 requests without that label, the fixed Full list at 10,000 reached eight citations and Posted reached 5.46 in expectation. Separate searches using title tags reached 15.19 and 11.77 per 99 requests. Each search can reorder the inventory. These are different decisions and do not have the same total inspection cost. [Check the record counts, release-note comparison and ranking rules](legacy_study/context/README.md).

**Three Stack Exchange sites.** At 1,000 annual places the activity filter reduced expected subsequent upvotes in all 23 site-years. An alternative that prefers activity only at equal scores left pooled vote coverage within 0.07% of unrestricted ranking on each site. On Code Review, removing two categories of site-wide change reversed the revision comparison.

**Community responses and recorded work.** For the 2023 lists, 5,397 Full and 4,897 Posted answers had a dated acceptance by a different known account. The same 180 answers examined in the technical screen were checked separately for asker choices, votes and public accounts of use. These observations cannot validate every answer. A positive-time search on three Jira hosts reconciled 309 worklogs on 40 issues. Five issues linked directly to an eligible answer. Neither rule reached one of those five at 10,000 places. One bug could be traced from the discussion to the released source. See [measurements and limitations](legacy_study/bridge/README.md).

## Quick start

Use 64-bit Python 3.14. The archived run used CPython 3.14.5 on Windows. The standard analysis is offline once the dependencies are installed. It does not require credentials, raw archives or model calls.

```bash
git clone --branch v1.4.1 --depth 1 https://github.com/omkia/IST.git
cd IST
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` in Bash. If your Python command is `python3.14` or `py -3.14`, use that command to create the environment.

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The [runner](reproduce.py) verifies the archive, withholds 62 reference outputs and runs 29 scripts in a fresh directory. It compares all regenerated files and checks the original eight source tables, retained for continuity with [version 1.0.1](https://github.com/omkia/IST/tree/v1.0.1). Source-table numbers in the earlier release differ from the current manuscript.

| Command | Purpose |
| --- | --- |
| `python reproduce.py --verify-only` | Verify hashes without installing packages. |
| `python reproduce.py --strict` | Require byte equality for all 63 outputs, including vector and raster figures. |
| `python reproduce.py --output reproduced` | Save the calculations in a directory that does not yet exist. |

Keep Python assertions enabled. Numeric tolerances in the default run allow for rounding and formatting differences. If a graphic differs across systems, inspect the regenerated figure. The reference run reproduced 62 of 62 files exactly.

## Locate the evidence

| Manuscript | Input and definition | Results and checks |
| --- | --- | --- |
| Table 1 | [40-project selection](legacy_study/panel/panel.csv) and [search manifest](legacy_study/panel/data/manifest.csv) | [Per-project flow](legacy_study/panel/data/flow.csv) and [outcomes](legacy_study/panel/results/outcomes.csv) |
| Table 2 and Figure 1 | [Eligible requests](legacy_study/panel/data/items.csv), [prior scores](legacy_study/panel/data/scores.csv) and [capacity calculations](legacy_study/panel/capacity.py) | [Counts and contrasts](legacy_study/panel/results/capacity.csv), [direction changes](legacy_study/panel/results/direction.csv) and [independent verification](legacy_study/panel/capacity_check.py) |
| Table 3 | [Citation readings](legacy_study/panel/data/context.csv), [file-path counts](legacy_study/panel/data/paths.csv) and [effort screen](legacy_study/panel/data/issue_time.csv) | [Subgroups](legacy_study/panel/results/paired.csv), [sensitivity](legacy_study/panel/results/sensitivity.csv) and [omissions](legacy_study/panel/results/paired_omissions.csv) |
| Table 4 and Supplement S10 | [Sampling plan](legacy_study/temporal/PLAN.md), [frozen score frequencies](legacy_study/temporal/data/histogram.csv) and [linked requests](legacy_study/temporal/data/requests.csv) | [Later rankings](legacy_study/temporal/results/temporal.csv), [sampling uncertainty](legacy_study/temporal/results/weighted.csv) and [selection on merge status](legacy_study/temporal/results/merge_conditioning.csv) |
| Table 5 | [2026 selection and tag index](legacy_study/context/README.md) | [Coverage](legacy_study/context/results/coverage.csv), [sampling errors](legacy_study/context/results/uncertainty.csv), [title rotations](legacy_study/context/results/rotations.csv) [tie-order checks](legacy_study/context/results/capacity_bounds.csv) and [concentration](legacy_study/context/results/cluster_summary.csv) |
| Table 6 | [Site and year lists](legacy_study/audit/results/site_lists.csv) | [Original source Table 6](paper_tables.md) and [table checks](check_tables.py) |
| Table 7 and tie comparison | [Tie calculations](legacy_study/context/results/tie_summary.csv) and [benchmarks](legacy_study/ist_review/benchmarks.py) | [Vote comparisons](legacy_study/ist_review/results/comparison_summary.csv) and [tie bounds](legacy_study/evidence/results/verified_bounds.csv) |
| Table 8 | [Body changes](legacy_study/revision/data/body_counts.csv) | [Revision totals](legacy_study/revision/results/edit_pooled.csv) and [tie diagnostics](legacy_study/revision/results/tie_sensitivity.csv) |
| Technical screen and Supplements S2–S4 | [Two AI passes](legacy_study/audit/results/confusion.csv) and [recorded checks](legacy_study/ist_review/README.md) | [Estimates](legacy_study/evidence/results/precise.csv) and [sensitivity](legacy_study/ist_review/results/scope_sensitivity.csv) |
| Original project and Supplement S5 | [Earlier field sample](legacy_study/field/README.md) | [17 original merges](legacy_study/revision/results/merge_diagnostics.csv) and [effort](legacy_study/field/results/effort.csv) |
| Community responses and worklogs, Supplement S11 | [Grouped inputs and source verification](legacy_study/bridge/README.md) | [List totals](legacy_study/bridge/results/choices.csv), [reported experience](legacy_study/bridge/results/experience.csv), [time](legacy_study/bridge/results/work.csv) and [coverage](legacy_study/bridge/results/reach.csv) |

## Scope and reproducibility

The [2015–2025 release](https://github.com/omkia/IST/tree/v1.3.0) retains the original panel and capacity checks. The earlier project gitlab-org/gitlab is separate from the 40-project panel. [Supplementary panel notes](legacy_study/panel/README.md) explain the frozen extract and the optional, network-dependent reconstruction. The new request data omit direct account, answer and request identifiers. A separate provenance check identifies a public link from the JsDiff release notes. Public facts may still be linkable. The AI assessment of 180 answers and the exploratory reading of 43 references are separate procedures. The numerical agreement statistics compare two model passes only.

## Data provenance and scope

- **Stack Exchange.** The [April 2024 archive](https://archive.org/download/stackexchange) supplies the primary source. See [verified Posts and Votes digests](legacy_study/field/results/archive.csv) and [other site archives](legacy_study/results/external_sources.json). Follow-up on 2024–2025 edits uses the [revision service](https://api.stackexchange.com/docs/revisions-by-ids). Accounts were analyzed separately on each site.
- **Maintenance records.** The [field notes](legacy_study/field/README.md) document GitLab project 278964, a prefix of the [Public Jira Dataset](https://doi.org/10.5281/zenodo.15719919) by L. Montgomery, C. Lüders and W. Maalej (2025), three live Jira searches and a separate effort analysis of [Itemlet](https://doi.org/10.5281/zenodo.19411554) by M. Abebe and A. Rusiecki (2026). The two cited datasets are distributed by their providers under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived tables aggregate records and apply the outcome definitions described in the field notes.
- **Reproduction boundary.** Raw posts, account identifiers, issue text, case-to-post mappings and individual review records are excluded. The main run takes aggregate data, reduced project records and recorded decisions as inputs. It does not retrieve the original sample, repeat human or model judgments, launch a browser or query changing public services. The [source notes](legacy_study/README.md) explain the separate preparation steps.

## Citation

Mohammadi Kia, O., and Neshati, M. (2026). *Does recent author activity help prioritize Stack Overflow answers for software maintenance?*. Replication materials, version 1.4.1. [GitHub](https://github.com/omkia/IST/tree/v1.4.1).

Use the [citation metadata](CITATION.cff) and identify the tag or exact commit. Cite the source data providers when using their material. Source-specific terms continue to apply. No blanket license is granted for third-party content.
