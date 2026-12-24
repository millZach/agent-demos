"""Rebuild the Relay training curve from PGN games. Needs NumPy. Add python-chess for --replay."""

import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

# Stockfish 13 historical engine anchors in requested node order.
RUNGS = {5000: 2220, 10000: 2470, 20000: 2700}
REPLICATES = 10000


def require(cond, message):
    if not cond:
        raise ValueError(message)


def decode(path, replay):
    if not replay:
        with path.open(encoding="ascii") as file:
            head = {}
            for line in file:
                if line.startswith("[Event ") and head:
                    yield head
                    head = {}
                if line.startswith("["):
                    match = re.fullmatch(r'\[(\w+) "([^"]*)"\]\n', line)
                    require(match and match[1] not in head, "Invalid PGN tag")
                    head[match[1]] = match[2]
            if head:
                yield head
        return
    import chess
    import chess.pgn

    with path.open(encoding="ascii") as file:
        while (game := chess.pgn.read_game(file)) is not None:
            h = game.headers
            require(
                not game.errors and game.board().fen() == chess.STARTING_FEN,
                "PGN error",
            )
            moves = list(game.mainline_moves())
            opening = " ".join(m.uci() for m in moves[:16])
            require(
                hashlib.sha256(opening.encode()).hexdigest()[:16] == h["OpeningID"],
                "Opening changed",
            )
            require(
                len(moves) == int(h["PlyCount"]) > 16 and h["BookPlies"] == "16",
                "Move count changed",
            )
            b = game.end().board()
            if b.is_checkmate():
                reason = "checkmate"
            elif b.is_stalemate():
                reason = "stalemate"
            elif b.is_insufficient_material():
                reason = "insufficient material"
            elif b.halfmove_clock >= 100:
                reason = "fifty-move rule"
            elif b.is_repetition(3):
                reason = "threefold repetition"
            else:
                raise ValueError("Game has no terminal rule")
            result = (
                ("0-1" if b.turn else "1-0") if reason == "checkmate" else "1/2-1/2"
            )
            require(
                h["TerminationDetail"] == reason and h["Result"] == result,
                "Wrong result",
            )
            yield h


def scores(path, replay):
    nets, opponents = {}, set()
    groups = defaultdict(lambda: defaultdict(dict))
    totals = Counter()
    for h in decode(path, replay):
        n, cost = int(h["Examples"]), int(h["OpponentNodes"])
        previous = None if h["OpponentExamples"] == "-" else int(h["OpponentExamples"])
        direct = previous is None
        require(
            h["RelayNodes"] == "256"
            and (cost in RUNGS if direct else cost == 256 and previous < n),
            "Wrong node budget",
        )
        require(
            nets.setdefault(n, h["RelaySHA256"]) == h["RelaySHA256"], "Mixed checkpoint"
        )
        color = h["RelayColor"]
        require(
            color in ("white", "black") and h[color.capitalize()] == f"Relay {n:,}",
            "Wrong color",
        )
        other = "White" if color == "black" else "Black"
        if direct:
            opponents.add(h["ControlSHA256"])
            require(h[other] == f"Stockfish 13 at {cost:,} nodes", "Wrong opponent")
        else:
            require(
                nets.setdefault(previous, h["ControlSHA256"]) == h["ControlSHA256"]
                and h[other] == f"Relay {previous:,}",
                "Wrong earlier weights",
            )
        score = {"1-0": 2, "1/2-1/2": 1, "0-1": 0}[h["Result"]]
        if color == "black":
            score = 2 - score
        totals["games"] += 1
        totals["decisions"] += int(h["PlyCount"]) - 16
        if direct and int(h["PlyCount"]) > 300:
            totals["over_300"] += 1
            totals["changed_by_cap"] += int(score != 1)
            score = 1
        g = groups[n, previous, cost][int(h["Round"])]
        require(color not in g, "Color repeated")
        g[color] = (h["OpeningID"], score)
    require(
        len(opponents) == 1 and len(set(nets.values())) == len(nets),
        "Identity mismatch",
    )
    ladder, links = defaultdict(dict), {}
    for (n, previous, cost), start in groups.items():
        openings, points = [], []
        for _, g in sorted(start.items()):
            w, b = g["white"], g["black"]
            require(w[0] == b[0], "Missing reversal")
            openings.append(w[0])
            points.append(w[1] + b[1])
        count = 50 if previous is None else 32
        require(len(set(openings)) == len(openings) == count, "Incomplete panel")
        series = tuple(openings), np.array(points, dtype=np.int32)
        if previous is None:
            ladder[n][cost] = series
        else:
            links[previous, n] = series
    return ladder, links, nets, totals


