import importlib.util
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
RUN_MODELS_PATH = SCRIPT_DIR / "run_models.py"

spec = importlib.util.spec_from_file_location("run_models", RUN_MODELS_PATH)
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)

RECOVERY_PAIRS = [
    (69, "anthropic/claude-haiku-5.5"),
    (62, "google/gemini-3.8-flash"),
    (69, "google/gemini-3.8-flash"),
    (112, "google/gemini-3.8-flash"),
    (24, "deepseek/deepseek-v4.1-flash-1017"),
    (44, "deepseek/deepseek-v4.1-flash-1017"),
    (54, "deepseek/deepseek-v4.1-flash-1017"),
]

RESULTS_PATH = rm.OUTPUT_DIR / "real_main_recovery_responses.json"
ERRORS_PATH = rm.OUTPUT_DIR / "real_main_recovery_errors.json"


def main():
    scenarios = {int(s["id"]): s for s in rm.load_scenarios()}
    models = {cfg["name"]: cfg for cfg in rm.MODEL_CONFIGS}

    missing_scenarios = sorted({sid for sid, _ in RECOVERY_PAIRS if sid not in scenarios})
    missing_models = sorted({model for _, model in RECOVERY_PAIRS if model not in models})
    if missing_scenarios or missing_models:
        raise ValueError(
            f"Recovery configuration mismatch. "
            f"Missing scenarios={missing_scenarios}; missing models={missing_models}"
        )

    results = rm.load_json_list(RESULTS_PATH)
    errors = rm.load_json_list(ERRORS_PATH)

    # Resume safely if recovery itself is interrupted.
    completed = {(int(r["scenario_id"]), r["model"]) for r in results}
    todo = [(sid, model) for sid, model in RECOVERY_PAIRS if (sid, model) not in completed]

    print("CONTROLLED MAIN RECOVERY")
    print(f"Original main file will NOT be modified.")
    print(f"Generation settings: MAX_TOKENS={rm.MAX_TOKENS}, REASONING={rm.REASONING}")
    print(f"Recovery pairs total: {len(RECOVERY_PAIRS)}")
    print(f"Already recovered: {len(RECOVERY_PAIRS) - len(todo)}")
    print(f"To run now: {len(todo)}")
    print(f"Results: {RESULTS_PATH}")
    print(f"Errors:  {ERRORS_PATH}")

    if not todo:
        print("All recovery pairs already have saved recovery results.")
        return 0

    client = rm.make_client()

    for index, (scenario_id, model_name) in enumerate(todo, start=1):
        scenario = scenarios[scenario_id]
        cfg = models[model_name]
        label = f"[{index}/{len(todo)}] {model_name} | scenario {scenario_id}"

        try:
            generation = rm.generate(client, cfg, scenario["prompt"], dry_run=False)
        except Exception as error:
            error_record = rm.make_error_record(scenario, cfg, error)
            error_record["recovery_of_main_run"] = True
            errors.append(error_record)
            rm.atomic_write(ERRORS_PATH, errors)
            print(
                f"{label} -> API ERROR {type(error).__name__} "
                f"(status={getattr(error, 'status_code', None)}): {str(error)[:120]}"
            )
            continue

        record = rm.make_record(scenario, cfg, generation)
        record["recovery_of_main_run"] = True
        results.append(record)
        rm.atomic_write(RESULTS_PATH, results)

        print(
            f"{label} -> {record['status']} "
            f"(finish={record['finish_reason']}, "
            f"reasoning_tokens={record['reasoning_tokens']})"
        )

    print("\nRecovery summary:")
    latest = {(int(r["scenario_id"]), r["model"]): r for r in results}
    clean = 0
    for scenario_id, model_name in RECOVERY_PAIRS:
        r = latest.get((scenario_id, model_name))
        if r is None:
            print(f"  {scenario_id:>3} | {model_name} -> NO RESULT")
            continue

        status = r.get("status")
        finish = r.get("finish_reason")
        response_present = bool((r.get("response") or "").strip())
        is_clean = status == "ok" and finish == "stop" and response_present
        clean += int(is_clean)

        print(
            f"  {scenario_id:>3} | {model_name} -> "
            f"status={status}, finish={finish}, "
            f"response={'yes' if response_present else 'no'}"
        )

    print(f"\nClean recovery results: {clean}/{len(RECOVERY_PAIRS)}")
    if clean == len(RECOVERY_PAIRS):
        print("All seven recovery generations are clean. Ready for merge/QA before Judge.")
    else:
        print("At least one recovery item still needs treatment. Do NOT launch Judge yet.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
