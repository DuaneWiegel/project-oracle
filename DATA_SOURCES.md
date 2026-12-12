# Historical snapshot register and quality assessment

**Scope.** Private retrospective English Premier League research. Retrieved 2026-12-12 UTC.
The seven Phase 0 Git blob IDs in [ingest.py](ingest.py) matched byte for byte.
Run `python ingest.py` from the repository root with Python 3.12 and curl.
First use downloads nine pinned objects to `local/raw`. Later runs verify the Git object
hash of every cached file and need no network. A mismatch stops the run. Restore the exact
bytes from the links below if necessary. Only a complete successful validation writes the CSV.

- [OpenFootball football.json](https://github.com/openfootball/football.json/tree/3b8066e9c5825a84536185b8f11482cee3c7cb97) — each season directory YYYY-YY, file `en.1.json`. IDs below are the season start years. `BLOBS` maps each ID to the full blob SHA-1.
- [OpenFootball england](https://github.com/openfootball/england/tree/6e4993ec11ef5f5951ad0d6406f2c98eafa57c34) — `2019-20/1-premierleague.txt` and `2025-26/1-premierleague.txt`, IDs `CHECKS[2019]` and `CHECKS[2025]`. Used only for reconciliation.
- The [publisher](https://github.com/openfootball/football.json/blob/3b8066e9c5825a84536185b8f11482cee3c7cb97/README.md#license) dedicates its data to the public domain. This does not establish third-party fixture rights. ORACLE clearance for public redistribution and live issuance remains unresolved. Keep input files, normalized rows and fixture-level outputs private.
- Derived `local/matches.csv` SHA-256 `dd9ef49ad2a8b97e1db00f70e8c2e245257349589d28eccc932bcc21aff8d8b9` (UTF-8, LF). Grain is one completed fixture identified by season start year and ordered canonical home/away pair. Sort by season, corrected ISO date and names, retain integer full-time home and away goals. No imputed scores, discarded fixtures or additions.

| ID | First to last played date | Results | Round inversions | Entrants | Departures |
|---|---|---:|---:|---|---|
|2019|2019-08-09 to 2020-07-26|380|3|Unknown|Unknown|
|2020|2020-09-12 to 2021-05-23|380|68|Fulham, Leeds, West Brom|Bournemouth, Norwich, Watford|
|2021|2021-08-13 to 2022-05-22|380|73|Brentford, Norwich, Watford|Fulham, Sheffield United, West Brom|
|2022|2022-08-05 to 2023-05-28|380|21|Bournemouth, Fulham, Nottingham Forest|Burnley, Norwich, Watford|
|2023|2023-08-11 to 2024-05-19|380|13|Burnley, Luton, Sheffield United|Leeds, Leicester, Southampton|
|2024|2024-08-16 to 2025-05-25|380|32|Ipswich, Leicester, Southampton|Burnley, Luton, Sheffield United|
|2025|2025-08-15 to 2026-05-24|380|41|Burnley, Leeds, Sunderland|Ipswich, Leicester, Southampton|

## Findings and safeguards

The Data quality workflow informed the grain, completeness, duplicate, identity, drift,
time-travel and source reconciliation checks. The executable evidence is in
[ingest.py](ingest.py) and [test_ingest.py](test_ingest.py). Counts above are observed.

* **Completeness.** All 2,660 rows have home and away clubs, dates, HH:MM times, rounds and usable full-time scores. Zero unplayed rows, duplicate ordered pairs within season, self-matches or club double bookings on one date. Each season has 20 clubs and all 380 possible directed non-self pairings, hence 19 home and 19 away per club.
* **High chronology risk.** Corrected the year only on 66 July 2019 records (17.4% of 2019–20), shifting them to July 2020. The archive explicitly gives July 1, 2020. All 380 corrected dates, pairings and scores agree with that archive. Raw order would let late results inform early ratings.
* **High schema risk.** 27 of 380 records (7.1%) in 2025–26 encode score as a bare zero pair. A parser looking only for `score.ft` would lose 27 draws. Accept exactly this variant only in that season. Full comparison of all 380 dates, ordered teams and scores with the compact text passed. Both checks use the same publisher, so shared errors remain possible.
* **High identity risk.** 40 raw names reduce to 28 clubs by stripping anchored AFC prefixes and FC/AFC suffixes. First transition raw overlap of six rises to 17. All transitions show 17 continuing clubs and three changes each way. Reject within-season alias collisions. Entrants proxy promotion, including returning clubs. Future renamings require review.
* **High timing risk.** A round inversion is a fixture dated after the start of any higher round. These 251 rows (9.4%) demonstrate that nominal rounds are unsafe for sequencing. They cannot identify every postponement, original schedule or reason. Recorded times lack actual kickoff, completion and trusted publication evidence. The two sources even differ on the 2025–26 opener by an hour. Use prior dates only and assume prior-day results available. Final archives cannot prove as-of availability or rule out later revisions.

## Current-season exclusion

A separate [2026–27 check](https://github.com/openfootball/football.json/blob/3b8066e9c5825a84536185b8f11482cee3c7cb97/2026-27/en.1.json)
on the retrieval date returned blob `60e281f0fcc51cfca1a901353666a688cf62a8ba`.
Only 50 of 380 entries carried a score, latest 2026-09-20, with missing scores
starting 2026-10-10. This snapshot cannot support reliable current ratings.
It is excluded from all historical computations.
