"""Rebuild the Relay and Stockfish 19 ladder comparison from completed game scores.

Run alongside series_audit.py with a 300-game reference PGN or its original
per-game ZIP, followed by the 300-game Stockfish PGN. Only the named PGNs
are read. No external engines, ratings, teacher moves or network access.
"""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
from io import StringIO
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np
from series_audit import games, pairs, replay, require, summary

ANCHORS = {5000: 2220, 10000: 2470, 20000: 2700}


def source(path):
    if path.suffix.lower() != ".zip":
        with path.open(encoding="utf8") as stream:
            yield from games(stream)
        return
    with ZipFile(path) as z:
        require(len(z.namelist()) == len(set(z.namelist())), "Repeated ZIP entry")
        for level in ANCHORS:
            for number in range(1, 101):
                name = f"test/ladder-phase11-256-{level}/g{number:03d}/game.pgn"
                require(z.getinfo(name).file_size < 500_000, "Unexpectedly large PGN")
                game, = games(StringIO(z.read(name).decode("utf8")))
                require(int(game.headers["Round"]) == number, "Wrong game file")
                yield game


def ladder(path, relay):
    rows = {}
    for game in source(path):
        h = game.headers
        white = not h["White"].startswith("Stockfish 13 ")
        reference = h["Black" if white else "White"]
        subject = h["White" if white else "Black"]
        label = re.fullmatch(r"Stockfish 13 \((\d+) nodes\)", reference)
        require(label is not None, "Unknown reference engine")
        nodes = int(label[1])
        require(nodes in ANCHORS, "Unknown rung")
        if relay:
            number = int(h["Round"])
            require(h["NodeBudgets"] == f"Lc0 256, Stockfish {nodes}", "Wrong budget")
            require(subject.startswith("Relay phase11 "), "Wrong Relay version")
        else:
            level, number = map(int, h["Round"].split("."))
            require(level == nodes == int(h["AnchorNodes"]), "Inconsistent rung")
            require(subject == "Stockfish 19 (60+0.6)", "Wrong Stockfish settings")
            require(h["WhiteTimeControl" if white else "BlackTimeControl"] == "60+0.6",
                    "Unexpected Stockfish time control")
        key = (nodes, number)
        require(key not in rows and 1 <= number <= 100, "Repeated or invalid round")
        rows[key] = replay(game, white, 16)
    require(len(rows) == 300, "All three rungs must be complete")
    for level in ANCHORS:
        group = [rows[level, n] for n in range(1, 101)]
        require(len(list(pairs(group))) == 50, "Expected 50 paired starts")
        for n, row in enumerate(group, 1):
            require(row.book == rows[5000, n].book, "Opening changed between rungs")
    return rows


def adjusted(row):
    # The historical chart counted games over 300 half-moves as draws.
    return 1 if row.moves + len(row.book) > 300 else row.points


def opening_totals(rows):
    return [sum(adjusted(rows[level, 2*i+j]) for level in ANCHORS for j in (1, 2))
            for i in range(50)]


@lru_cache(None)
def rating(half_points):
    if not 0 <= half_points <= 600:
        raise ValueError("Expected between zero and 600 half-points")
    if half_points == 600:
        return math.inf
    if half_points == 0:
        return -math.inf
    lo, hi = -5000.0, 10000.0
    for _ in range(70):
        mid = (lo + hi) / 2
        points = sum(100 / (1 + 10**((v - mid) / 400)) for v in ANCHORS.values())
        if points < half_points / 2:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def exact_bounds(values):
    """Integer convolution counts all 50**50 ordered resamples of entire starts."""
    hist = {0: 1}
    weights = Counter(values)
    for _ in values:
        next_hist = Counter()
        for total, count in hist.items():
            for value, multiplicity in weights.items():
                next_hist[total+value] += count * multiplicity
        hist = next_hist
    denominator = len(values)**len(values)
    require(sum(hist.values()) == denominator, "Lost probability mass")

    def quantile(numerator):
        cumulative = 0
        for value, count in sorted(hist.items()):
            cumulative += count
            if cumulative * 40 >= numerator * denominator:
                return value
        raise RuntimeError("Missing quantile")

    return [quantile(1), quantile(39)]


def display(x):
    require(not math.isnan(x), "Undefined rating difference")
    if math.isinf(x):
        return "+inf" if x > 0 else "-inf"
    return round(float(x), 4)


def band(values):
    shuffled = np.sort(values[1:])
    if np.isfinite(shuffled).all():
        low, high = np.quantile(shuffled, [.025, .975])
    else:
        low, high = (shuffled[round((len(shuffled)-1)*q)] for q in (.025, .975))
    return [display(x) for x in (values[0], low, high)]


def describe(rows, draws):
    values = opening_totals(rows)
    counts = np.r_[sum(values), np.array(values)[draws].sum(axis=1)]
    estimates = np.array([rating(int(v)) for v in counts])
    result = dict(raw=summary(list(rows.values())), points=sum(values)/2,
                  by_level={n: sum(adjusted(rows[n, i]) for i in range(1, 101))/2
                            for n in ANCHORS},
                  rating_and_95=band(estimates),
                  exact_95=[display(rating(k)) for k in exact_bounds(values)],
                  perfect_resample_probability=(values.count(12)/50)**50,
                  games_past_cutoff=sum(len(r.book)+r.moves > 300 for r in rows.values()))
    return result, estimates, counts


def compare(reference, challenger):
    left, right = ladder(reference, True), ladder(challenger, False)
    for key, a in left.items():
        b = right[key]
        require(a.book == b.book and a.white == b.white, f"Mismatched assignment {key}")
    draws = np.random.default_rng(2391414).integers(0, 50, (10_000, 50))
    a, ra, ca = describe(left, draws)
    b, rb, cb = describe(right, draws)
    return dict(relay=a, stockfish=b, rating_gap_and_95=band(rb-ra),
                points_gap_and_95=band((cb-ca)/2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("relay", type=Path)
    parser.add_argument("stockfish", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.relay, args.stockfish), indent=2, allow_nan=False))
