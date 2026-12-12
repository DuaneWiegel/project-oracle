# ORACLE Forecast V1 • research run R1

**Keep the fixed-draw comparator.** The validation winner failed to improve
either primary score against it in the final historical season. This branch
implements private EPL research only. No issuance, deployment or trial entry.

## Reproduce

From the repository root on Linux, with CPython 3.12.14, Git and curl
on PATH. No Python packages, credentials or paid services required.
The first command needs raw.githubusercontent.com unless the nine pinned
inputs are cached. Run in a clean checkout to avoid overwriting local results.

```sh
set -e
python ingest.py
python features.py
python eda.py
python -m unittest discover -v
python run.py select
python run.py evaluate
python verify.py
```

All generated paths are under ignored `local/`. Keep that directory private.
The commands form an executable research notebook equivalent. Run in order.

| Read | Code | Private outputs |
|---|---|---|
| [Quality and lineage](DATA_SOURCES.md) | ingest.py | raw/, matches.csv |
| [Feature dictionary and EDA](FEATURES.md) | features.py, eda.py | features.csv, eda.md, eda.svg |
| [Study and model](REPORT.md), [run log](EXPERIMENTS.md) | elo.py, run.py | search.csv, locked.json, predictions.csv |
| [Evaluation conventions](METRICS.md) | metrics.py | metrics.json, calibration-YYYY.svg, performance-YYYY.svg |
| [Independent checks](REVIEW.md) | verify.py | terminal checks |
| [Separate future-window workflow](WINDOW.md) | window.py | window/ when eligible |

Years label season starts. The evaluation refuses a changed lock. The
historical CSV key is season, date, home, away, plus model for predictions.
Actual labels are under actual. H, D and A are probabilities. The effective
cutoff is exclusive start of date for all four models. Predictions link to
R1 via the checksums in the experiment log. See [research workflow](RESEARCH.md).
