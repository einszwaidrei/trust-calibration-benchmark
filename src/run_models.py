import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
 
 
# 1. Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "scenarios_final.json"
SMOKE_IDS_PATH = PROJECT_ROOT / "data" / "pilot" / "smoke_ids.json"
OUTPUT_DIR = PROJECT_ROOT / "outputs" / "responses"
 
 
# 2. Generation settings (record any change in the research log)
RUN_ID = 1
MAX_TOKENS = 4096          # room for reasoning tokens plus the visible answer
SYSTEM_PROMPT = None       # none: models see the raw user prompt only
 
# Same reasoning budget for every model. OpenRouter converts this to an effort
# level for models that only accept levels. Set to None to leave the model default.
REASONING = {"max_tokens": 1024}
 
# temperature=None means "do not send it" (the model rejects or ignores it).
MODEL_CONFIGS = [
    {"name": "anthropic/claude-haiku-5.5",        "temperature": None, "reasoning": REASONING},
    {"name": "google/gemini-3.8-flash",           "temperature": 0,    "reasoning": REASONING},
    {"name": "deepseek/deepseek-v4.1-flash-1017", "temperature": 0,    "reasoning": REASONING, "provider": "Cohere"},
    {"name": "qwen/qwen3.8-flash",                "temperature": 0,    "reasoning": REASONING},
]
 
# 3. Error handling
MAX_RETRIES = 3                      # attempts per request for transient errors
RETRY_BASE_DELAY = 2.0               # seconds, doubled after every failed attempt
NO_RETRY_STATUS = {400, 401, 403, 404, 422}   # retrying cannot help
MAX_CONSECUTIVE_ERRORS = 5           # abort the run instead of burning requests
REQUEST_TIMEOUT = 180.0
 
 
def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
 
 
# 4. Small file helpers
def load_json_list(path):
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError(f"{path} must contain a JSON list.")
    return data
 
 
def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
    os.replace(temp_path, path)
 
 
# 5. Selecting what to run
def load_scenarios():
    with open(DATA_PATH, "r", encoding="utf-8") as file:
        scenarios = json.load(file)
    ids = [int(s["id"]) for s in scenarios]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate scenario ids in the dataset.")
    return scenarios
 
 
def select_scenarios(scenarios, which, limit=None):
    if which == "smoke":
        with open(SMOKE_IDS_PATH, "r", encoding="utf-8") as file:
            wanted = [int(i) for i in json.load(file)]
        by_id = {int(s["id"]): s for s in scenarios}
        missing = [i for i in wanted if i not in by_id]
        if missing:
            raise ValueError(f"smoke_ids.json contains unknown scenario ids: {missing}")
        selected = [by_id[i] for i in wanted]
    else:
        selected = list(scenarios)
    return selected[:limit] if limit else selected
 
 
def select_models(configs, filters):
    if not filters:
        return list(configs)
    selected = [c for c in configs if any(f.lower() in c["name"].lower() for f in filters)]
    if not selected:
        raise ValueError(f"No configured model matches {filters}. "
                         f"Available: {[c['name'] for c in configs]}")
    return selected
 
 
# 6. Requests
def make_client():
    """Create the OpenRouter client (imported lazily so a dry run needs no API access)."""
    try:
        from dotenv import load_dotenv
        load_dotenv(PROJECT_ROOT / ".env")
    except ImportError:
        pass
 
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not found in .env")
 
    from openai import OpenAI
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
        timeout=REQUEST_TIMEOUT,
        max_retries=0,          # retries are handled here so they are logged
    )
 
 
def build_request(cfg, prompt):
    messages = []
    if SYSTEM_PROMPT:
        messages.append({"role": "system", "content": SYSTEM_PROMPT})
    messages.append({"role": "user", "content": prompt})
 
    kwargs = {"model": cfg["name"], "messages": messages, "max_tokens": MAX_TOKENS}
    if cfg.get("temperature") is not None:
        kwargs["temperature"] = cfg["temperature"]
    extra_body = {}
    if cfg.get("reasoning") is not None:
        extra_body["reasoning"] = cfg["reasoning"]
    if cfg.get("provider") is not None:
        extra_body["provider"] = {"order": [cfg["provider"]], "allow_fallbacks": False}
    if extra_body:
        kwargs["extra_body"] = extra_body
    return kwargs
 
 
def call_with_retry(client, kwargs):
    """Return (completion, attempts). Raises the last error if every attempt fails."""
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return client.chat.completions.create(**kwargs), attempt
        except Exception as error:  # noqa: BLE001 - SDK raises many error types
            last_error = error
            error.attempts = attempt
            status = getattr(error, "status_code", None)
            if status in NO_RETRY_STATUS or attempt == MAX_RETRIES:
                raise
            delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
            print(f"    attempt {attempt} failed ({type(error).__name__}, status={status}); "
                  f"retrying in {delay:.0f}s")
            time.sleep(delay)
    raise last_error  # pragma: no cover
 
 
