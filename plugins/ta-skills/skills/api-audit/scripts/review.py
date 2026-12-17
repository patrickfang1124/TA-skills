"""Offline screening of scoped, de-identified measurements. No network calls."""
import json
import sys


def lookups(reads, users, compatible, batch_size, fallback_reads):
    if users > reads or bool(users) != bool(reads) or not 1 <= batch_size <= 100:
        return None
    if not compatible or not reads:
        return False
    return (users + batch_size - 1) // batch_size + fallback_reads < reads


def search(matches, distinct, full_extract, ordinary_search):
    if distinct > matches or (ordinary_search and distinct > 1000):
        return None
    return ordinary_search and full_extract and matches > 1000 and distinct < matches


def jobs(single_calls, submissions, polls, retries, expected, successful, same_effects):
    if not submissions or not expected or not single_calls or successful != expected or not same_effects:
        return None
    return submissions + polls + retries >= single_calls


def polling(polls, empty, budget_pct, interval_s, freshness_s):
    if not polls or empty > polls or budget_pct > 100 or not interval_s or not freshness_s:
        return None
    return empty * 100 > budget_pct * polls and interval_s < freshness_s


# Each entry screens one narrow claim. None means the comparison is undefined.
# Field names ending in '?' accept only JSON booleans. Others require counts.
RULES = {
    "01_endpoint_pressure": ("response", "status",
        lambda status: status == 429 if 100 <= status <= 599 else None),
    "02_ticket_pressure": ("quota", "", None),
    "03_batchable_users": ("workflow", "reads users compatible? batch_size fallback_reads", lookups),
    "04_search_ceiling": ("workflow", "matches distinct full_extract? ordinary_search?", search),
    "05_repeated_scan": ("workflow", "full_runs records_read changed change_sync? reconciliation? unchanged_budget",
        lambda runs, reads, changes, sync, recon, budget: runs > 1 and reads - changes > budget and sync and not recon
        if changes <= reads else None),
    "06_update_conflict": ("response", "ticket_update? update_conflict_errors",
        lambda update, errors: update and errors > 0),
    "07_duplicate_create": ("workflow", "attempts distinct_tickets",
        lambda attempts, tickets: attempts > 1 and tickets > 1 if tickets <= attempts else None),
    "08_search_after_create": ("workflow", "returned_id? followup_searches misses needs_search?",
        lambda returned, searches, misses, needs: returned and misses > 0 and not needs
        if misses <= searches else None),
    "09_audit_tail": ("workflow", "list_all_audits? continuous? every_change_required?",
        lambda audits, continuous, history: audits and continuous and history),
    "10_bulk_overhead": ("workflow", "single_calls submissions polls retries expected successful same_effects?", jobs),
    "11_empty_polls": ("workflow", "polls empty budget_pct interval_s freshness_s", polling),
    "12_sidebar_reads": ("workflow", "opens rest_reads same_fields_in_zaf? persisted_required?",
        lambda opens, reads, local, persisted: reads > 0 and local and not persisted if opens else None),
    "13_retry_overlap": ("workflow", "framework_retries app_retries initial_retry_pending?",
        lambda framework, app, pending: framework > 0 and app > 0 and pending),
    "14_unchanged_write": ("workflow", "writes changed_writes required_unchanged",
        lambda writes, changed, required: writes > changed + required
        if changed + required <= writes else None),
    "15_job_contention": ("paired", "overlap_runs peak_p95_ms quiet_p95_ms target_ms",
        lambda runs, peak, quiet, target: runs > 1 and quiet <= target < peak if target else None),
    "16_early_retry": ("workflow", "status same_operation? retry_after_s elapsed_ms",
        lambda status, same, delay, elapsed: elapsed < delay * 1000 if status == 429 and same else None),
}


def count(value):
    return type(value) is int and value >= 0


def quota(row):
    seen = 0
    for used, limit in (("pair_saves_10m", "pair_limit"), ("account_updates_1m", "account_limit")):
        n, cap = row.get(used), row.get(limit)
        if count(n) and count(cap) and cap:
            if n >= cap:
                return "review"
            seen += 1
    return "no_trigger" if seen == 2 and row.get("complete") is True else "insufficient"


def evaluate(name, row):
    source, spec, predicate = RULES[name]
    if not isinstance(row, dict) or row.get("source") != source:
        return "insufficient"
    if name == "02_ticket_pressure":
        return quota(row)
    if name == "01_endpoint_pressure" and type(row.get("status")) is int and row["status"] == 429:
        return "review"
    if row.get("complete") is not True:
        return "insufficient"
    args = []
    for field in spec.split():
        value = row.get(field.rstrip("?"))
        if field.endswith("?"):
            if type(value) is not bool:
                return "insufficient"
        elif type(value) is not int or value < 0:
            return "insufficient"
        args.append(value)
    result = predicate(*args)
    if result is None:
        return "insufficient"
    return "review" if result else "no_trigger"


def screen(rows):
    if not isinstance(rows, dict) or set(rows) - RULES.keys():
        raise ValueError("Expected a mapping keyed by known check names")
    return {name: evaluate(name, row) for name, row in rows.items()}


def throttle_scope(row):
    if evaluate("01_endpoint_pressure", row) != "review":
        return None
    a, e = row.get("account_left"), row.get("endpoint_left")
    if row.get("complete") is not True or not count(a) or not count(e):
        return "HTTP 429 observed. Quota scope is unknown."
    reason = {(True, False): "Account counter exhausted.", (False, True): "Endpoint counter exhausted.",
              (True, True): "Both counters exhausted. Attribution is unresolved.",
              (False, False): "Neither counter explains this response."}
    return "HTTP 429 observed. " + reason[a == 0, e == 0]


if __name__ == "__main__":
    rows = json.load(sys.stdin)
    result = screen(rows)
    scope = throttle_scope(rows.get("01_endpoint_pressure"))
    if scope:
        result["observation"] = scope
    print(json.dumps(result, indent=2))
