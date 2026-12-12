# Experiment log

Copy the template for each run. Fill in the plan before testing, then append the outcome. Keep failed runs and negative results.

## Run template

| Plan | Value |
| --- | --- |
| Run ID and research question | |
| Git commit SHA | |
| Configuration (settings and seed if used) | |
| Snapshot IDs from [the register](DATA_SOURCES.md) | |
| Chronological train, validation and test dates | |
| Forecast-time cutoff | |
| Baseline | |
| Metrics, calibration check and decision rule | |
| Reproducible command | |

| Outcome | Result |
| --- | --- |
| Model and baseline metrics | |
| Calibration for home win, draw and away win | |
| Findings or failure details | |
| Decision and rationale | |
| Independent reproduction result | |

## R1 • pre-analysis lock

Question — does a strength-dependent draw model beat the existing fixed comparator?
Use the seven Phase 0 en.1 blobs registered in DATA_SOURCES.md, season start
years 2019–25 inclusive. For each target season initialize independently
with the preceding two complete seasons as in the original comparator.
Use official season boundaries (first to last match inclusive), predict at
start of match date, update only after the day. Assume prior dates final.
Development folds 2021–23 pooled after 2019–20 warmup. Shortlist the lowest
mean natural log loss configuration per family (fixed conditional draw,
Davidson and margin Davidson), break ties by lower summed-class Brier
then grid order. Test these three on 2024–25 and freeze the lowest loss
(same tie break). No calibration refit. Replay 2025–26 once after lock.
Prior project work already used this period, limiting external validity.
Compare prior two-year HDA frequencies and majority accuracy, simple neutral
Elo and project H60 K20 fixed-draw comparator on identical rows. Report
both scores, classification, class reliability, strength and promotion
strata and paired circular four-week block intervals (2000, seed 731).
No retrospective release rule. No changes to the prospective protocol.
Use python run.py select then python run.py evaluate. Record executable
revisions, exact grid and outcomes below.

R1 select executed b1236bf, data SHA256 dd9ef49ad2a8b97e1db00f70e8c2e245257349589d28eccc932bcc21aff8d8b9.
252 configurations, full search in local/search.csv. Validation LL/Brier
fixed .990864/.591993, Davidson .989369/.591773, margin .994832/.595500.
Freeze forecast-v1.json before evaluation. No tuning on evaluation results.

R1 evaluation 48ba590 on 2026-12-12 UTC. Dates per DATA_SOURCES.md.
For all folds see [full results](REPORT.md).
Selected 1.03179/.62025 vs fixed 1.02854/.61629. Signed H/D/A
forecast errors +4.62/−5.65/+1.03 percentage points. Retain comparator.
[Independent reproduction](REVIEW.md) passed. Final workflow rerun with
commit-pinned acquisition and compact archive checks reproduced these SHA256s.

- predictions.csv 95912f1f62eef7a8ee437fb585ec94276ae3a101281387b080d20473f58e4c60
- metrics.json 3a97c034ec236022efd8191fa0808c5edf66c56d17668b1af958175874e8b973
- search.csv b270a53f87c2bf2c32b7998f38c3a082fe651de84af6c4df3565af7a4e893376

## Decision record

- Main contained only AGENTS.md. Reused the research workflow from
  docs/research-conventions (1389d62) and the existing Phase 0 snapshot
  decisions and comparator. Subsequent project records describe a frozen
  prospective pair beyond the pending task in AGENTS.md. R1 is separate,
  changes no acceptance criteria and uses no additional providers.
- Matched the earlier two-season replay for comparability, adding a
  development shortlist to limit validation searches. Selected on proper
  scores. Kept the poor final result. No retrospective recalibration.
- Applied Data quality, notebook, visualization, reporting and validation
  workflows. Data settings had no custom metric definitions. No dedicated
  Data statistical execution endpoint was exposed. Some shared guides
  were inaccessible. Local standard-library scripts implement the checks,
  computations and notebook equivalent with no hosting or extra spend.
- W1 private window preflight, 2026-12-12, [snapshot and command](WINDOW.md).
  Withheld due to 95 absent standard full-time fields. No forecasts scored
  or registered. Preserve the existing four-hour budget.