def elo_grid():
    # Invert the equal mixture of the three Elo curves for every possible half-point total.
    out = np.empty(601)
    out[0], out[600] = -np.inf, np.inf
    for t in range(1, 600):
        low, high = -2000.0, 7000.0
        for _ in range(48):
            q = (low + high) / 2
            expected = sum(
                100 / (1 + 10 ** ((rating - q) / 400)) for rating in RUNGS.values()
            )
            if 2 * expected < t:
                low = q
            else:
                high = q
        out[t] = (low + high) / 2
    return out


def stats(a):
    require(np.isfinite(a).all(), "Cannot assign a finite value")
    return [float(a[0]), *map(float, np.quantile(a[1:], [0.025, 0.975]))]


def rebuild(ladder, links):
    table = elo_grid()
    draws = np.random.default_rng(2391414).integers(0, 50, (REPLICATES, 50))
    samples = {}
    starts = set()
    for n, series in sorted(ladder.items()):
        require(set(RUNGS) == set(series), "All three Stockfish limits are required")
        starts.update(g for g, s in series.values())
        per_opening = sum(s for _, s in series.values())
        totals = np.r_[per_opening.sum(), per_opening[draws].sum(1)]
        samples[n] = table[totals]
    require(len(starts) == 1, "An opening panel changed")
    rng = np.random.default_rng(118300)
    ids = {}
    estimated = {}
    for (old, new), (panel, s) in sorted(links.items()):
        if panel not in ids:
            ids[panel] = rng.integers(0, 32, (REPLICATES, 32))
        p = 0.5 * np.r_[s.sum(), s[ids[panel]].sum(1)]
        # Add half a point to each player over a 64-game link.
        estimated[old, new] = 400 * np.log10((p + 0.5) / (64.5 - p))
    while True:
        additions = {}
        for (old, new), delta in estimated.items():
            if old not in samples and new in samples:
                additions[old] = samples[new] - delta
            elif new not in samples and old in samples:
                additions[new] = samples[old] + delta
        if not additions:
            break
        samples.update(additions)
    return samples


def main(folder, replay=False):
    ladder, links, nets, totals = scores(folder / "Relay-learning-games.pgn", replay)
    samples = rebuild(ladder, links)
    published = json.loads((folder / "Relay-Elo.json").read_bytes())
    require(
        set(samples) == set(nets) == {q["examples"] for q in published["points"]},
        "Missing weights",
    )
    require(
        totals["games"]
        == published["overall_games"]
        == 300 * len(ladder) + 64 * len(links),
        "Game count changed",
    )
    require(
        len(ladder) * 300 == published["bench_games"]
        and len(links) * 64 == published["self_games"],
        "Panel count changed",
    )
    print(
        f"{totals['games']:,} games / {totals['decisions']:,} engine decisions / {totals['over_300']} past 300 plies / {totals['changed_by_cap']} results adjusted"
    )
    for q in published["points"]:
        n = q["examples"]
        fresh = stats(samples[n])
        shown = [q[k] for k in ("elo", "low", "high")]
        require(
            np.max(np.abs(np.subtract(fresh, shown))) < 0.000501,
            "Elo calculation mismatch",
        )
        require(
            (n in ladder) == q["direct"] and nets[n] == q["sha256"], "Wrong version"
        )
        print(
            f"{n:>14,}   {fresh[0]:7.2f}   [{fresh[1]:7.2f}, {fresh[2]:7.2f}]   {'direct' if q['direct'] else 'linked'}"
        )
    x, y = 103360000, 483520000
    rate = (samples[y] - samples[x]) / math.log2(y / x)
    print("Elo per doubling", *[round(k, 2) for k in stats(rate)])
    for n in sorted(ladder):
        if n <= y:
            continue
        diff = samples[n] - (samples[y] + rate * math.log2(n / y))
        print(f"{n:,} minus reference", *[round(k, 2) for k in stats(diff)])
    print(
        "Verified PGN moves and estimates."
        if replay
        else "Verified scores from headers. Add --replay to check the moves."
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument(
        "directory", type=Path, nargs="?", default=Path(__file__).resolve().parent
    )
    args.add_argument("--replay", action="store_true")
    a = args.parse_args()
    main(a.directory, a.replay)
