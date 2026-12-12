# Reading the evaluation

`metrics.report(rows, path)` groups by season start year and model. The JSON
file and SVGs use the same summaries. Each model contributes one forecast per
fixture. The evaluator checks identities, outcomes, dates, common stratum
assignments and supplied cutoffs across models. It rejects duplicate keys,
unpaired samples, invalid distributions (sum tolerance 1e-10) and zero
probability on the realized class, which would give infinite loss.
These checks require an upstream completeness audit because a match missing
from every model cannot be identified here.

For probability vector p and one-hot result y, average these values **over
matches**, with each match weighted equally.

- Log loss is −ln(p of actual outcome), in nats.
- Brier is Σ over H,D,A of (p − y)², range 0 to 2, without division by three.
  Both scores reward lower values.
- Accuracy is the hit rate for the largest probability, breaking ties in
  H,D,A order. Argmax of the historical frequency model is the historical
  majority classifier. Confusion rows are actual outcomes and columns are
  picks. Precision divides true positives by picks, recall by actual count.
  A zero denominator gives JSON null.

Read `metrics.json` by season then model. `by_outcome` conditions on the
eventual result and cannot define an ex ante selection policy. `by_diff`
uses signed pre-match home minus away ratings **from the selected model** for
all comparisons, with left-inclusive bins cut at −150, −50, 50 and 150 Elo
points. `by_promotion` separates matches with at least one promoted team.
Inspect n before comparing slices. Empty slices contain only n=0.

## Calibration

For each class, compare its forecast to its binary indicator. For `top`,
compare the highest probability to correctness. Bin indices 0 through 9
identify intervals [0,.1), [.1,.2), …, [.9,1]. Empty bins are omitted.
Each point gives the mean forecast and observed share in that bin.
Positive gap means overprediction. Positive top bias means overconfidence
on average, negative means underconfidence. Bias averages signed gaps,
while ECE averages absolute gaps, both weighted by bin counts. Bias can
cancel across bins. ECE depends on binning and includes sampling noise.
Open symbols flag fewer than 20 matches for visibility only. The charts
show descriptive diagnostics and cannot establish calibration from a
single season.

## Uncertainty

Under `paired`, each comparison is **selected minus comparator**. Negative
values favor the selected model. Form seven-day weeks starting on the
first evaluation date, retaining empty weeks. Draw blocks of four adjacent
weeks with replacement, uniform start, wrapping at season end. Concatenate
and trim to the original week count. This keeps simultaneous matches and
short runs of shared team form together. Sum within-match score differences
and divide by the sampled match count, which can vary. Repeat 2,000 times
with Python Random seed 731. Report linearly interpolated empirical 2.5%
and 97.5% quantiles. Skip empty draws and suppress intervals for fewer
than eight weeks or 1,000 valid draws.

These approximate intervals describe uncertainty in paired mean scores
conditional on the observed forecasts. They assume broadly stable short-run
dependence. Wraparound joins unrelated dates and four weeks may miss longer
dependence. They exclude refitting, model search, shifts between seasons
and correction for multiple comparisons. Selection-period comparisons are
optimistic. No interval constitutes a prospective acceptance test.

## Verification

Run `python -m unittest test_metrics`. The control example repeats H,D,A,H
at probabilities (.5,.25,.25), giving mean loss 1.5 ln(2), Brier .625 and
accuracy .5. Every circular four-week block in this example has the same
class mix, so both interval endpoints against a uniform forecast are known.
Additional checks cover empty denominators, probability endpoints, invalid
inputs, ordering, JSON round trips and SVG marks.
