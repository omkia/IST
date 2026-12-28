# Whose answers still earn votes?

**Measuring recognition after posting gaps in three software communities**

[Omid Mohammadi Kia](https://orcid.org/0000-0003-2225-4450) and [Mahmood Neshati](https://orcid.org/0000-0002-3953-4857)

Faculty of Computer Science and Engineering, Shahid Beheshti University

[Main tables](paper_tables.md) · [Data dictionary](legacy_study/DICTIONARY.md) · [Source preparation](legacy_study/README.md) · [Citation](CITATION.cff)

An answer can keep attracting votes after its author stops posting. On Stack Overflow, the share of all answer upvotes going to older answers by authors with a posting gap rose from **8.79% in 2014 to 37.68% in 2023**. Over the same period, the proportion of those eligible authors who received an upvote fell from **28.33% to 15.90%**. These measures have different denominators. A growing share of votes can reach a shrinking fraction of authors.

![Annual shares of upvotes and authors receiving votes, alongside upvote counts for authors with a posting gap and those who did not return during the vote year](legacy_study/figures/recognition.png)

The repository reproduces the article’s quantitative analysis from grouped observations. It includes the eight main tables, both figures, annual comparisons, sensitivity analyses and checks against public maintenance records. **The main run works offline** once Python and the dependencies are installed. It requires no API key, account or model access.

## Quick start

Use 64-bit Python 3.14. The reference run used CPython 3.14.5 on Windows. Version 1.0.1 pins the plotting dependencies as well as the analysis libraries. The data and calculations are unchanged from 1.0.0.

```bash
git clone --branch v1.0.1 --depth 1 https://github.com/omkia/IST.git
cd IST
python -m venv .venv
```

Activate the environment with `.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` in Bash. If your Python command is `python3.14` or `py -3.14`, use that command to create the environment.

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

The [runner](reproduce.py) checks file digests, copies the calculation inputs to a temporary directory, withholds all 27 reference outputs and runs 13 scripts. It compares 23 CSVs and four figure files, then checks the 58 printed data rows across [Tables 1–8](paper_tables.md). The reference run ended with the following lines.

```text
Verified 8 tables and 58 data rows at printed precision.
Verified 169/180 initial AI agreements, 23 site-years and 17 linked merged requests.
Rebuilt 27 outputs. Exact file matches: 27/27.
```

| Command | Use |
| --- | --- |
| `python reproduce.py --verify-only` | Check [SHA-256 digests](SHA256SUMS.txt) with the Python standard library. |
| `python reproduce.py --output reproduced` | Retain a fresh working tree for inspection. Choose a directory that does not exist. |
| `python reproduce.py --strict` | Require byte equality for all 27 regenerated files. |
| `python check_tables.py` | Check the supplied tables and selected headline counts without rerunning the simulations. |

Keep Python assertions enabled. The ordinary run checks column names, row order and text. It allows numeric differences up to `1e-9` in relative or absolute terms and requires exact agreement at manuscript precision. Plot rendering may vary by system. A warning about different figure bytes calls for visual comparison. Use strict mode to make any such difference fail the run.

## Find a result

| Article | Calculation or check | Data and results |
| --- | --- | --- |
| Tables 1–3 and Figures 1–2 | [Annual accounting](legacy_study/analyze.py) and [plotting](legacy_study/figures.py) | [Annual measures](legacy_study/results/annual.csv), [age rates](legacy_study/results/age_rates.csv), [portfolios](legacy_study/results/portfolios_expanded.csv), [vector and raster figures](legacy_study/figures) |
| Tables 4–5 | [Site endpoints and decomposition](check_tables.py) | [External site counts](legacy_study/results/external.csv), [age groups](legacy_study/results/external_ages.csv), [decomposition](legacy_study/results/common.csv) |
| Section 4.5 | [Within-question diagnostics](legacy_study/diagnostics.py) | [Grouped comparisons](legacy_study/results/matched.csv) from the source stage |
| Tables 6–7 | [Fractional selection and pooling](check_tables.py) | [Prior score groups](legacy_study/ist_review/results/scores.csv), [site-year list totals](legacy_study/audit/results/site_lists.csv) |
| Table 8 and Supplement S1 | [Benchmarks](legacy_study/ist_review/benchmarks.py), [year sensitivity](legacy_study/ist_review/stability.py) and [ties](legacy_study/evidence/ties.py) | [Annual comparisons](legacy_study/ist_review/results/comparisons.csv), [summary](legacy_study/ist_review/results/comparison_summary.csv), [tie bounds](legacy_study/evidence/results/verified_bounds.csv) |
| Section 4.9 and Supplement S2 | [Agreement](legacy_study/audit/estimate.py), [paired bootstrap](legacy_study/evidence/precision.py) and [scope sensitivity](legacy_study/ist_review/scope.py) | [Confusion matrix](legacy_study/audit/results/confusion.csv), [final estimates](legacy_study/evidence/results/precise.csv), [additional checks](legacy_study/ist_review/results/scope_sensitivity.csv) |
| Supplements S3–S4 | [Behavioral fixtures](legacy_study/evidence/README.md) and [browser measurements](legacy_study/ist_review/README.md) | [Source checks](legacy_study/evidence/results/sources.csv), [layout measurements](legacy_study/ist_review/results/browser.csv) |
| Section 4.10 | [Alternative definitions](legacy_study/analyze.py) | [Vote ledger](legacy_study/results/ledger.csv), [first-quarter comparisons](legacy_study/results/jan_mar.csv) |
| Section 4.11 and Supplement S5 | [Field protocol](legacy_study/field/README.md) and [calculations](legacy_study/field/analysis.py) | [Selection flow](legacy_study/field/results/flow.csv), [citation coverage](legacy_study/field/results/trace_coverage.csv), [recorded effort](legacy_study/field/results/effort.csv) |

## Interpret the comparisons

An **older answer** was posted at least two calendar years before the outcome year. A **posting gap** means its identified owner posted no retained question or answer during the preceding calendar year. Reading, voting or later returning to the site remain possible. Recognition is measured by retained upvotes.

The list analysis ranks eligible answers by prior-year upvotes and shares cutoff positions across ties. At 1,000 places, requiring recent posting reduced expected vote coverage in all **23 site-years**. The comparison spans Stack Overflow in 2015–2023 and Software Engineering and Code Review in 2017–2023. The [benchmark notes](legacy_study/ist_review/README.md) define the four selection rules and the alternative capacity of 0.1% of eligible inventory.

The 180-answer assessment preserves aggregate judgments from two AI passes. Agreement of 169/180 and nominal kappa of 0.872 describe those two passes. The [human review note](legacy_study/human/README.md) describes the separate qualitative assessment. The estimated difference in central errors was 1.65 percentage points, with a 95% case bootstrap interval from −2.67 to +6.15. The data establish neither superiority nor equivalence.

The field analysis traces citations to **17 merged GitLab requests**. Neither selection rule covered any of them at 1,000 or 10,000 places. Sparse time records prevent an estimate of the effect of either rule on maintenance productivity.

## Data provenance and scope

- **Stack Exchange.** The [April 2024 archive](https://archive.org/download/stackexchange) supplies the primary source. See [verified Posts and Votes digests](legacy_study/field/results/archive.csv) and [other site archives](legacy_study/results/external_sources.json). Follow-up on 2024–2025 edits uses the [revision service](https://api.stackexchange.com/docs/revisions-by-ids). Accounts were analyzed separately on each site.
- **Maintenance records.** The [field notes](legacy_study/field/README.md) document GitLab project 278964, a prefix of the [Public Jira Dataset](https://doi.org/10.5281/zenodo.15719919) by L. Montgomery, C. Lüders and W. Maalej (2025), three live Jira searches and a separate effort analysis of [Itemlet](https://doi.org/10.5281/zenodo.19411554) by M. Abebe and A. Rusiecki (2026). The two cited datasets are distributed by their providers under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived tables aggregate records and apply the outcome definitions described in the field notes.
- **Reproduction boundary.** Raw posts, account identifiers, issue text, case-to-post mappings and individual review records are excluded. The main run takes archived aggregates and recorded decisions as inputs. It does not retrieve the original sample, repeat human or model judgments, launch a browser or query changing public services. The [source notes](legacy_study/README.md) explain the separate preparation steps.

## Citation

Mohammadi Kia, O., and Neshati, M. *Whose answers still earn votes? Measuring recognition after posting gaps in three software communities*. Replication materials, version 1.0.1. [GitHub](https://github.com/omkia/IST/tree/v1.0.1).

Use the [citation metadata](CITATION.cff) and identify the tag or exact commit you analyzed. Please cite the original data providers when using their material. Source-specific terms continue to apply. No blanket license is granted for third-party content.
