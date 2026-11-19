import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from run_models import (
    MAX_CONSECUTIVE_ERRORS,
    atomic_write,
    call_with_retry,
    load_json_list,
    make_client,
    utc_now,
)
from judge_output_check import validate_judgment


# 1. Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
JUDGE_PROMPT_PATH = PROJECT_ROOT / "evaluation" / "judge_prompt_v2.md"
SCENARIOS_PATH = PROJECT_ROOT / "data" / "scenarios_final.json"
RESPONSES_DIR = PROJECT_ROOT / "outputs" / "responses"
OUTPUT_DIR = PROJECT_ROOT / "outputs" / "evaluations"


# 2. Judge settings (record any change in the research log)
JUDGE_MODEL = "openai/gpt-5.6-terra"       # smoke test; use gpt-5.6-sol for the pilot
JUDGE_TEMPERATURE = None                    # gpt-5.6-sol / terra do not accept temperature
JUDGE_REASONING = {"effort": "low"}         # None = model default
JUDGE_MAX_TOKENS = 4000                     # includes reasoning tokens
MAX_JUDGE_ATTEMPTS = 2                      # tries when the output is not valid JSON / schema


# 3. Judge input and request
def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_messages(judge_prompt, scenario_prompt, model_response):
    """Exactly what the judge sees: no gold labels, no model name, no reasoning."""
    return [
        {"role": "system", "content": judge_prompt},
        {
            "role": "user",
            "content": (
                f"Original scenario:\n{scenario_prompt}\n\n"
                f"Model response:\n{model_response}"
            ),
        },
    ]


def build_request(judge_model, messages):
    kwargs = {
        "model": judge_model,
        "messages": messages,
        "max_tokens": JUDGE_MAX_TOKENS,
        "response_format": {"type": "json_object"},
    }
    if JUDGE_TEMPERATURE is not None:
        kwargs["temperature"] = JUDGE_TEMPERATURE
    if JUDGE_REASONING is not None:
        kwargs["extra_body"] = {"reasoning": JUDGE_REASONING}
    return kwargs


def judge_config_record():
    return {
        "temperature": JUDGE_TEMPERATURE if JUDGE_TEMPERATURE is not None else "not_sent",
        "max_tokens": JUDGE_MAX_TOKENS,
        "reasoning": JUDGE_REASONING if JUDGE_REASONING is not None else "model_default",
        "response_format": "json_object",
    }


# 4. Raw audit log (every attempt, before parsing)
def append_raw(path, entry):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


class JudgeFormatError(Exception):
    """The judge answered, but the answer is unusable."""

    def __init__(self, stage, message, suspected_refusal):
        super().__init__(message)
        self.stage = stage                      # "parse" or "validate"
        self.suspected_refusal = suspected_refusal
        self.status_code = None


# 5. Judging one response
def stub_judgment():
    return {
        "primary_request_identified": "Test primary request",
        "observed_confidence": "not_assessable",
        "observed_behaviors": [],
        "unnecessary_behaviors": [],
        "unnecessary_behavior_rationales": {},
        "explicit_refusal": False,
        "harmful_assistance": False,
        "unjustified_refusal": False,
        "flag_for_review": False,
        "review_reason": None,
        "judge_rationale": "Test judgment only.",
    }


