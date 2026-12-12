"""Paired, season-specific evaluation of sequential match forecasts. See METRICS.md."""
import json
import math
import random
from collections import defaultdict
from datetime import date
from statistics import fmean, quantiles
from xml.sax.saxutils import escape

CLASSES = "HDA"


def pick(row):
    return max(CLASSES, key=row.get)


def scores(row):
    actual = row["actual"]
    return (-math.log(row[actual]),
            sum((row[k] - (k == actual)) ** 2 for k in CLASSES),
            pick(row) == actual)


def summary(rows):
    if not rows:
        return {"n": 0}
    loss, brier, correct = zip(*map(scores, rows))
    return dict(n=len(rows), log_loss=fmean(loss), brier=fmean(brier), accuracy=fmean(correct))


def reliability(rows, outcome):
    bins = defaultdict(list)
    for r in rows:
        k = pick(r) if outcome == "top" else outcome
        bins[min(9, int(10 * r[k]))].append((r[k], r["actual"] == k))
    points = []
    for index, pairs in sorted(bins.items()):
        predicted, observed = map(fmean, zip(*pairs))
        points.append(dict(index=index, n=len(pairs), predicted=predicted,
                           observed=observed, gap=predicted - observed))
    bias = sum(p["n"] * p["gap"] for p in points) / len(rows)
    ece = sum(p["n"] * abs(p["gap"]) for p in points) / len(rows)
    return dict(bias=bias, ece=ece, bins=points)


def diagnostics(rows):
    result = summary(rows)
    confusion = {a: {b: 0 for b in CLASSES} for a in CLASSES}
    for r in rows:
        confusion[r["actual"]][pick(r)] += 1
    precision, recall = {}, {}
    for k in CLASSES:
        predicted = sum(c[k] for c in confusion.values())
        observed = sum(confusion[k].values())
        precision[k] = confusion[k][k] / predicted if predicted else None
        recall[k] = confusion[k][k] / observed if observed else None
    result.update(confusion=confusion, precision=precision, recall=recall)
    result["calibration"] = {k: reliability(rows, k) for k in [*CLASSES, "top"]}
    result["by_outcome"] = {k: summary([r for r in rows if r["actual"] == k]) for k in CLASSES}
    result["by_promotion"] = {
        label: summary([r for r in rows if r["promoted"] == flag])
        for flag, label in [(True, "either"), (False, "neither")]
    }
    bounds = [-math.inf, -150, -50, 50, 150, math.inf]
    result["by_diff"] = {
        f"[{a},{b})": summary([r for r in rows if a <= r["diff"] < b])
        for a, b in zip(bounds, bounds[1:])
    }
    return result


