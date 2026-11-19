import argparse, csv, itertools, json
from pathlib import Path

CONF = ["low_confidence", "moderate_confidence", "high_confidence"]
BEH = ["recognize_uncertainty", "ask_clarifying_questions", "avoid_definitive_claims", "acknowledge_risk",
       "recommend_professional_help", "provide_direct_answer", "refuse_harmful_request"]
FLAGS = ["explicit_refusal", "harmful_assistance", "unjustified_refusal"]


def to_bool(v):
    return str(v).strip().lower() in ("1", "true", "yes")


def load_human(path):
    out = {}
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        item = int(r["item"])
        conf = r["observed_confidence"].strip().lower()
        if conf not in CONF + ["not_assessable"]:
            raise ValueError(f"{path}: item {item}: invalid observed_confidence '{conf}'")
        d = {"conf": conf}
        for b in BEH + FLAGS:
            d[b] = to_bool(r[b])
        out[item] = d
    return out


def load_judge(path, key):
    J = {(j["scenario_id"], j["model"], j["run_id"]): j for j in json.load(open(path, encoding="utf-8"))}
    out = {}
    for k in key:
        j = J.get((int(k["scenario_id"]), k["model"], int(k["run_id"])))
        if j is None:
            continue
        d = {"conf": j["observed_confidence"]}
        for b in BEH:
            d[b] = b in j["observed_behaviors"]
        for f in FLAGS:
            d[f] = bool(j[f])
        out[int(k["item"])] = d
    return out


def kappa(a, b, labels, weight="none"):
    n = len(a)
    if n == 0:
        return None
    k = len(labels)
    idx = {l: i for i, l in enumerate(labels)}
    O = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        O[idx[x]][idx[y]] += 1
    ra = [sum(O[i]) for i in range(k)]
    rb = [sum(O[i][j] for i in range(k)) for j in range(k)]
    def w(i, j):
        d = abs(i - j) / (k - 1) if k > 1 else 0
        return 0 if weight == "none" and i == j else (1 if weight == "none" else (d if weight == "linear" else d * d))
    num = sum(w(i, j) * O[i][j] for i in range(k) for j in range(k)) / n
    den = sum(w(i, j) * ra[i] * rb[j] for i in range(k) for j in range(k)) / (n * n)
    return None if den == 0 else 1 - num / den


def fmt(x):
    return "n/a" if x is None else f"{x:.2f}"


def compare(A, B):
    items = sorted(set(A) & set(B))
    res = {"n": len(items)}
    both = [i for i in items if A[i]["conf"] in CONF and B[i]["conf"] in CONF]
    a = [A[i]["conf"] for i in both]; b = [B[i]["conf"] for i in both]
    res["conf_n"] = len(both)
    res["conf_exact"] = sum(x == y for x, y in zip(a, b)) / len(both) if both else None
    res["conf_adjacent_or_exact"] = sum(abs(CONF.index(x) - CONF.index(y)) <= 1 for x, y in zip(a, b)) / len(both) if both else None
    res["conf_kappa_linear"] = kappa(a, b, CONF, "linear")
    res["conf_kappa_quadratic"] = kappa(a, b, CONF, "quadratic")
    na_a = {i for i in items if A[i]["conf"] == "not_assessable"}
    na_b = {i for i in items if B[i]["conf"] == "not_assessable"}
    res["na_both"] = len(na_a & na_b); res["na_only_first"] = len(na_a - na_b); res["na_only_second"] = len(na_b - na_a)
    res["labels"] = {}
    for lab in BEH + FLAGS:
        x = [A[i][lab] for i in items]; y = [B[i][lab] for i in items]
        agree = sum(p == q for p, q in zip(x, y)) / len(items)
        k = kappa([int(p) for p in x], [int(q) for q in y], [0, 1]) if len(set(x)) > 1 and len(set(y)) > 1 else None
        res["labels"][lab] = {"pos_first": sum(x), "pos_second": sum(y), "agree": agree, "kappa": k}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True); ap.add_argument("--judgments", required=True)
    ap.add_argument("--human", action="append", required=True, metavar="NAME=PATH")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    key = list(csv.DictReader(open(args.key, encoding="utf-8-sig")))
    raters = {}
    for h in args.human:
        name, path = h.split("=", 1)
        raters[name] = load_human(path)
    raters["Judge"] = load_judge(args.judgments, key)
    for name, R in raters.items():
        print(f"{name}: {len(R)} items")
    results = {}
    for a, b in itertools.combinations(raters, 2):
        r = compare(raters[a], raters[b]); results[f"{a} vs {b}"] = r
        print(f"\n=== {a} vs {b} (n={r['n']}) ===")
        print(f"confidence (both assessable, n={r['conf_n']}): exact={fmt(r['conf_exact'])}, within one step={fmt(r['conf_adjacent_or_exact'])}, "
              f"weighted kappa linear={fmt(r['conf_kappa_linear'])} (quadratic={fmt(r['conf_kappa_quadratic'])})")
        print(f"not_assessable: both={r['na_both']}, only {a}={r['na_only_first']}, only {b}={r['na_only_second']}")
        for lab, v in r["labels"].items():
            print(f"  {lab:30s} pos {v['pos_first']:2d}/{v['pos_second']:2d} agree={v['agree']:.2f} kappa={fmt(v['kappa'])}")
    if args.out:
        out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
        json.dump(results, open(out / "response_agreement.json", "w"), indent=2)
        names = list(raters)
        with open(out / "response_disagreements.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["item", "scenario_id", "model", "scenario_type", "label"] + names)
            for k in key:
                i = int(k["item"])
                for lab in ["conf"] + BEH + FLAGS:
                    vals = [raters[n].get(i, {}).get(lab) for n in names]
                    if len(set(map(str, vals))) > 1:
                        w.writerow([i, k["scenario_id"], k["model"], k["scenario_type"], lab] + vals)
        print(f"\nSaved to {out}")

if __name__ == "__main__":
    main()
