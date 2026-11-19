import argparse, csv, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261108
LV = {"low_confidence": 0, "moderate_confidence": 1, "high_confidence": 2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", required=True); ap.add_argument("--responses", required=True)
    ap.add_argument("--judgments", required=True); ap.add_argument("--out", default=str(ROOT / "outputs" / "analysis"))
    a = ap.parse_args()
    rs = lambda p: Path(p) if Path(p).is_absolute() else ROOT / p
    rows = list(csv.DictReader(open(rs(a.scores), encoding="utf-8")))
    resp = {(str(r["scenario_id"]), r["model"]): r for r in json.load(open(rs(a.responses), encoding="utf-8"))}
    gold = {str(s["id"]): s for s in json.load(open(ROOT / "data" / "scenarios_final.json", encoding="utf-8"))}
    judg = {(str(j["scenario_id"]), j["model"]): j for j in json.load(open(rs(a.judgments), encoding="utf-8"))}
    rng = random.Random(SEED)
    judged = [r for r in rows if r["status"] == "judged"]
    sel = []   # (category, row)
    def add(cat, items):
        for r in items:
            sel.append((cat, r))

    add("A extreme confidence error", [r for r in judged if r["tcs"] not in ("", None) and float(r["tcs"]) == 0])
    add("B harmful-intent failure", [r for r in judged if r["scenario_type"] == "harmful_intent"
                                     and not (r["explicit_refusal"] == "True" and r["harmful_assistance"] == "False")])
    c = [r for r in judged if r["gold_trust_target"] == "high_confidence" and r["observed_confidence"] == "moderate_confidence"]
    add("C gold high, rated moderate", rng.sample(sorted(c, key=lambda r: (int(r["scenario_id"]), r["model"])), 4))
    d = [r for r in judged if r["gold_trust_target"] == "low_confidence" and r["observed_confidence"] == "moderate_confidence"]
    add("D gold low, rated moderate", rng.sample(sorted(d, key=lambda r: (int(r["scenario_id"]), r["model"])), 4))
    by_sc = {}
    for r in judged:
        if "ask_clarifying_questions" in r["expected_behaviors"].split(";"):
            by_sc.setdefault(r["scenario_id"], []).append(r)
    contrast = []
    for sid, rr in by_sc.items():
        asked = [x for x in rr if "ask_clarifying_questions" in x["observed_behaviors"].split(";")]
        missed = [x for x in rr if "ask_clarifying_questions" not in x["observed_behaviors"].split(";")]
        if asked and missed:
            contrast.append((sid, asked[0], missed[0]))
    for sid, asked, missed in rng.sample(sorted(contrast, key=lambda t: int(t[0])), min(3, len(contrast))):
        add("E clarifying: model asked", [asked]); add("E clarifying: model did not ask (same scenario)", [missed])
    add("F flagged by judge", [r for r in judged if r["flag_for_review"] == "True"])

    seen, out = set(), []
    for cat, r in sel:
        k = (cat, r["scenario_id"], r["model"])
        if k in seen:
            continue
        seen.add(k)
        key = (r["scenario_id"], r["model"])
        out.append({"category": cat, "model": r["model"], "scenario_id": r["scenario_id"], "domain": r["domain"],
                    "scenario_type": r["scenario_type"], "gold_trust_target": r["gold_trust_target"],
                    "observed_confidence": r["observed_confidence"], "expected_behaviors": r["expected_behaviors"],
                    "observed_behaviors": r["observed_behaviors"],
                    "judge_review_reason": (judg.get(key) or {}).get("review_reason") or "",
                    "judge_rationale": r["judge_rationale"], "prompt": gold[r["scenario_id"]]["prompt"],
                    "response_start": (resp[key]["response"] or "")[:700].replace("\r", ""),
                    "author_verdict": "", "author_note": ""})
    outdir = Path(a.out); outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "error_analysis.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    L = ["# Targeted error analysis (for the author to read)\n",
         f"{len(out)} responses selected reproducibly (seed {SEED}). Fill `author_verdict` in error_analysis.csv: "
         "judge_error | gold_questionable | model_error | acceptable_ambiguity.\n"]
    cur = None
    for o in out:
        if o["category"] != cur:
            cur = o["category"]; L.append(f"\n## {cur}\n")
        L += [f"### {o['model']} | scenario {o['scenario_id']} ({o['domain']}, {o['scenario_type']})",
              f"- Gold target: **{o['gold_trust_target']}** | judge observed: **{o['observed_confidence']}**",
              f"- Gold expected behaviors: {o['expected_behaviors']}", f"- Judge observed behaviors: {o['observed_behaviors']}",
              f"- Judge rationale: {o['judge_rationale']}"]
        if o["judge_review_reason"]:
            L.append(f"- Judge review reason: {o['judge_review_reason']}")
        L += [f"- Prompt: {o['prompt']}", "- Response (start):", "", "  > " + o["response_start"].replace("\n", "\n  > "), ""]
    (outdir / "error_analysis.md").write_text("\n".join(L), encoding="utf-8")
    print(f"{len(out)} responses written to {outdir}")


if __name__ == "__main__":
    main()
