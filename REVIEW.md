# R1 independent review · 12 December 2026

**Share with caveats for private research.** An independent agent used the
Data validation workflow with local Python. No material scoring defect was
found. There is no evidence here to replace the prospective comparator.

## What was checked

* Replayed revision `48ba590` in a fresh temporary Git archive with a copy
  of the raw input cache. Ran ingestion, feature creation, selection and
  evaluation. Byte comparisons matched the normalized CSV, features, search,
  configuration (including the tracked freeze), forecasts, metrics and all
  ten evaluation SVGs. This checks reproducibility in the same environment.
* Run `python verify.py` after generating those outputs. The independent
  implementation imports no pipeline modules. It scans strictly earlier
  dates for both teams' games played, five-game points per match and goal
  difference on all 2,660 fixtures. It checks unique team-days before
  relying on immediate updates within a date. It derives Davidson weights
  from separate club strengths and their geometric mean, updates with
  signed outcomes, and reconstructs both fixed-draw variants and frequencies.
* All 7,600 forecast rows matched their fixture keys, results, probabilities
  and applicable pre-match ratings. All 20 model-season mean losses, Brier
  scores (via the expanded quadratic), accuracies and signed H/D/A biases
  agreed within 1e-10. Calibration SVG circle coordinates agreed with occupied
  bins for all five seasons. Performance bars use separate zero-based scales.
  This was a structural chart check, without a browser rendering review.
* Reviewed the split and time boundaries. Search excludes 2025–26, the lock
  precedes evaluation and prior frequencies use two completed seasons.
  Selected Davidson uses no empirical draw frequency in warmup. Fixed Elo
  updates there are independent of its prior draw rate. The unused warmup
  probabilities would be invalid as out-of-sample evidence. All four models
  score the same subsequent 380 fixtures per season. Earlier development
  and validation scores reflect parameter selection.

## Risks that remain

The prior project already examined 2025–26. This is a pipeline holdout only.
Historical dates cannot establish when results became available. No live
kickoff evidence, current data freshness or redistribution rights were
certified. The independent arithmetic starts at the normalized CSV. It
does not independently establish the truth of every source result or
validate the bootstrap coverage assumptions.

The validation winner sits on several grid boundaries. Its draw probability
peaks at 24% even though 104 of 380 final fixtures were draws (27.4%).
It cannot pick a draw by argmax. Mean highest-class confidence exceeded
accuracy by 5.8 percentage points. The selected model's loss exceeded the
project comparator's by 0.00325 nats per match and the paired interval
crosses zero. The comparison changes several parameters together and
cannot isolate a draw-model effect. These data support neither a claim of
superiority nor a claim of equivalence. Keep prospective decisions separate.