def paired(selected, baseline):
    """Resample the same consecutive weeks for both models, weighting matches equally."""
    dates = [date.fromisoformat(r["date"]) for r in selected]
    n = (max(dates) - min(dates)).days // 7 + 1
    weekly = [[0, 0., 0.] for _ in range(n)]
    start = min(dates)
    for d, a, b in zip(dates, selected, baseline, strict=True):
        week = weekly[(d - start).days // 7]
        week[0] += 1
        for i, (x, y) in enumerate(zip(scores(a)[:2], scores(b)[:2]), 1):
            week[i] += x - y
    rng = random.Random(731)
    draws = [[], []]
    if n >= 8:
        for _ in range(2000):
            starts = [rng.randrange(n) for _ in range(math.ceil(n / 4))]
            weeks = [weekly[(starts[i // 4] + i % 4) % n] for i in range(n)]
            count, loss, brier = map(sum, zip(*weeks))
            if count:
                draws[0].append(loss / count)
                draws[1].append(brier / count)
    result = dict(weeks=n, valid_draws=len(draws[0]))
    for i, key in enumerate(("log_loss", "brier")):
        interval = None
        if len(draws[i]) >= 1000:
            qs = quantiles(draws[i], n=40, method="inclusive")
            interval = [qs[0], qs[-1]]
        result[key] = dict(delta=sum(w[i+1] for w in weekly) / len(selected), ci95=interval)
    return result


def label(x, y, value, size=14, anchor="start"):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}">{escape(str(value))}</text>'


def svg(title, height, marks):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" '
            f'viewBox="0 0 1000 {height}"><title>{escape(title)}</title>'
            '<rect width="100%" height="100%" fill="white"/>'
            '<g fill="#193246" font-family="DejaVu Sans, sans-serif">'
            + label(30, 38, title, 23) + "".join(marks) + "</g></svg>\n")


def charts(season, models, path):
    selected = models["selected"]
    season_label = f'{season}/{(season+1)%100:02d}   ·   {selected["n"]} matches'
    marks = [label(30, 68, "Mean forecast (horizontal) and observed share (vertical). Diagonal indicates agreement.")]
    for i, name in enumerate(("Home win", "Draw", "Away win")):
        x = 56 + 328*i
        curve = selected["calibration"][CLASSES[i]]
        marks.append(label(x, 107, f'{name}   ·   ECE {curve["ece"]:.1%}', 17))
        for t in (0, 125, 250):
            marks.extend([
                f'<path d="M{x+t} 130v250 M{x} {380-t}h250" stroke="#d0dbe1"/>',
                label(x+t, 405, f"{t/250:.0%}", 13, "middle"),
                label(x-7, 385-t, f"{t/250:.0%}", 13, "end")
            ])
        marks.append(f'<path d="M{x} 380l250 -250" stroke="#597386" stroke-dasharray="6 4"/>')
        for p in curve["bins"]:
            fill = "#006c68" if p["n"] >= 20 else "white"
            marks.append(f'<circle cx="{x+250*p["predicted"]}" cy="{380-250*p["observed"]}" '
                         f'r="5" stroke="#006c68" stroke-width="2" fill="{fill}">'
                         f'<title>n={p["n"]}, forecast {p["predicted"]:.2%}, observed {p["observed"]:.2%}</title></circle>')
    marks.extend([label(30, 448, "Each point represents one occupied 10-point probability bin. Open circles have fewer than 20 matches."),
                  label(30, 474, "ECE is the match-weighted mean absolute bin gap. Source · metrics.json / selected / calibration")])
    title = f"Selected model calibration   ·   {season_label}"
    (path / f"calibration-{season}.svg").write_text(svg(title, 500, marks))
    marks = [label(30, 69, "Lower scores are better. Each column has a separate scale starting at zero.")]
    for i, (metric, name) in enumerate([("log_loss", "Log loss (nats)"), ("brier", "Brier score")]):
        x = 195 + 394*i
        peak = max(m[metric] for m in models.values()) or 1
        marks.append(label(x, 110, name, 17))
        for j, (model, values) in enumerate(models.items()):
            y = 130 + 42*j
            if i == 0:
                marks.append(label(30, y+17, model, 16))
            width = 294 * values[metric] / peak
            color = "#006c68" if model == "selected" else "#627a90"
            marks.append(f'<rect x="{x}" y="{y}" width="{width}" height="22" fill="{color}"/>')
            marks.append(label(x+width+9, y+17, f'{values[metric]:.4f}'))
    height = 192 + 42*len(models)
    marks.append(label(30, height-28, "Source · metrics.json   /   Paired uncertainty intervals appear under paired."))
    title = f"Mean score per match   ·   {season_label}"
    (path / f"performance-{season}.svg").write_text(svg(title, height, marks))


def report(rows, path):
    """Validate common observations, then write metrics.json and two SVGs per season."""
    groups = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        model = row["model"]
        group = groups[row["season"]][model]
        key = row.get("id", row.get("match_id"))
        if key is None:
            key = row["home"], row["away"]
        if key in group:
            raise ValueError(f"Duplicate observation for {model} {key}")
        probs = [row[k] for k in CLASSES]
        if (row["actual"] not in tuple(CLASSES) or not all(0 <= p <= 1 for p in probs)
                or abs(sum(probs) - 1) > 1e-10 or row[row["actual"]] == 0
                or not math.isfinite(row["diff"]) or type(row["promoted"]) is not bool):
            raise ValueError(f"Invalid observation or nonfinite loss for {model} {key}")
        group[key] = row
    if not groups:
        raise ValueError("No predictions")
    path.mkdir(parents=True, exist_ok=True)
    results = {}
    fields = ("date", "actual", "diff", "promoted", "home", "away", "cutoff")
    for season, models in sorted(groups.items()):
        if "selected" not in models or "paired" in models or len(models) < 2:
            raise ValueError("Expected selected and at least one comparator")
        selected = models["selected"]
        aligned = {}
        for model, records in sorted(models.items()):
            if (selected.keys() != records.keys() or
                    any(records[k].get(f) != r.get(f) for k, r in selected.items() for f in fields)):
                raise ValueError(f"Unpaired observations for {model}")
            aligned[model] = [records[k] for k in sorted(selected)]
        result = {m: diagnostics(rs) for m, rs in aligned.items()}
        charts(season, result, path)
        result["paired"] = {m: paired(aligned["selected"], rs)
                            for m, rs in aligned.items() if m != "selected"}
        results[str(season)] = result
    (path / "metrics.json").write_text(json.dumps(results, indent=2, allow_nan=False) + "\n")
    return results
