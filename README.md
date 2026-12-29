# When is it worth waiting for clarification on older software answers?

**Research branch · v2.1.0**

The [follow-up study](legacy_study/wait/README.md) contains the observations, forecast comparisons, explicitly hypothetical decision simulations and an offline calculator. There was no human intervention.

[Additional sites and reported outcomes](legacy_study/wait/feedback/README.md) extend the 2022–2023 tests to thirteen communities using the [original estimates](https://github.com/omkia/IST/tree/v2.0.0/legacy_study/wait). The release distinguishes owner activity, reported help, and simulated decisions. No original comments are distributed.

To reproduce this study, run these commands from this branch.

~~~bash
cd legacy_study/wait
python -m pip install -r requirements.txt
python run.py --strict
~~~

[Study documentation](legacy_study/wait/README.md) · [Study protocol](legacy_study/wait/PLAN.md) · [Author and citation details](CITATION.cff)

The remaining directories, the root reproduce.py and its associated paper tables belong to the separate [answer selection study](https://github.com/omkia/IST/tree/v1.4.1). The two packages have distinct samples, outcomes and analysis runners. Use the linked earlier tag to reproduce the earlier manuscript.