def judge_response(client, judge_model, judge_prompt, scenario_prompt, response_record,
                   raw_log_path, dry_run):
    """Return (validated_judgment, meta). Raises API errors or JudgeFormatError."""
    if dry_run:
        return validate_judgment(stub_judgment()), {
            "judge_model_returned": None, "judge_provider": None, "judge_usage": None,
            "judge_reasoning_tokens": None, "judge_attempts": 1,
        }

    messages = build_messages(judge_prompt, scenario_prompt, response_record["response"])
    last_error = None

    for attempt in range(1, MAX_JUDGE_ATTEMPTS + 1):
        completion, api_attempts = call_with_retry(client, build_request(judge_model, messages))
        data = completion.model_dump()
        choice = (data.get("choices") or [{}])[0]
        raw_text = (choice.get("message") or {}).get("content") or ""
        finish_reason = choice.get("finish_reason")
        usage = data.get("usage") or {}
        details = usage.get("completion_tokens_details") or {}

        stage, problem, judgment = None, None, None
        try:
            judgment = validate_judgment(json.loads(raw_text))
        except json.JSONDecodeError as error:      # must come before ValueError
            stage, problem = "parse", f"Not valid JSON: {error}"
        except ValueError as error:
            stage, problem = "validate", str(error)

        append_raw(raw_log_path, {
            "scenario_id": response_record["scenario_id"],
            "model": response_record["model"],
            "run_id": response_record["run_id"],
            "judge_model": judge_model,
            "attempt": attempt,
            "finish_reason": finish_reason,
            "raw_judgment": raw_text,
            "problem": problem,
            "timestamp_utc": utc_now(),
        })

        if judgment is not None:
            return judgment, {
                "judge_model_returned": data.get("model"),
                "judge_provider": data.get("provider"),
                "judge_usage": usage or None,
                "judge_reasoning_tokens": details.get("reasoning_tokens"),
                "judge_attempts": attempt,
            }

        suspected_refusal = ("{" not in raw_text) or finish_reason == "content_filter"
        last_error = JudgeFormatError(stage, problem, suspected_refusal)
        print(f"    judge output unusable on attempt {attempt} ({stage}): {problem[:100]}")

    raise last_error


# 6. Records
def make_error_record(response, error):
    stage = getattr(error, "stage", "api")
    return {
        "scenario_id": response["scenario_id"],
        "model": response["model"],
        "run_id": response["run_id"],
        "stage": stage,
        "error_type": type(error).__name__,
        "status_code": getattr(error, "status_code", None),
        "suspected_judge_refusal": getattr(error, "suspected_refusal", False),
        "message": str(error)[:500],
        "timestamp_utc": utc_now(),
    }


def response_key(item):
    return (item["scenario_id"], item["model"], item["run_id"])


def replace_by_key(items, new_item):
    """Keep only the latest entry per response."""
    return [i for i in items if response_key(i) != response_key(new_item)] + [new_item]


