"""Private, forward-only research window. Never sends or registers predictions."""
import argparse
import csv
from datetime import datetime, date, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path

from elo import Config, Match, State, frequency, load
from ingest import canonical


def split(rows, season, cutoff, end):
    """Require the full directed schedule. Never use a result on cutoff day."""
    past, future, pairs, clubs, missing = [], [], set(), {}, []
    for row in rows:
        day = date.fromisoformat(row["date"])
        if not date(season, 8, 1) <= day < date(season+1, 8, 1):
            raise ValueError("outside season")
        h, a = canonical(row["team1"]), canonical(row["team2"])
        if h == a or (h, a) in pairs:
            raise ValueError("duplicate or self fixture")
        pairs.add((h, a))
        for club, key in [(h, "team1"), (a, "team2")]:
            if clubs.setdefault(club, row[key]) != row[key]:
                raise ValueError("alias collision")
        if day < cutoff:
            score = row.get("score")
            # Bare arrays require separate confirmation and a new lineage decision.
            ft = score.get("ft") if isinstance(score, dict) else None
            if not isinstance(ft, list) or len(ft) != 2 or any(
                    type(v) is not int or v < 0 for v in ft):
                missing.append(day)
            else:
                past.append(Match(season, day.isoformat(), h, a, *ft))
        elif day > cutoff:
            if row.get("score") is not None:
                raise ValueError("future score")
            if day <= end:
                future.append((day.isoformat(), h, a))
    if missing:
        raise ValueError(f"{len(missing)} earlier fixtures lack valid score.ft")
    if len(clubs) != 20 or len(pairs) != 380:
        raise ValueError("incomplete schedule")
    if not future:
        raise ValueError("empty window")
    if len({(d, c) for d, h, a in future for c in (h, a)}) != 2*len(future):
        raise ValueError("double booking")
    return sorted(past), sorted(future)


def forecast(state, fixtures, year, model, data, now):
    for day, h, a in fixtures:
        rh, ra, ps = state.predict(year, h, a)
        yield dict(id=f"{year}/{h}/{a}", date=day, home=h, away=a,
                   home_elo=rh, away_elo=ra, diff=rh-ra,
                   H=ps[0], D=ps[1], A=ps[2], pick="HDA"[ps.index(max(ps))],
                   model_version=model, data_version=data, timestamp=now.isoformat(),
                   cutoff=f"{now.date()}T00:00:00Z")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--season", type=int, choices=[2026], default=2026)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--verified-sha256", help="Attest checks in WINDOW.md")
    args = parser.parse_args()
    now = datetime.now(timezone.utc)
    raw = args.snapshot.read_bytes()
    digest = sha256(raw).hexdigest()
    print(now.isoformat(), digest)
    season = args.season
    src = json.loads(raw)
    if src["name"] != f"English Premier League {season}/{(season+1)%100:02d}":
        raise ValueError("unexpected league or year")
    past, future = split(src["matches"], season, now.date(),
                         now.date()+timedelta(days=args.days))
    if args.verified_sha256 != digest:
        raise ValueError("need same-day snapshot and verification per WINDOW.md")
    history = Path("local/matches.csv")
    if sha256(history.read_bytes()).hexdigest() != "dd9ef49ad2a8b97e1db00f70e8c2e245257349589d28eccc932bcc21aff8d8b9":
        raise ValueError("unregistered history")
    prior = [m for m in load(history) if season-2 <= m.season < season]
    if any(len({(m.home, m.away) for m in prior if m.season == y}) != 380
           for y in [season-2, season-1]) or len(prior) != 760:
        raise ValueError("need two audited prior seasons")
    teams = {canonical(m["team1"]) for m in src["matches"]}
    if len(teams & {m.home for m in prior if m.season == season-1}) != 17:
        raise ValueError("unexpected club churn")
    config = Path("local/locked.json").read_bytes()
    if config != Path("forecast-v1.json").read_bytes():
        raise ValueError("configuration differs from research lock")
    model = "R1-"+sha256(Path("elo.py").read_bytes()+config).hexdigest()
    data = sha256(history.read_bytes()+raw).hexdigest()
    state = State(Config(**json.loads(config)), frequency(prior)[1])
    state.replay(prior+past)
    rows = list(forecast(state, future, season, model, data, now))
    dest = Path("local/window") / now.strftime("%Y%m%dT%H%M%S%fZ")
    dest.mkdir(parents=True)
    (dest/"snapshot.json").write_bytes(raw)
    (dest/"locked.json").write_bytes(config)
    with (dest/"forecast.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    lines = ["# Private research only", "", f"Generated {now.isoformat()}",
             f"Results strictly before {now.date()} UTC", "",
             "Date | Home | Away | Home win | Draw | Away win",
             "---|---|---|---:|---:|---:"]
    lines.extend("{date} | {home} | {away} | {H:.1%} | {D:.1%} | {A:.1%}".format(**r)
                 for r in rows)
    (dest/"summary.md").write_text("\n".join(lines)+"\n", encoding="utf8")
    print(dest)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        raise SystemExit(f"Window withheld: {exc}")
