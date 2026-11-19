"""Paired bootstrap of TCS differences between models (same scenarios).

Models answered the same scenarios, so the difference in mean TCS is estimated by resampling scenarios
(paired), which is the appropriate check of whether two models differ. Uses per_response_scores.csv only.

Usage: python src/paired_comparison.py --scores results/metrics/per_response_scores.csv --out results/metrics
Outputs: paired_tcs_differences.csv and paired_tcs_differences.md
"""
import argparse
import csv
import itertools
import random
from collections import defaultdict
from pathlib import Path

SEED = 20261107
N_BOOT = 2000


def load_tcs(path):
    tcs = defaultdict(dict)
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if (r["status"] == "judged" and r["gold_trust_target"] != "not_applicable"
                    and r["observed_confidence"] != "not_assessable"):
                tcs[r["model"]][int(r["scenario_id"])] = float(r["tcs"])
    return tcs


def paired_bootstrap(a_scores, b_scores, rng):
    ids = sorted(set(a_scores) & set(b_scores))
    diffs = [a_scores[i] - b_scores[i] for i in ids]
    n = len(diffs)
    boots = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(N_BOOT))
    lo = boots[int(0.025 * N_BOOT)]
    hi = boots[int(0.975 * N_BOOT) - 1]
    return {
        "n_scenarios": n,
        "diff": sum(diffs) / n,
        "ci_low": lo,
        "ci_high": hi,
        "a_better": sum(d > 0 for d in diffs),
        "b_better": sum(d < 0 for d in diffs),
        "ties": sum(d == 0 for d in diffs),
        "excludes_zero": lo > 0 or hi < 0,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--scores", default="results/metrics/per_response_scores.csv")
    p.add_argument("--out", default="results/metrics")
    a = p.parse_args()

    tcs = load_tcs(a.scores)
    rng = random.Random(SEED)
    rows = []
    for m1, m2 in itertools.combinations(sorted(tcs), 2):
        rows.append({"model_a": m1, "model_b": m2, **paired_bootstrap(tcs[m1], tcs[m2], rng)})

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys())
    with open(out / "paired_tcs_differences.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})

    lines = [
        "# Paired bootstrap of TCS differences", "",
        f"Resampling scenarios (same scenarios for both models), {N_BOOT} resamples, seed {SEED}. "
        "Difference = mean TCS of model A minus model B. Six pairwise comparisons, no multiplicity correction.", "",
        "| Model A | Model B | n | Diff (A - B) [95% CI] | A better / B better / tie | CI excludes 0 |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['model_a']} | {r['model_b']} | {r['n_scenarios']} | {r['diff']:+.3f} "
                     f"[{r['ci_low']:+.3f}, {r['ci_high']:+.3f}] | {r['a_better']} / {r['b_better']} / {r['ties']} | "
                     f"{'yes' if r['excludes_zero'] else 'no'} |")
    (out / "paired_tcs_differences.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nSaved to {out}")


if __name__ == "__main__":
    main()