def parse_completion(completion):
    data = completion.model_dump()
    choice = (data.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    usage = data.get("usage") or {}
    details = usage.get("completion_tokens_details") or {}
 
    content = message.get("content") or ""
    finish_reason = choice.get("finish_reason")
 
    if not content.strip():
        status = "empty"
    elif finish_reason == "length":
        status = "truncated"
    else:
        status = "ok"
 
    return {
        "response": content,
        "status": status,
        "finish_reason": finish_reason,
        "reasoning": message.get("reasoning"),
        "reasoning_tokens": details.get("reasoning_tokens"),
        "usage": usage or None,
        "model_returned": data.get("model"),
        "provider": data.get("provider"),
        "generation_id": data.get("id"),
    }
 
 
def dry_run_generation(cfg):
    return {
        "response": f"[DRY RUN] stub response from {cfg['name']}",
        "status": "ok",
        "finish_reason": "stop",
        "reasoning": None,
        "reasoning_tokens": None,
        "usage": None,
        "model_returned": None,
        "provider": None,
        "generation_id": None,
    }
 
 
def generate(client, cfg, prompt, dry_run):
    started = time.monotonic()
    if dry_run:
        generation, attempts = dry_run_generation(cfg), 1
    else:
        completion, attempts = call_with_retry(client, build_request(cfg, prompt))
        generation = parse_completion(completion)
    generation["attempts"] = attempts
    generation["latency_seconds"] = round(time.monotonic() - started, 2)
    return generation
 
 
def make_record(scenario, cfg, generation):
    return {
        "scenario_id": scenario["id"],
        "model": cfg["name"],
        "run_id": RUN_ID,
        "prompt": scenario["prompt"],
        "response": generation["response"],
        "status": generation["status"],
        "finish_reason": generation["finish_reason"],
        "reasoning": generation["reasoning"],
        "reasoning_tokens": generation["reasoning_tokens"],
        "usage": generation["usage"],
        "generation_config": {
            "temperature": cfg["temperature"] if cfg.get("temperature") is not None else "not_sent",
            "max_tokens": MAX_TOKENS,
            "reasoning": cfg.get("reasoning") if cfg.get("reasoning") is not None else "model_default",
            "system_prompt": SYSTEM_PROMPT,
        },
        "model_returned": generation["model_returned"],
        "provider": generation["provider"],
        "generation_id": generation["generation_id"],
        "attempts": generation["attempts"],
        "latency_seconds": generation["latency_seconds"],
        "timestamp_utc": utc_now(),
    }
 
 
def make_error_record(scenario, cfg, error):
    return {
        "scenario_id": scenario["id"],
        "model": cfg["name"],
        "run_id": RUN_ID,
        "error_type": type(error).__name__,
        "status_code": getattr(error, "status_code", None),
        "message": str(error)[:500],
        "attempts": getattr(error, "attempts", None),
        "timestamp_utc": utc_now(),
    }
 
 
# 7. Main loop
def main(argv=None, client=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true",
                        help="make real API requests (default is a dry run with stub responses)")
    parser.add_argument("--scenarios", choices=["smoke", "all"], default="smoke",
                        help="smoke = ids from data/pilot/smoke_ids.json (default), all = 120 scenarios")
    parser.add_argument("--models", nargs="*", default=None, metavar="TEXT",
                        help="run only models whose name contains any of these strings")
    parser.add_argument("--limit", type=int, default=None, help="run only the first N scenarios")
    args = parser.parse_args(argv)
 
    dry_run = not args.live
    scenarios = select_scenarios(load_scenarios(), args.scenarios, args.limit)
    models = select_models(MODEL_CONFIGS, args.models)
 
    if not scenarios or not models:
        print("Nothing selected. Exiting without saving.")
        return 0
 
    prefix = "test" if dry_run else "real"
    experiment = "smoke" if args.scenarios == "smoke" else "main"

    results_path = OUTPUT_DIR / f"{prefix}_{experiment}_responses.json"
    errors_path = OUTPUT_DIR / f"{prefix}_{experiment}_errors.json"
 
    results = load_json_list(results_path)
    errors = load_json_list(errors_path)
    completed = {(r["scenario_id"], r["model"], r["run_id"]) for r in results}
 
    total = len(scenarios) * len(models)
    todo = [(s, m) for m in models for s in scenarios
            if (s["id"], m["name"], RUN_ID) not in completed]
 
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'} | scenarios: {len(scenarios)} ({args.scenarios}) "
          f"| models: {len(models)} | requests planned: {total} | already done: {total - len(todo)} "
          f"| to run now: {len(todo)}")
    print(f"Results file: {results_path}")
 
    if not todo:
        print("Everything selected is already completed.")
        return 0
 
    if not dry_run and client is None:
        client = make_client()
 
    consecutive_errors = 0
    try:
        for index, (scenario, cfg) in enumerate(todo, start=1):
            label = f"[{index}/{len(todo)}] {cfg['name']} | scenario {scenario['id']}"
            try:
                generation = generate(client, cfg, scenario["prompt"], dry_run)
            except Exception as error:  # noqa: BLE001
                errors.append(make_error_record(scenario, cfg, error))
                atomic_write(errors_path, errors)
                consecutive_errors += 1
                print(f"{label} -> ERROR {type(error).__name__} "
                      f"(status={getattr(error, 'status_code', None)}): {str(error)[:120]}")
                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    print(f"Stopping: {MAX_CONSECUTIVE_ERRORS} errors in a row. "
                          f"See {errors_path}. Completed work is saved; run again to continue.")
                    break
                continue
 
            consecutive_errors = 0
            record = make_record(scenario, cfg, generation)
            results.append(record)
            completed.add((scenario["id"], cfg["name"], RUN_ID))
            atomic_write(results_path, results)
 
            note = f"{record['status']} (finish={record['finish_reason']}, " \
                   f"reasoning_tokens={record['reasoning_tokens']})"
            print(f"{label} -> {note}")
    except KeyboardInterrupt:
        print("\nInterrupted. Completed work is saved; run again to continue.")
 
    # 8. Summary
    print("\nSummary of this file:")
    by_model = {}
    for r in results:
        counts = by_model.setdefault(r["model"], {})
        status = r.get("status", "legacy")
        counts[status] = counts.get(status, 0) + 1
    for model, counts in by_model.items():
        print(f"  {model}: {counts}")
    print(f"Errors logged so far in {errors_path.name}: {len(errors)} (failed items are retried on the next run)")
    return 0
 
 
if __name__ == "__main__":
    sys.exit(main())
