#!/usr/bin/env python3
"""Add up a builder's tokens from its logs, counting each message once.

Usage:
  tally.py <claude|codex|cursor> <log> [<log> ...] [--prices IN,CW5M,CW1H,CR,OUT]

Pass every path log-paths.sh prints (directories are searched for logs).
--prices are US dollars per million tokens: uncached input, cache write (5 min),
cache write (1 h), cache read, output. Look them up on the day; this script holds none.

claude: Claude Code .jsonl - one count per message id (Claude Code writes the same usage
        on several lines of one message), sub agent logs included.
codex:  Codex rollout .jsonl - the last cumulative total in each file. input_tokens
        there includes cached_input_tokens, so uncached input = input - cached.
cursor: the stream-json builder-*.log files - the usage on each "result" line (one per
        turn). inputTokens there includes cache reads and writes (seen on 2026-11-13:
        23,937 input with 19,528 cache read), so uncached input = input - read - write.
"""
import json
import sys
from pathlib import Path

KEYS = ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")


def files(paths, family):
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            yield from sorted(p.rglob("*.jsonl" if family != "cursor" else "*.log"))
        elif p.is_file():
            yield p


def lines(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if line.startswith("{"):
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def claude(paths):
    seen, total, models = set(), dict.fromkeys(KEYS, 0), {}
    for path in files(paths, "claude"):
        for entry in lines(path):
            message = entry.get("message") or {}
            usage = message.get("usage")
            if entry.get("type") != "assistant" or not usage:
                continue
            key = message.get("id") or entry.get("requestId") or entry.get("uuid")
            if key in seen:
                continue
            seen.add(key)
            split = usage.get("cache_creation") or {}
            write_1h = split.get("ephemeral_1h_input_tokens", 0)
            write_all = usage.get("cache_creation_input_tokens", 0)
            total["input"] += usage.get("input_tokens", 0)
            total["cache_write_1h"] += write_1h
            total["cache_write_5m"] += write_all - write_1h
            total["cache_read"] += usage.get("cache_read_input_tokens", 0)
            total["output"] += usage.get("output_tokens", 0)
            model = message.get("model", "?")
            models[model] = models.get(model, 0) + 1
    return total, len(seen), models


def codex(paths):
    total, counted, models = dict.fromkeys(KEYS, 0), 0, {}
    for path in files(paths, "codex"):
        last = None
        for entry in lines(path):
            payload = entry.get("payload") or {}
            if entry.get("type") == "turn_context" and payload.get("model"):
                models[payload["model"]] = models.get(payload["model"], 0) + 1
            if payload.get("type") == "token_count" and (payload.get("info") or {}).get("total_token_usage"):
                last = payload["info"]["total_token_usage"]
        if last:
            counted += 1
            cached = last.get("cached_input_tokens", 0)
            write = last.get("cache_write_input_tokens", 0)
            total["input"] += last.get("input_tokens", 0) - cached - write
            total["cache_write_5m"] += write
            total["cache_read"] += cached
            total["output"] += last.get("output_tokens", 0)
    return total, counted, models


def cursor(paths):
    total, counted, models = dict.fromkeys(KEYS, 0), 0, {}
    for path in files(paths, "cursor"):
        for entry in lines(path):
            if entry.get("type") == "system" and entry.get("model"):
                models[entry["model"]] = models.get(entry["model"], 0) + 1
            if entry.get("type") != "result" or not entry.get("usage"):
                continue
            usage = entry["usage"]
            counted += 1
            read, write = usage.get("cacheReadTokens", 0), usage.get("cacheWriteTokens", 0)
            raw_in = usage.get("inputTokens", 0)
            total["input"] += raw_in - read - write if raw_in >= read + write else raw_in
            total["cache_write_5m"] += write
            total["cache_read"] += read
            total["output"] += usage.get("outputTokens", 0)
    return total, counted, models


def main(argv):
    if len(argv) < 3 or argv[1] not in ("claude", "codex", "cursor"):
        print(__doc__)
        return 2
    prices = None
    args = argv[2:]
    if "--prices" in args:
        i = args.index("--prices")
        prices = [float(x) for x in args[i + 1].split(",")]
        args = args[:i] + args[i + 2:]
    total, counted, models = {"claude": claude, "codex": codex, "cursor": cursor}[argv[1]](args)
    unit = {"claude": "messages", "codex": "session files", "cursor": "turns"}[argv[1]]
    print(f"counted {counted} {unit}; models seen: {models or 'none'}")
    for key in KEYS:
        print(f"{key:>15}: {total[key]:,}")
    if prices:
        cost = sum(total[k] * p / 1_000_000 for k, p in zip(KEYS, prices))
        for key, price in zip(KEYS, prices):
            print(f"{key:>15}: {total[key]:,} x ${price}/M = ${total[key] * price / 1_000_000:,.2f}")
        print(f"{'total':>15}: ${cost:,.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
