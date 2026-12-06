#!/usr/bin/env python3
"""Estimate what model routing saved in one run, from measured worker tokens and per-tier prices.

Usage:
  python3 scripts/routing_savings.py TOKENS_JSON PRICES_JSON

TOKENS_JSON: tokens measured per worker tier, for example
  opencode/reports/pilot-2026-04-26.tokens.json
PRICES_JSON: USD per million tokens per tier, for example
  opencode/reports/prices.template.json (fill in current list prices first)

The script compares the cost of the routed run with two baselines that send every
worker token to a single tier: all-standard and all-heavy. Every tier needs input,
output and cache_read prices. The result is an estimate for one run, not a general
saving.
"""
import json
import sys

TIERS = ("lite", "standard", "heavy")
KINDS = ("input", "output", "cache_read")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def check_prices(prices):
    missing = [f"{t}.{k}" for t in TIERS for k in KINDS
               if not isinstance((prices.get(t) or {}).get(k), (int, float))]
    if missing:
        sys.exit("Missing prices (USD per 1M tokens): " + ", ".join(missing))


def cost(tokens, price):
    return sum(tokens.get(k, 0) * price[k] for k in KINDS) / 1_000_000


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    tokens = load(argv[1])["workers"]
    prices = load(argv[2])
    check_prices(prices)

    total = {k: sum((tokens.get(t) or {}).get(k, 0) for t in TIERS) for k in KINDS}
    routed = sum(cost(tokens.get(t) or {}, prices[t]) for t in TIERS)
    print(f"Worker tokens: input={total['input']} output={total['output']} cache_read={total['cache_read']}")
    print(f"Routed cost (estimate): ${routed:.6f}")
    for base in ("standard", "heavy"):
        baseline = cost(total, prices[base])
        lower = (1 - routed / baseline) * 100 if baseline else 0.0
        print(f"All-{base} cost (estimate): ${baseline:.6f} -> {lower:.1f}% lower for this run")


if __name__ == "__main__":
    main(sys.argv)
