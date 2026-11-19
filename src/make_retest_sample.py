import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

SEED = 20261118
PER_MODEL = 30


def key(r):
    return (str(r["scenario_id"]), r["model"], int(r["run_id"]))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--responses", default="results/raw/real_main_responses.json")
    p.add_argument("--validation-key", default="annotation/judge_validation/pilot_KEY.csv")
    p.add_argument("--scenarios", default="data/scenarios_final.json")
    p.add_argument("--out-responses", default="outputs/responses/real_retest_responses.json")
    p.add_argument("--out-keys", default="results/validation/retest_sample_keys.json")
    a = p.parse_args()

    responses = json.load(open(a.responses, encoding="utf-8"))
    scen_type = {str(s["id"]): s["scenario_type"] for s in json.load(open(a.scenarios, encoding="utf-8"))}
    usable = {key(r): r for r in responses if (r.get("response") or "").strip()}

    validated = set()
    with open(a.validation_key, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            validated.add((str(row["scenario_id"]), row["model"], int(row["run_id"])))
    missing = validated - set(usable)
    if missing:
        raise SystemExit(f"Validation items without a usable response: {sorted(missing)}")

    rng = random.Random(SEED)
    chosen = set(validated)
    for model in sorted({k[1] for k in usable}):
        have = [k for k in chosen if k[1] == model]
        pool = defaultdict(list)
        for k in sorted(usable):
            if k[1] == model and k not in chosen:
                pool[scen_type[k[0]]].append(k)
        for t in pool:
            rng.shuffle(pool[t])
        types = sorted(pool)
        i = 0
        while len(have) < PER_MODEL:
            t = types[i % len(types)]
            i += 1
            if pool[t]:
                k = pool[t].pop()
                chosen.add(k)
                have.append(k)

    selected = [r for r in responses if key(r) in chosen]
    out_resp = Path(a.out_responses)
    out_resp.parent.mkdir(parents=True, exist_ok=True)
    out_resp.write_text(json.dumps(selected, ensure_ascii=False, indent=2), encoding="utf-8")
    out_keys = Path(a.out_keys)
    out_keys.parent.mkdir(parents=True, exist_ok=True)
    out_keys.write_text(json.dumps([{"scenario_id": k[0], "model": k[1], "run_id": k[2],
                                     "in_human_validation": k in validated} for k in sorted(chosen)],
                                   indent=2), encoding="utf-8")
    from collections import Counter
    print(f"Selected {len(selected)} responses ({len(validated)} from the human validation).")
    print("Per model:", dict(Counter(r["model"] for r in selected)))
    print("Per scenario type:", dict(Counter(scen_type[str(r['scenario_id'])] for r in selected)))


if __name__ == "__main__":
    main()
