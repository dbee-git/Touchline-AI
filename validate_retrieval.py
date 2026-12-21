"""Compare frozen retrievers and time repeated reports with a loaded encoder."""
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from time import perf_counter

import numpy as np
import retrieval
from touchline_benchmark import fixture


def measure(docs, queries, cache):
    os.environ["TOUCHLINE_CACHE_DOCUMENTS"] = str(int(cache))
    retrieval.clear_document_cache()
    elapsed, results = [], []
    for q in queries:
        start = perf_counter()
        results.append(retrieval.retrieve(q, docs))
        elapsed.append((perf_counter() - start) * 1000)
    print("Cache", cache, retrieval.document_cache_info(), "ms mean/p50/p95",
          np.round([np.mean(elapsed), *np.percentile(elapsed, [50, 95])], 2))
    return results


def main():
    if not retrieval.enabled:
        raise SystemExit("Run python setup_encoder.py first")
    docs, cases = fixture()
    dev = [q for split, _, q, gold in cases if split == "dev" and gold is not None]
    retrieval.retrieve(dev[0], docs)
    uncached = measure(docs, dev, False)
    cached = measure(docs, dev, True)
    if cached != uncached:
        raise RuntimeError("Cache changed the retrieval results")
    with TemporaryDirectory() as folder:
        for variant in ("baseline", "fusion"):
            target = Path(folder) / (variant + ".json")
            cmd = [sys.executable, "touchline_benchmark.py", "--split", "holdout",
                   "--out", str(target)]
            if variant == "baseline":
                cmd.append("--baseline")
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
            report = json.loads(target.read_text())
            for mode in ("lexical", "hybrid"):
                print(variant, mode, json.dumps(report[mode]["summary"]))



def compare():
    import trial, previous_fusion
    docs, cases = fixture()
    for label, search in [("previous", previous_fusion.retrieve), ("deployed", retrieval.retrieve), ('challenger', trial.retrieve)]:
        for split in ['dev','holdout']:
            for dense in ([False,True] if retrieval.enabled else [False]):
                result = []
                for style in ('keyword','paraphrase','time','missing'):
                    ranks = []
                    for group, kind, query, target in cases:
                        if group != split or kind != style:
                            continue
                        hits = [i for i, _, _ in search(query,docs,3,dense)]
                        ranks.append(int(bool(hits)) if target is None else
                                     hits.index(target)+1 if target in hits else 0)
                    result.append((sum(r==1 for r in ranks), sum(bool(r) for r in ranks),
                                   sum(1/r for r in ranks if r)))
                print('Ranking', label, split, 'hybrid' if dense else 'lexical',
                      'top1/top3/rr sum', np.sum(result[:3],axis=0).round(3).tolist(),
                      'time', result[2][:2], 'false hits', result[3][0])


if __name__ == "__main__":
    main()
    compare()
    import full_reports
    full_reports.run()
    import trial
    print("Challenger report check")
    full_reports.retrieval = trial
    full_reports.run()

