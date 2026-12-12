# Pre-match features and development exploration

After ingestion, run `python features.py` and `python eda.py` with the Python
standard library. Read `local/eda.md` alongside `local/eda.svg`. These scripts
provide the computational notebook equivalent. Keep generated data private.

## Snapshot contract

`features.generate(rows)` accepts validated, completed EPL rows. It orders by
ISO date and team names and emits a vector per fixture. Join the CSV on
`season` (integer start year), `date` (ISO date), `home` and `away` (canonical
strings), never by position. These keys describe historical fixtures. Treat
the historical date as the realized playing date, not proof of when the
schedule was announced. Each snapshot uses results through the day before
that fixture, assuming prior dates have settled. The generator updates all
teams together after the date and rejects any team appearing twice that day.
It supports sequential research. A single future window would need the
same frozen history for every target.

The following columns carry a `home_` or `away_` prefix for the team on that
side. Start from empty history and reset at season changes except where
specified. Points P are 3, 1 or 0 for win, draw or defeat, from normalized
full-time hg and ag viewed from the team's side, with goals F for and A
against. R denotes the last up to five completed league games in this
season. Rates and means use actual available counts. Undefined values are
empty CSV fields, never zero-imputed. A short window trades responsiveness
for high variance and overlaps adjacent samples.

Column | Type | Prior inputs and calculation | Motivation and limitation
---|---|---|---
played | int | Count of season appearances, initially 0 | Exposure. Games in hand distort comparisons.
progression | float | played / 38 | Stage of season. Assumes 20-team double round robin.
rest_days | int | Fixture date minus last EPL appearance date across seasons, null before first observation | Schedule spacing. Misses other competitions and can span relegation.
promoted | int | 1 if absent from prior complete season's club set, else 0, null in first season | Entry strength proxy including returning clubs. Requires complete coverage.
rank | int | 1 + number of clubs strictly ahead by lexicographic season totals (P, F−A, F). Shared ties. Null until all 20 have played. | Relative standing. Unequal games, sanctions and official tiebreakers can change published ranks.
last_points | int | Last P in R, null for empty R | Outcome signal. No opponent adjustment.
ppg | float | Mean P in R, null for empty R | Form. Correlated with long-run strength.
scored | float | Mean F in R, null for empty R | Attack. Sensitive to extreme scores.
conceded | float | Mean A in R, null for empty R | Defence. Confounded by opponent mix.
gd | float | Mean F−A in R, null for empty R | Net performance. Redundant given both goal means.
win, draw, loss | float each | Fractions with P = 3, 1, 0 respectively in R, null for empty R | Outcome mix. Sum to one and determine PPG.
venue_n | int | Count of last up to five season matches on same side, initially 0 | Support for venue_ppg. Venue refers to designation only.
venue_ppg | float | Mean P in those venue_n matches, null for zero count | Venue form. Usually spans more calendar time than R.

These columns support diagnostics and future experiments. Elo state, inputs
and selection are separate. Head-to-head windows would be sparse, especially
for new entrants. We defer them until evidence supports incremental value
beyond team ratings.

## Development findings

Home wins accounted for 838 of 1,900 fixtures (44.1%), draws 432 (22.7%)
and away wins 630 (33.2%). In 2020/21 away wins exceeded home wins
153 to 144. In 2022/23 the same counts were 109 and 184. A single home
offset will average over substantial variation. The average goals per match
rose from about 2.69 in 2020/21 to 3.28 in 2023/24. Across seasons the
standard deviation of club points per game ranged from 0.43 to 0.52.

Over 2020/21 through 2023/24, entrants earned 0.875 points per match
versus 1.479 for incumbents. That difference motivates testing a lower
initial rating. It does not identify a unique offset. When both sides had
five prior matches that season, home wins ranged from 29.0% when trailing
by at least three recent points to 58.7% when leading by at least three.
This association could reflect persistent strength or schedule difficulty.
An incremental form effect would require separate forward validation.
