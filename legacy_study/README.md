# From source records to grouped observations

For the supported offline workflow, start with the [repository guide](../README.md#quick-start). The scripts here also document how the inputs were prepared. Source reconstruction requires separate downloads, original extracts and, in some stages, private research records. Run preparation in a separate working copy because it replaces derived tables. Keep per-record data out of version control.

## Stack Overflow

[Posts and Votes](field/results/archive.csv) identify the two compressed April 2024 archives. The [preprocessing scripts](../source_preparation) and their logs describe the reduction of Posts.xml and Votes.xml to CSV. The original extracts used for the article contain post and account identifiers and are excluded. [prepare.py](prepare.py) checks their lengths and SHA-256 digests before conversion to Parquet. A CSV built with a different ordering or serialization may have a different digest. Retain the digest checks and document any change of source separately.

The source pipeline uses the [extended environment](../analysis/requirements.txt). With matching inputs under `results/nnn/posts.csv` and `results/nnn/votes.csv`, work from the repository root in a fresh copy. The preparation and verification stages require substantial local disk space.

```bash
python legacy_study/prepare.py --rebuild
python legacy_study/build.py
python legacy_study/analyze.py
python legacy_study/verify.py
python legacy_study/diagnostics.py
python legacy_study/verify_lists.py
```

[build.py](build.py) produces the vote ledger, vintage, author, portfolio and concentration tables. The direct join and alternative ranking implementation in [verify.py](verify.py) and [verify_lists.py](verify_lists.py) check the corresponding source calculations. The [verification ledger](results/verification.csv) records the historical discrepancies. [diagnostics.py](diagnostics.py) documents the within-question analysis. The [dictionary](DICTIONARY.md) describes the observation units and denominators.

## Software Engineering and Code Review

The [site manifest](results/external_sources.json) contains URLs, archive lengths and checksums. [acquire.py](acquire.py) requires network access and a tar implementation that can read 7z files. [external.py](external.py) computes annual totals and matched-age comparisons. [migration.py](migration.py) evaluates sensitivity to thread migration.

```bash
python legacy_study/acquire.py
python legacy_study/external.py
python legacy_study/migration.py
python legacy_study/audit/sites.py
python legacy_study/ist_review/score_input.py
```

The last two scripts create the grouped site-year outcomes and prior-score frequencies. The score frequencies also use the Stack Overflow caches. The release includes the resulting [site lists](audit/results/site_lists.csv) and [score groups](ist_review/results/scores.csv).

## Technical and field records

- The [draw script](draw_review.py), [rubric](audit/RUBRIC.md) and [aggregate signatures](audit/results/joint_counts.csv) document sampling, judgment categories and the starting point for the agreement analysis. The original sampling key, text packets and individual ratings are excluded. The [human assessment](human/README.md) is a qualitative report.
- The [evidence notes](evidence/README.md) cover documentation checks, synthetic fixtures and cutoff ties. The original Python probes used Python 3.12.1 and NumPy 1.26.2 in a separate environment. [Browser notes](ist_review/README.md) describe the later measurements. The offline workflow verifies the saved browser observations.
- The [field notes](field/README.md) give the retrieval order, identifiers for source datasets and definitions of time and completion. Project records and API responses can change. Published counts apply to the observed sample.

The [main run](../reproduce.py) starts after these collection steps. Its list of outputs distinguishes recalculated files from retained inputs. Repeating the source procedures with a newer archive or different linked records constitutes a new analysis.