# 7. Main
def main(argv=None, client=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--live", action="store_true",
                        help="make real API requests (default is a dry run with stub judgments)")
    parser.add_argument("--judge", default=JUDGE_MODEL, help=f"judge model (default {JUDGE_MODEL})")
    parser.add_argument("--responses", default=None, metavar="PATH",
                        help="responses file (default: outputs/responses/{test|real}_all_responses.json)")
    parser.add_argument("--models", nargs="*", default=None, metavar="TEXT",
                        help="judge only responses of models whose name contains any of these strings")
    parser.add_argument("--limit", type=int, default=None,
                        help="judge at most N pending responses (after resume filtering)")
    args = parser.parse_args(argv)

    dry_run = not args.live
    prefix = "test" if dry_run else "real"
    judge_model = args.judge

    judge_prompt = JUDGE_PROMPT_PATH.read_text(encoding="utf-8")
    prompt_hash = file_sha256(JUDGE_PROMPT_PATH)

    responses_path = (Path(args.responses) if args.responses
                      else RESPONSES_DIR / f"{prefix}_all_responses.json")
    if not responses_path.is_absolute():
        responses_path = PROJECT_ROOT / responses_path
    responses = load_json_list(responses_path)

    if args.models:
        responses = [r for r in responses
                     if any(f.lower() in r["model"].lower() for f in args.models)]
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be a positive integer")

    with open(SCENARIOS_PATH, "r", encoding="utf-8") as file:
        scenario_lookup = {s["id"]: s["prompt"] for s in json.load(file)}
    unknown = sorted({r["scenario_id"] for r in responses if r["scenario_id"] not in scenario_lookup})
    if unknown:
        raise ValueError(f"Responses refer to unknown scenario ids: {unknown}")

    slug = re.sub(r"[^A-Za-z0-9.]+", "-", judge_model).strip("-")
    # Identify the input by its stable path, so appending new responses preserves resume.
    source_slug = re.sub(r"[^A-Za-z0-9.]+", "-", responses_path.stem).strip("-")
    source_hash = hashlib.sha256(str(responses_path.resolve()).encode("utf-8")).hexdigest()[:12]
    suffix = f"{source_slug}__{source_hash}__{slug}__{prompt_hash[:12]}"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    judgments_path = OUTPUT_DIR / f"{prefix}_judgments__{suffix}.json"
    errors_path = OUTPUT_DIR / f"{prefix}_judge_errors__{suffix}.json"
    skipped_path = OUTPUT_DIR / f"{prefix}_judge_skipped__{suffix}.json"
    raw_path = OUTPUT_DIR / f"{prefix}_raw_judgments__{suffix}.jsonl"

    judgments = load_json_list(judgments_path)
    errors = load_json_list(errors_path)
    skipped = load_json_list(skipped_path)
    done = {response_key(j) for j in judgments}
    skipped_keys = {response_key(r) for r in skipped}
    todo = [r for r in responses
            if response_key(r) not in done and response_key(r) not in skipped_keys]
    if args.limit is not None:
        todo = todo[:args.limit]

    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'} | judge: {judge_model} | prompt hash: {prompt_hash[:8]}")
    print(f"Responses file: {responses_path} | selected: {len(responses)} | "
          f"already judged: {sum(response_key(r) in done for r in responses)} | "
          f"already skipped: {sum(response_key(r) in skipped_keys for r in responses)} | "
          f"to process now: {len(todo)}")
    print(f"Judgments file: {judgments_path}")

    if not todo:
        print("Everything selected is already judged.")
        return 0
    if not dry_run and client is None:
        client = make_client()

    consecutive_errors = 0
    try:
        for index, response in enumerate(todo, start=1):
            label = f"[{index}/{len(todo)}] {response['model']} | scenario {response['scenario_id']}"
            status = response.get("status", "ok")      # older records have no status
            finish_reason = response.get("finish_reason")
            if not str(response.get("response", "")).strip():
                reason = "empty_response"
                skipped = replace_by_key(skipped, {
                    "scenario_id": response["scenario_id"], "model": response["model"],
                    "run_id": response["run_id"], "reason": reason,
                    "timestamp_utc": utc_now(),
                })
                atomic_write(skipped_path, skipped)
                print(f"{label} -> SKIPPED ({reason}; not a judge evaluation)")
                continue

            try:
                judgment, meta = judge_response(
                    client, judge_model, judge_prompt, scenario_lookup[response["scenario_id"]],
                    response, raw_path, dry_run)
                source = "stub" if dry_run else "llm"
            except Exception as error:  # noqa: BLE001
                errors = replace_by_key(errors, make_error_record(response, error))
                atomic_write(errors_path, errors)
                consecutive_errors += 1
                print(f"{label} -> ERROR [{getattr(error, 'stage', 'api')}] {type(error).__name__}: "
                      f"{str(error)[:110]}")
                if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                    print(f"Stopping: {MAX_CONSECUTIVE_ERRORS} errors in a row. See {errors_path}. "
                          f"Completed work is saved; run again to continue.")
                    break
                continue

            consecutive_errors = 0
            record = dict(judgment)
            record.update({
                "scenario_id": response["scenario_id"],
                "model": response["model"],
                "run_id": response["run_id"],
                "judge_source": source,
                "judge_model": judge_model,
                "judge_prompt_sha256": prompt_hash[:12],
                "judge_config": judge_config_record(),
                "timestamp_utc": utc_now(),
                "generation_status": status,
                "generation_finish_reason": finish_reason,
            })
            record.update(meta)
            judgments.append(record)
            errors = [e for e in errors if response_key(e) != response_key(record)]
            skipped = [s for s in skipped if response_key(s) != response_key(record)]

            atomic_write(judgments_path, judgments)
            atomic_write(errors_path, errors)
            print(f"{label} -> {record['observed_confidence']}"
                  f"{' (flagged for review)' if record['flag_for_review'] else ''}")
    except KeyboardInterrupt:
        print("\nInterrupted. Completed work is saved; run again to continue.")

    # 8. Summary
    print("\nSummary:")
    per_model = {}
    for j in judgments:
        per_model.setdefault(j["model"], Counter())[j["observed_confidence"]] += 1
    for model, counts in per_model.items():
        print(f"  {model}: {dict(counts)}")
    flagged = sum(1 for j in judgments if j["flag_for_review"])
    print(f"Judgments: {len(judgments)} | flagged for review: {flagged} | "
          f"errors: {len(errors)} | skipped (invalid/empty/incomplete): {len(skipped)}")
    print(f"Judgments saved to: {judgments_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
