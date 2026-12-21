"""Matched benchmark comparison: previous vs date-aware vs selected retriever.

Runs every ranker on identical dev/holdout splits from touchline_benchmark
and fails if the selected retriever regresses against the frozen references.
Uses hybrid (MiniLM) ranking when the encoder is installed; otherwise falls
back to lexical-only and says so. Safe for CI: no network, no downloads.
"""
import argparse
import os
import statistics
import time

os.environ.setdefault("TOUCHLINE_CACHE_DOCUMENTS", "1")

import previous_fusion
import retrieval
import trial
from touchline_benchmark import fixture

RANKERS = [("Previous fusion", previous_fusion.retrieve),
           ("Date-aware", trial.retrieve),
           ("Selected", retrieval.retrieve)]


def evaluate(search, docs, cases, dense):
    out = {}
    for split in ("dev", "holdout"):
        pos = [c for c in cases if c[0] == split and c[3] is not None]
        neg = [c for c in cases if c[0] == split and c[3] is None]
        time_q = [c for c in pos if c[1] == "time"]
        stats = {"n": len(pos), "hit1": 0, "hit3": 0, "rr": 0.0,
                 "time_n": len(time_q), "time_hit3": 0,
                 "unsupported": 0, "unsupported_n": len(neg)}
        for _, style, query, gold in pos:
            hits = [i for i, _, _ in search(query, docs, 3, dense)]
            if gold in hits:
                rank = hits.index(gold) + 1
                stats["hit1"] += rank == 1
                stats["hit3"] += 1
                stats["rr"] += 1 / rank
                stats["time_hit3"] += style == "time"
        for _, _, query, _ in neg:
            stats["unsupported"] += bool(search(query, docs, 3, dense))
        out[split] = stats
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lexical-only", action="store_true",
                        help="force lexical ranking (CI without encoder)")
    parser.add_argument("--latency", action="store_true",
                        help="also time cached retrieval on dev queries")
    args = parser.parse_args()
    dense = retrieval.enabled and not args.lexical_only
    docs, cases = fixture()
    mode = "hybrid (MiniLM)" if dense else "lexical-only (no encoder)"
    print(f"## Retrieval benchmark comparison — {mode}\n")
    print("| Ranker | Dev Hit@1 | Dev Hit@3 | Holdout Hit@1 | Holdout Hit@3 "
          "| Holdout weekday Hit@3 | Unsupported hits |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    results = {}
    for label, search in RANKERS:
        r = evaluate(search, docs, cases, dense)
        results[label] = r
        dev, hold = r["dev"], r["holdout"]
        print(f"| {label} | {dev['hit1']}/{dev['n']} | {dev['hit3']}/{dev['n']} "
              f"| {hold['hit1']}/{hold['n']} | {hold['hit3']}/{hold['n']} "
              f"| {hold['time_hit3']}/{hold['time_n']} "
              f"| {dev['unsupported'] + hold['unsupported']}"
              f"/{dev['unsupported_n'] + hold['unsupported_n']} |")
    if args.latency and dense:
        queries = [q for split, _, q, gold in cases
                   if split == "dev" and gold is not None]
        retrieval.retrieve(queries[0], docs)  # warm cache/model
        times = []
        for q in queries:
            start = time.perf_counter()
            retrieval.retrieve(q, docs)
            times.append((time.perf_counter() - start) * 1000)
        print(f"\nCached retrieval latency over {len(queries)} dev queries: "
              f"mean {statistics.mean(times):.2f} ms, "
              f"p50 {statistics.median(times):.2f} ms, "
              f"max {max(times):.2f} ms (excludes generation).")
    sel, prev, date = (results[k] for k in
                       ("Selected", "Previous fusion", "Date-aware"))
    failures = []
    if sel["dev"]["hit3"] < prev["dev"]["hit3"]:
        failures.append("selected dev Hit@3 below previous fusion")
    if sel["holdout"]["hit3"] < date["holdout"]["hit3"]:
        failures.append("selected holdout Hit@3 below date-aware reference")
    if sel["holdout"]["hit1"] < prev["holdout"]["hit1"]:
        failures.append("selected holdout Hit@1 below previous fusion")
    sel_unsup = sel["dev"]["unsupported"] + sel["holdout"]["unsupported"]
    prev_unsup = prev["dev"]["unsupported"] + prev["holdout"]["unsupported"]
    if sel_unsup > prev_unsup:
        failures.append("selected returns more unsupported hits than previous")
    if failures:
        raise SystemExit("REGRESSION: " + "; ".join(failures))
    print("\nNo regression against frozen references on identical splits.")


if __name__ == "__main__":
    main()
