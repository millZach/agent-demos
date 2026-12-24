"""Read the portable PGN archive. Recompute historical anchor scores and paired changes."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile

import numpy as np

ANCHOR = {5000: 2220, 10000: 2470, 20000: 2700, 50000: 2960, 100000: 3100, 200000: 3230}


def fit(rates, anchors):
    r = np.asarray(rates, dtype=np.float64).ravel()
    a = np.array(anchors, dtype=np.float64)
    assert len(a) > 0 and np.isfinite(a).all() and (r >= 0).all() and (r <= 1).all()
    lo = np.full(len(r), a.min() - 6000.0)
    hi = np.full(len(r), a.max() + 6000.0)
    for i in range(50):
        middle = (lo + hi) * 0.5
        expected = (
            1.0 / (1.0 + 10.0 ** ((a[None, :] - middle[:, None]) / 400.0))
        ).mean(1)
        near = expected < r
        lo[near] = middle[near]
        hi[~near] = middle[~near]
    estimate = (lo + hi) * 0.5
    estimate[r == 1.0] = np.inf
    estimate[r == 0.0] = -np.inf
    return estimate


def get(z, key):
    return json.loads(z.read(key))


def read_archive(filename):
    results = {}
    nets = set()
    tags = set()
    inputs = set()
    prefixes = set()
    record = {}
    with ZipFile(filename) as z:
        for name in z.namelist():
            if not name.startswith("test/ladder-") or not name.endswith("/rating.json"):
                continue
            path = name.rsplit("/", 1)[0]
            p = path + "/"
            m = get(z, p + "manifest.json")
            v = get(z, p + "verified.json")
            r = get(z, name)
            assert v["audit"] == "PASS" and m["mode"] == "ladder"
            assert (
                m["net_sha256"] == r["model"]
                and m["budgets"] == r["budgets"]
                and v["games"] == 100
            )
            nets.add(r["model"])
            tags.add(r["label"])
            inputs.add(m["opening_sha256"])
            cap = r["budgets"]["sf"]
            assert r["anchor"] == ANCHOR[cap] and cap not in results
            tally = []
            pairs = []
            raw = []
            extended = []
            rows = v["records"]
            assert len(rows) == 100
            for i in range(0, 100, 2):
                a, b = rows[i : i + 2]
                assert a["pair"] == b["pair"] == i // 2 + 1 and a["book"] == b["book"]
                assert a["color"] != b["color"]
                pairs.append((tuple(a["book"]), a["color"]))
                score = []
                for g in (a, b):
                    assert g["sha256_model"] == r["model"] and g["opponent"] == "sf"
                    result = (
                        0.5
                        if g["result"] == "1/2-1/2"
                        else float((g["result"] == "1-0") == (g["color"] == "white"))
                    )
                    assert g["score"] == result
                    if g["plies"] > 300:
                        extended.append(g["game"])
                    raw.append(result)
                    score.append(result if g["plies"] <= 300 else 0.5)
                tally.append(sum(score) / 2.0)
            assert len(set(pairs)) == 50 and extended == r["past_300"]
            if results:
                assert list(next(iter(results.values())).keys()) == pairs
            results[cap] = dict(zip(pairs, tally))
            actual = float(np.mean(tally))
            assert abs(r["score"] - actual) < 1e-10
            q = fit([actual], [ANCHOR[cap]])[0]
            if math.isfinite(q):
                assert abs(q - r["performance"]) <= 0.0051
            for key, val in [("wins", 1), ("draws", 0.5), ("losses", 0)]:
                assert raw.count(val) == r[key]
            record[cap] = r
            prefixes.add(path.rsplit("-", 1)[0])
        assert len(prefixes) == len(tags) == len(nets) == len(inputs) == 1
        primary = get(z, next(iter(prefixes)) + ".json")
        eligible = [
            cap
            for cap in record
            if not (primary.get("extra_5k", False) and cap == 5000)
        ]
        if primary.get("extra_5k", False):
            assert record[10000]["score"] >= 0.4 and 5000 in record and 20000 in record
        closest = min(eligible, key=lambda c: (abs(record[c]["score"] - 0.5), c))
        assert primary["estimate"] == record[closest]
    assert len(results) >= 2
    return {
        "primary": record[closest],
        "rungs": record,
        "data": results,
        "openings": next(iter(inputs)),
        "tag": next(iter(tags)),
        "model": next(iter(nets)),
    }


def finite(v):
    return round(float(v), 8) if np.isfinite(v) else None


def interval(values):
    return [finite(x) for x in np.percentile(values, [2.5, 97.5], method="nearest")]


def infer(experiments):
    keys = sorted(set.intersection(*(set(e["data"]) for e in experiments)))
    assert len({e["openings"] for e in experiments}) == 1 and len(
        {e["tag"] for e in experiments}
    ) == len(experiments)
    assert len({e["primary"]["budgets"]["lc0"] for e in experiments}) == 1
    anchor = [ANCHOR[k] for k in keys]
    order = list(experiments[0]["data"][keys[0]])
    indices = np.random.default_rng(2391414).integers(0, 50, size=(10000, 50))
    summary = {
        "same_search_limits": keys,
        "paired_openings": 50,
        "resamples": 10000,
        "anchor_elos": anchor,
        "label": "Conditional on historical Stockfish 13 anchors and the listed node limits. Not a human rating.",
        "series": {},
    }
    paired = []
    for e in experiments:
        pts = np.array([[e["data"][cap][opening] for cap in keys] for opening in order])
        means = pts.mean(1)
        overall = float(means.mean())
        boot = means[indices].mean(1)
        result = fit(np.r_[overall, boot], anchor)
        assert np.isfinite(result).all()
        paired.append((np.r_[overall, boot], result))
        summary["series"][e["tag"]] = {
            "primary": e["primary"],
            "rungs": e["rungs"],
            "pooled_score": overall,
            "pooled_score_ci": interval(boot),
            "sensitivity_rating": finite(result[0]),
            "sensitivity_ci": interval(result[1:]),
        }
    if len(paired) == 2:
        summary["change"] = {}
        for k, x, y in zip(["score", "historical_points"], paired[0], paired[1]):
            delta = y - x
            summary["change"][k] = {
                "estimate": finite(delta[0]),
                "paired_ci": interval(delta[1:]),
            }
    return summary


def test():
    a = fit([0.25, 0.5, 0.75], [2400])
    assert np.allclose(
        a,
        [2400.0 - 400 * math.log10(3), 2400, 2400.0 + 400 * math.log10(3)],
        rtol=1.0e-12,
    )
    assert abs(fit([0.5], [2200, 2400, 2600])[0] - 2400) < 1.0e-9
    assert np.all(np.diff(fit(np.linspace(0.01, 0.99, 100), [2220, 2470, 2700])) > 0)
    print("PASS single reference identity, symmetric anchors and ordered scores")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("input", nargs="*", type=Path)
    a.add_argument("--out", type=Path)
    args = a.parse_args()
    test()
    if args.input:
        items = [read_archive(i) for i in args.input]
        result = infer(items)
        result["input_sha256"] = {
            f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in args.input
        }
        if args.out:
            args.out.write_text(json.dumps(result, indent=2) + "\n")
        for tag, d in result["series"].items():
            print(
                tag,
                d["primary"]["performance"],
                d["sensitivity_rating"],
                d["sensitivity_ci"],
            )
        if "change" in result:
            print(result["change"])
