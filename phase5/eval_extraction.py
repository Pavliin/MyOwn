"""Measures extraction quality on the synthetic corpus (eval_corpus.py), with
the real model, for two pipelines run on the same mails:

  old  = extraction.py from a git ref (default origin/master): the model's own
         ISO date is trusted as is;
  new  = this tree's extraction.py: the model must quote the date, which is
         then verified and re-read in code (date_evidence.py).

For each mail it records what each pipeline proposed and scores it against the
known answer. Results are appended to a JSONL file as they arrive (a run can
be interrupted and resumed: finished mail/pipeline pairs are skipped).

    cd phase5 && MYOWN_DOMAIN=example.test python3 eval_extraction.py \
        --out /path/results.jsonl [--ref origin/master] [--only id1,id2]

The new pipeline samples at temperature 0 (seed 1); the old one runs as it did
in production, with the model's default sampling, so its numbers carry some
run-to-run noise that the new one does not.
"""

import argparse
import importlib.util
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import eval_corpus as corpus

HERE = Path(__file__).resolve().parent


def load_old(ref: str):
    """extraction.py as of `ref`, loaded under another module name."""
    source = subprocess.run(["git", "show", f"{ref}:phase5/extraction.py"], cwd=HERE, capture_output=True, text=True, check=True).stdout
    spec = importlib.util.spec_from_loader("extraction_old", loader=None)
    module = importlib.util.module_from_spec(spec)
    exec(compile(source, f"{ref}:phase5/extraction.py", "exec"), module.__dict__)
    return module


def french_today() -> str:
    return f"{corpus._FR_DAYS[corpus.TODAY.weekday()]} {corpus.TODAY.day} {corpus._FR_MONTHS[corpus.TODAY.month - 1]} {corpus.TODAY.year}"


def score(case: dict, result: dict) -> dict:
    event = (result.get("event") or {}) if result.get("has_event") else {}
    start = event.get("start_local")
    reminder = (result.get("reminder") or {}) if result.get("has_reminder") else {}
    due = reminder.get("due_local")
    out = {"pred_event": start, "pred_reminder": bool(reminder), "pred_due": due}

    expected_event = case["event"]
    if expected_event:
        out["event"] = "ok" if start == expected_event else ("missed" if not start else "wrong")
    else:
        out["event"] = "ok" if not start else "invented"

    expected_due = case["due"]
    if case["reminder"]:
        if not reminder:
            out["reminder"] = "missed"
        elif expected_due is None:
            out["reminder"] = "ok" if not due else "invented-due"
        else:
            same = bool(due) and (due == expected_due if len(expected_due) > 10 else due[:10] == expected_due)
            out["reminder"] = "ok" if same else ("missing-due" if not due else "wrong-due")
    else:
        out["reminder"] = "ok" if not reminder else "unexpected"
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", default="origin/master")
    ap.add_argument("--only")
    ap.add_argument("--pipelines", default="new,old")
    args = ap.parse_args()

    sys.path.insert(0, str(HERE))
    import extraction as new

    old = load_old(args.ref)
    pipelines = {"new": lambda c: new.extract_from_email(c["sender"], c["subject"], c["body"], current_date=french_today(), mail_date=corpus.SENT_ON),
                 "old": lambda c: old.extract_from_email(c["sender"], c["subject"], c["body"], current_date=french_today())}

    out = Path(args.out)
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            r = json.loads(line)
            done.add((r["id"], r["pipeline"]))
    only = set(args.only.split(",")) if args.only else None

    # `old` uses the real clock for its past-event backstop and the new one too:
    # TODAY is the real date when this corpus was written.
    for case in corpus.CASES:
        if only and case["id"] not in only:
            continue
        for name in args.pipelines.split(","):
            if (case["id"], name) in done:
                continue
            started = time.time()
            try:
                result = pipelines[name](case)
                row = {"id": case["id"], "pipeline": name, "seconds": round(time.time() - started, 1),
                       "known_gap": case["known_gap"], **score(case, result), "date_checks": result.get("date_checks"),
                       "evidence": [(result.get("event") or {}).get("evidence"), (result.get("reminder") or {}).get("evidence")]}
            except Exception as exc:  # keep going: one bad mail must not end a long run
                row = {"id": case["id"], "pipeline": name, "seconds": round(time.time() - started, 1), "error": f"{type(exc).__name__}: {exc}"[:300]}
            with out.open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"[{datetime.now():%H:%M:%S}] {case['id']:<24} {name:<3} {row.get('event', '-'):<9} {row.get('reminder', '-'):<12} {row['seconds']}s", flush=True)


if __name__ == "__main__":
    main()
