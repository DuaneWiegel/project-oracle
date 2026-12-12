# Forecast V1 • scientific evaluation

## Decision

Keep the existing fixed-draw comparator for the planned prospective test.
The selected Davidson model improved on historical frequencies but showed
no reliable improvement over the comparator. Neither model is cleared for
release. This is a replay of final records assuming results settled by the
next date. We cannot reconstruct historical feed latency or publication
revisions. Other project work already evaluated 2025–26, so the separation
is internal to R1. A truly new test still requires future observations.

## Design and evidence

[Input audit](DATA_SOURCES.md) and [development exploration](FEATURES.md)
preceded fitting. Home advantage varied and entrants earned substantially
fewer points. Test a home offset and entrant discount. Form differences
track subsequent outcomes but may duplicate ratings. Reserve the rolling
features for future incremental tests. The data support no causal claim.

Rolling origin design follows the previous ORACLE evaluator. Reinitialize
for every target season with two complete EPL seasons (760 games), then
predict each date before applying its outcomes. Use the same dates for all
models. Frequency uses the preceding 760 outcomes without updating.
Simple uses the fixed model with zero home adjustment. Fixed reproduces
the original K=20, home=60, no regression or entrant penalty. Its 2021–22
log loss 0.975540 and Brier 0.579073 match the archived reference.

Let g = home rating − away rating + home offset, x = ln(10)g/400
(clipped to ±32 for numerical safety), q = logistic(x). Fixed maps
q to ((1−d)q, d, (1−d)(1−q)) with historical draw rate d from the two
prior seasons. Its rating update uses q as in the original protocol, even
though the emitted expected match score is (1−d)q+d/2. This discrepancy
motivates a coherent tie model.

Davidson normalizes (exp(x/2), 2d/(1−d), exp(−x/2)). Thus home/away
odds are exp(x) and draw probability peaks at d for g=0. The expected
score E = H+D/2 follows directly. With actual home score S=1,½,0,
add K(S−E) to home and subtract it from away. This is a scaled likelihood
gradient because the log weights have slopes ½,0,−½ in x. The margin
variant multiplies that step by 1+0.5 ln(max(1, absolute goal margin)).
This heuristic emphasizes decisive results but can bias updates towards
favorites. No same-day intermediate ratings enter forecasts.

For background see [Davidson (1970), extending Bradley–Terry to ties](https://doi.org/10.1080/01621459.1970.10481082),
[Hvattum and Arntzen (2010), football Elo](https://doi.org/10.1016/j.ijforecast.2009.10.002)
and [Gneiting and Raftery (2007), proper scores](https://doi.org/10.1198/016214506000001437).
These motivate the model families and scoring conventions. The grid and
margin rule are local research choices.

### Elo feature dictionary and sensitivity

Home and away ratings are floating point values before the match, computed
from identities, dates and prior scores. Start at 1500 (a common shift
cancels). At first appearance in each subsequent season retain 70% or
100% of deviation from 1500 for incumbents. Clubs absent the preceding
season start at 1500 or 1400, unless configured to carry an observed
returner's old rating with the same regression once on re-entry. Older
history beyond the two-year warmup is invisible. League mean can drift
with churn. Raw diff is selected home minus away before venue adjustment,
shared across comparisons for stratification. The two delta5 columns are
floating sums of the last up to five match update increments across seasons
within the replay, zero with no history. They measure momentum, exclude
resets and can be stale. Frequency has blank ratings and increments.
Only rating gap and home adjustment drive Davidson given d.

Search K 12/20/32, home 35/60/85, both retention and entry choices,
carry or reset, d .24/.28/.32 for Davidson and margin. Best pooled
development Davidson loss at each level, optimizing remaining settings,
was .9683/.9592/.9550 for K, .9598/.9557/.9550 for home and
.9550/.9557/.9630 for d. Retaining full strength beat regression
(.9550 vs .9599), discounting entrants beat neutral (.9550 vs .9582)
and carrying returners barely improved on reset (.9550 vs .9555).
Several optima lie on boundaries. These comparisons are selection-biased
and do not establish an optimum outside the grid. Pre-match home ratings
spanned about 1183–1866 with absolute five-game net changes below 88
for home sides in these folds.

## Results

Mean natural log loss over 380 matches per season. First three rows
participated in search, fourth in selection. Only the last is reserved.

Season | Frequency | Simple | Fixed | Davidson
---|---:|---:|---:|---:
2021–22 | 1.06909 | .98178 | .97554 | .96198
2022–23 | 1.06481 | 1.00432 | .98076 | .96896
2023–24 | 1.05376 | .97435 | .96028 | .93411
2024–25 | 1.08604 | .99788 | .99683 | .98937
2025–26 | 1.08517 | 1.03993 | 1.02854 | 1.03179

Validation selected K32, home 85, d .24, full carry and 1400 for
unseen entrants. Freeze this choice despite the reversal below.

2025–26 | Log loss | Brier | Accuracy
---|---:|---:|---:
Frequency / majority | 1.08517 | .65656 | 42.63%
Simple | 1.03993 | .62491 | 46.05%
Fixed | 1.02854 | .61629 | 50.00%
Davidson | 1.03179 | .62025 | 48.68%

Paired Davidson minus fixed differences were +.00325 log loss (approximate
95% block interval −.00988 to +.01784) and +.00396 Brier (−.00592 to
+.01422). Versus frequency the intervals were entirely negative
(−.08547 to −.01692 and −.05903 to −.01003). Both intervals against
simple Elo include zero. See [metric assumptions](METRICS.md).

Davidson mean H/D/A forecasts were 47.3/21.7/31.0% against observed
42.6/27.4/30.0%. Binned absolute calibration errors were 6.0/5.6/3.2
percentage points. Average top confidence exceeded accuracy by 5.8 points.
Draws cannot reach the observed aggregate rate under the fitted cap and
never win argmax. Draw recall is zero and precision undefined. Conditional
log losses H/D/A were .677/1.524/1.086. Matches involving an entrant
scored 1.031 (108) vs 1.032 otherwise (272). Close raw gaps [−50,50)
scored 1.096 (78), gaps ≥150 scored .917 (75). Small groups, unequal
outcome mixes and changing league behavior limit interpretation.

## Next decision

Honor the existing paired prospective protocol unchanged. Its smoothed
challenger uses information through 2025–26, so including its frozen rates
here would leak outcomes. Separately preregister a rolling draw intercept
and test whether it improves calibration on new data. Measure actual
availability and cutoff compliance before comparing weekly windows with
sequential results. Resolve upstream rights and timing before public use.
See [current data gate](WINDOW.md).
