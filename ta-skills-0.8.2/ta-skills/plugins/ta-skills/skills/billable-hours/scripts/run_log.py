#!/usr/bin/env python3
"""Run log for the billable-hours flow, so a rerun never repeats an action.

Each Certinia action is keyed by week, project, date, milestone and stage. The
stage is "draft" for saving a draft row and "submit" for submitting it, so the
two are separate actions. Each Slack message is keyed by week and recipient: one
message per person, whatever the number of projects.

    python3 run_log.py start <log.json> --week 2026-11-16
    python3 run_log.py plan <log.json> <plan.json>
    python3 run_log.py mark <log.json> --week 2026-11-16 --kind entry \\
        --project "<project>" --date 2026-11-17 --milestone "<milestone>" \\
        --stage draft --status started
    python3 run_log.py mark <log.json> --week 2026-11-16 --kind message \\
        --recipient "<name>" --status done

plan.json:
    {"week": "2026-11-16",
     "entries": [{"project": "...", "date": "2026-11-17", "milestone": "...", "stage": "draft"},
                 {"project": "...", "date": "2026-11-17", "milestone": "...", "stage": "submit"}],
     "messages": [{"recipient": "..."}]}
Give "milestone" every time, as "none" when a project has only one, so the plan
and the marks agree. "stage" is "submit" when left out.

`start` creates an empty log at the beginning of a run, and leaves an existing
log alone. `plan` prints one line per planned action:
  todo   not in the log: go ahead.
  skip   done: never repeat it.
  hold   started but not confirmed, or blocked, or the log is missing:
         check Certinia or Slack first, and let the TA decide.

Mark an action "started" just before acting and "done" only after reading it
back in Certinia or Slack. Python 3.9 or newer, standard library only.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("started", "done", "blocked")
STAGES = ("draft", "submit")


def norm(value):
    return " ".join(str(value).split()).casefold()


def entry_key(week, project, date, milestone="", stage="submit"):
    if stage not in STAGES:
        raise ValueError("stage must be one of " + ", ".join(STAGES))
    return "entry|{}|{}|{}|{}|{}".format(week, norm(project), date, norm(milestone or ""), stage)


def message_key(week, recipient, project=""):
    # One message per person covers all of their blocked projects, so the project is not part of the key.
    return "message|{}|{}".format(week, norm(recipient))


def load(path, week):
    path = Path(path)
    if not path.exists():
        return None
    log = json.loads(path.read_text(encoding="utf-8"))
    if log.get("week") != week:
        raise ValueError("the log is for week {}, not {}".format(log.get("week"), week))
    return log


def start(path, week):
    log = load(path, week)
    if log is None:
        log = {"week": week, "actions": {}}
        Path(path).write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")
    return log


def mark(path, week, key, status, detail=""):
    if status not in STATUSES:
        raise ValueError("status must be one of " + ", ".join(STATUSES))
    log = load(path, week)
    if log is None:
        # A missing log means earlier actions are unknown. Starting a fresh one here would hide that.
        raise ValueError("no run log at {}; run 'start' first, and check Certinia and Slack "
                         "for anything already done".format(path))
    log["actions"][key] = {"status": status, "detail": detail,
                           "updated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    Path(path).write_text(json.dumps(log, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return log


def plan(log, planned):
    """Return [(decision, key)] for each planned action. log may be None."""
    week = planned["week"]
    keys = [entry_key(week, e["project"], e["date"], e.get("milestone", ""), e.get("stage", "submit"))
            for e in planned.get("entries", [])]
    keys += [message_key(week, m["recipient"]) for m in planned.get("messages", [])]
    decisions = []
    for key in dict.fromkeys(keys):
        if log is None:
            decisions.append(("hold", key))
            continue
        status = log["actions"].get(key, {}).get("status")
        decisions.append(("skip" if status == "done" else "todo" if status is None else "hold", key))
    return decisions


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("start")
    s.add_argument("log")
    s.add_argument("--week", required=True)
    p = sub.add_parser("plan")
    p.add_argument("log")
    p.add_argument("plan")
    m = sub.add_parser("mark")
    m.add_argument("log")
    m.add_argument("--week", required=True)
    m.add_argument("--kind", choices=("entry", "message"), required=True)
    m.add_argument("--project")
    m.add_argument("--date")
    m.add_argument("--milestone", default="")
    m.add_argument("--stage", choices=STAGES, default="submit")
    m.add_argument("--recipient")
    m.add_argument("--status", choices=STATUSES, required=True)
    m.add_argument("--detail", default="")
    args = parser.parse_args(argv)
    try:
        if args.command == "start":
            log = start(args.log, args.week)
            print("Run log ready: {} action(s) already recorded.".format(len(log["actions"])))
        elif args.command == "plan":
            planned = json.loads(Path(args.plan).read_text(encoding="utf-8"))
            log = load(args.log, planned["week"])
            if log is None:
                print("No run log at {}. It was lost or never started, so every action is held: "
                      "check Certinia and Slack for each one before acting.".format(args.log))
            for decision, key in plan(log, planned):
                print(decision.ljust(6), key)
        else:
            if args.kind == "entry" and not (args.date and args.project and args.milestone):
                parser.error('an entry needs --project, --date and --milestone (use "none" when there is only one)')
            if args.kind == "message" and not args.recipient:
                parser.error("a message needs --recipient")
            key = (entry_key(args.week, args.project, args.date, args.milestone, args.stage) if args.kind == "entry"
                   else message_key(args.week, args.recipient))
            mark(args.log, args.week, key, args.status, args.detail)
            print(args.status.ljust(7), key)
    except (OSError, ValueError, KeyError) as error:
        print("Error: {}".format(error))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
