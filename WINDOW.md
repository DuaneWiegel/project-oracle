# Private fixed-window research

**Withheld on 12 December 2026 UTC.** OpenFootball football.json
[2026–27](https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json),
Git blob `60e281f0fcc51cfca1a901353666a688cf62a8ba`, SHA256
`bb91f0ab3e8359df163bb9ec98549bfed85e200dd4c32f3bd606b5890d932dd2`.
Retrieved at 09:02 UTC. Of 380 fixtures, 140 were dated before the cutoff.
45 have score.ft and five have bare [0,0] arrays. The last score is dated
20 September. Even accepting all five leaves 90 past fixtures without
scores. The 2025–26 correction does not authorize automatic acceptance
of new variants. Prior timing discrepancies also remain unresolved.
No substitute results, invented dates or current predictions. Public rights,
kickoff evidence and the existing prospective trial are separate decisions.
This tool neither enters that trial nor issues forecasts externally.

After historical ingestion and selection, check a new snapshot each matchweek.

```sh
mkdir -p local/window
curl -fsSL https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/en.1.json -o local/window/new.json
python window.py local/window/new.json
```

This first command sequence intentionally stops at a gate and prints the hash.
Archive the bytes and retrieval time privately. Only supply
`python window.py local/window/new.json --verified-sha256 HASH --days 7`
after verifying **that exact snapshot** was retrieved today, all earlier results
were final by the cutoff, fixture dates and identities are current and approved
for private use, and the locked configuration matches the research run.
Manual attestation is necessary because the feed cannot prove these facts.
Missing, moved or ambiguous fixtures require reconciliation first. The historical
version guard limits this workflow to 2026–27 until the next season audit.

At execution use only results dated strictly before today's UTC date,
excluding today even if scores exist. The cutoff field denotes the exclusive
result boundary. Schedule information is from the snapshot at generation.
Predict tomorrow through day seven inclusive by default from a single state
after replaying the previous two seasons plus current results. No intervening
rating updates or simulated outcomes. Consequently sequential scores are
not estimates of fixed-window performance. Each success writes a unique
local/window timestamp directory with snapshot, locked config, forecast.csv
and summary.md. Match keys use season and directed canonical clubs, independent
of rescheduling. Model and data hashes combine elo.py with configuration and
historical CSV with raw snapshot, respectively. All outputs stay private.
