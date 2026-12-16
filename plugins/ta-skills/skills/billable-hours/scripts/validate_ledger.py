#!/usr/bin/env python3
"""Check a work ledger without changing files or time entries."""
import argparse
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
import json
import math
import re
from pathlib import Path
from zoneinfo import ZoneInfo


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def instant(value):
    text = value.replace("Z", "+00:00").replace("z", "+00:00")
    # Python 3.9 and 3.10 accept only 3 or 6 digits of fractional seconds.
    fraction = re.search(r"\.(\d+)(?=[+-]|$)", text)
    if fraction:
        text = text[:fraction.start(1)] + (fraction.group(1) + "000000")[:6] + text[fraction.end(1):]
    stamp = datetime.fromisoformat(text)
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("timestamp requires an explicit offset")
    return stamp.astimezone(timezone.utc)


def validate(data):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return {"valid": False, "errors": ["Ledger must be an object."], "warnings": [], "totals": None}
    try:
        period = data["period"]
        first, last = date.fromisoformat(period["start"]), date.fromisoformat(period["end"])
        zone = ZoneInfo(period["timezone"])
        if first > last:
            raise ValueError("period is reversed")
    except (KeyError, TypeError, ValueError) as error:
        return {"valid": False, "errors": ["Invalid period: " + str(error)], "warnings": [], "totals": None}
    coverage = data.get("coverage")
    if not isinstance(coverage, list) or not coverage:
        errors.append("coverage must describe the sources checked and any gaps.")
    else:
        for item in coverage:
            if not isinstance(item, dict) or not nonempty(item.get("source")) or not isinstance(item.get("status"), str) or item["status"] not in {"checked", "partial", "unavailable", "not_requested"} or not nonempty(item.get("detail")):
                errors.append("Each coverage item needs a source, supported status, and detail.")
            elif item["status"] != "checked":
                warnings.append("Coverage " + item["status"] + ": " + item["source"] + ". " + item["detail"])
    entries = data.get("entries")
    if not isinstance(entries, list):
        return {"valid": False, "errors": errors + ["entries must be a list."], "warnings": warnings, "totals": None}
    ids, work_dates, intervals, excluded = set(), set(), [], []
    daily = defaultdict(float)
    totals = {"ready_minutes": 0, "ready_tracked_or_reported_minutes": 0, "ready_accepted_estimate_minutes": 0, "already_recorded_billable_minutes": 0, "review_estimate_minutes": 0, "unquantified_rows": 0, "review_rows": 0, "excluded_rows": 0}
    by_customer = defaultdict(float)
    grid = {}
    for index, row in enumerate(entries):
        if not isinstance(row, dict):
            errors.append("Row " + str(index + 1) + " must be an object.")
            continue
        label = row.get("id") if nonempty(row.get("id")) else "row " + str(index + 1)
        def fail(message):
            errors.append(str(label) + ": " + message)
        if not nonempty(row.get("id")):
            fail("id is required")
        elif row["id"] in ids:
            fail("duplicate id")
        else:
            ids.add(row["id"])
        if not nonempty(row.get("work_id")):
            fail("work_id is required")
        status, basis = row.get("status"), row.get("duration_basis")
        billing = row.get("billability")
        if not all(isinstance(value, (str, type(None))) for value in (status, basis, billing)):
            fail("status, duration_basis, and billability must be strings")
            continue
        if not isinstance(status, str) or status not in {"ready", "review", "already_recorded", "excluded"}:
            fail("unsupported status")
        if not isinstance(basis, str) or basis not in {"tracked", "user_reported", "estimated", "unknown"}:
            fail("unsupported duration_basis")
        if not isinstance(billing, str) or billing not in {"confirmed", "unresolved", "nonbillable"}:
            fail("unsupported billability")
        if not nonempty(row.get("description")):
            fail("description is required")
        refs = row.get("source_refs")
        if not isinstance(refs, list) or not refs or not all(nonempty(ref) for ref in refs):
            fail("source_refs must contain activity evidence")
        minutes = row.get("minutes")
        has_minutes = isinstance(minutes, (int, float)) and not isinstance(minutes, bool) and math.isfinite(minutes) and minutes > 0
        if minutes is not None and not has_minutes:
            fail("minutes must be a positive finite number or null")
        if basis == "unknown" and minutes is not None:
            fail("unknown duration must have null minutes")
        if basis != "unknown" and not has_minutes:
            fail("known/estimated duration requires minutes")
        try:
            day = date.fromisoformat(row["date"])
            if not first <= day <= last:
                fail("work date is outside the requested period")
        except (ValueError, TypeError, KeyError):
            fail("valid local work date is required")
            continue
        if status != "excluded" and nonempty(row.get("work_id")):
            key = (row["work_id"], day)
            if key in work_dates:
                fail("duplicate work_id on the same local date; merge representations of one activity")
            work_dates.add(key)
        counted = status in {"ready", "already_recorded"}
        if status == "ready":
            if billing != "confirmed":
                fail("ready work requires confirmed billability")
            if not nonempty(row.get("customer")) or not nonempty(row.get("project")):
                fail("ready work requires a customer and project")
            if row.get("milestone") is not None and not nonempty(row["milestone"]):
                fail("milestone must be a name or null")
        if counted:
            if not has_minutes or basis == "unknown":
                fail("ready/already-recorded work requires a known duration")
            if not nonempty(row.get("duration_source_ref")):
                fail("duration_source_ref is required for counted time")
            if billing == "confirmed" and not nonempty(row.get("billability_source_ref")):
                fail("billability_source_ref is required for counted billable time")
            if basis == "estimated" and not nonempty(row.get("estimate_approval_ref")):
                fail("an estimate needs user acceptance before it can be counted")
        if status == "already_recorded" and not nonempty(row.get("destination_ref")):
            fail("already_recorded requires current destination evidence")
        start, end = row.get("start"), row.get("end")
        day_start = datetime.combine(day, time.min, zone).astimezone(timezone.utc)
        day_end = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(timezone.utc)
        if start is not None or end is not None:
            try:
                a, b = instant(start), instant(end)
                if not day_start <= a < b <= day_end:
                    fail("interval must be positive and fit its local date; split cross-midnight work")
                elapsed = (b - a).total_seconds() / 60
                if not has_minutes or abs(elapsed - minutes) > 0.001:
                    fail("minutes do not match elapsed interval")
                if status != "excluded":
                    intervals.append((a, b, str(label), status))
                else:
                    excluded.append((a, b, str(label)))
            except (TypeError, ValueError, AttributeError):
                fail("start/end must be a pair of offset-aware ISO timestamps")
        elif counted:
            if not nonempty(row.get("overlap_review_note")):
                fail("unplaced duration needs an overlap_review_note")
            warnings.append(str(label) + ": no clock interval; manual overlap reconciliation requires source review.")
        if status in {"ready", "already_recorded"} and has_minutes:
            daily[day] += minutes
        if status == "ready" and has_minutes:
            totals["ready_minutes"] += minutes
            key = "ready_accepted_estimate_minutes" if basis == "estimated" else "ready_tracked_or_reported_minutes"
            totals[key] += minutes
            customer, project = str(row.get("customer", "")), str(row.get("project", ""))
            by_customer[customer] += minutes
            milestone = str(row.get("milestone") or "")
            group = grid.setdefault((day, customer, project, milestone), {
                "date": day.isoformat(), "customer": customer, "project": project,
                "milestone": milestone or None, "minutes": 0, "row_ids": []})
            group["minutes"] += minutes
            group["row_ids"].append(row.get("id"))
        elif status == "already_recorded" and billing == "confirmed" and has_minutes:
            totals["already_recorded_billable_minutes"] += minutes
        elif status == "review":
            totals["review_rows"] += 1
            if basis == "estimated" and has_minutes:
                totals["review_estimate_minutes"] += minutes
        elif status == "excluded":
            totals["excluded_rows"] += 1
        if status != "excluded" and basis == "unknown":
            totals["unquantified_rows"] += 1
    intervals.sort()
    for a, b, label, status in intervals:
        if status in {"ready", "already_recorded"}:
            for c, d, other in excluded:
                if a < d and c < b:
                    warnings.append("Counted time overlaps an excluded interval: " + label + " / " + other
                                    + "; confirm the work did not fall in excluded time such as leave.")
    for i, (a, b, label, status) in enumerate(intervals):
        for c, d, other, other_status in intervals[i + 1:]:
            if c >= b:
                break
            message = "Overlapping work intervals: " + label + " / " + other
            if status == "review" and other_status == "review":
                warnings.append(message + "; both remain under review.")
            else:
                errors.append(message)
    for day, minutes in daily.items():
        day_start = datetime.combine(day, time.min, zone).astimezone(timezone.utc)
        day_end = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(timezone.utc)
        if minutes > (day_end - day_start).total_seconds() / 60 + 0.001:
            errors.append(str(day) + ": counted minutes exceed the length of the local day")
        elif minutes > 12 * 60:
            warnings.append(str(day) + ": more than 12 counted hours in one day; check for double counting.")
    totals["ready_by_customer_minutes"] = dict(by_customer)
    totals["ready_grid"] = [grid[key] for key in sorted(grid)]
    return {"valid": not errors, "errors": errors, "warnings": warnings, "totals": None if errors else totals, "boundary": "Structural and interval checks only; verify evidence, attendance, billing authorization, and live destination separately."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        result = validate(json.loads(args.ledger.read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["valid"] else 1)


if __name__ == "__main__":
    main()
