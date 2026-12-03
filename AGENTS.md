# Project Oracle

## V1 scope

Build one page listing upcoming Premier League fixtures. Show the home-win, draw and away-win probabilities for each fixture. Timestamp each forecast and link it to the model run and data snapshot so its evaluation can be traced.

Season simulation is a follow-on. Player analysis, injuries, scouting, tactics, transfers and AI chat are outside V1.

## Working agreements

Use existing tooling, keep dependencies minimal and default to zero new spend. Ask before spending, merging a pull request, deploying, contacting outside parties or changing project scope. Keep credentials, private links, personal schedules and private conversations out of the repository.

## Forecasting and evaluation

- Record each data snapshot’s source, version or content hash, and retrieval date. Verify provenance and redistribution rights before sharing data.
- Keep an experiment log. For each run, link the code revision, settings, data snapshots and split dates. Record the baseline, metrics and outcome, including failed runs.
- Lock the evaluation plan before testing. Split matches chronologically and use only information available at forecast time, before kickoff.
- Compare forecasts with the baseline and check calibration for all three outcomes. Before release, require an independent reviewer to reproduce the evaluation from the recorded inputs and verify the results.
- The first model and acceptance thresholds are pending decisions for task 00.4.

## Research records

Follow the [research workflow](RESEARCH.md), register inputs in [Data sources](DATA_SOURCES.md) and record runs in [Experiments](EXPERIMENTS.md).
