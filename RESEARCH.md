# Research workflow

Keep research records in Markdown in this repository. Use public source references and omit private information and restricted data.

1. Register each input in [the snapshot register](DATA_SOURCES.md). Assign a snapshot ID and check redistribution rights before sharing data.
2. Before testing, start an entry in [the experiment log](EXPERIMENTS.md). Record the question, code revision, configuration and snapshot IDs. Lock the chronological splits, baseline, metrics, calibration check and decision rule. The first model and acceptance thresholds remain pending task 00.4.
3. Use only information available at forecast time before each kickoff. Run the recorded command and log the results, including failures and negative findings. Give each retry its own entry.
4. Before release, have an independent reviewer reproduce the run and record their verification in the entry.
