"""Generate a read-only assessment from Support API usage aggregates."""
import json
import re
import sys
from datetime import date, timedelta
from statistics import median

from review import count

LIMITS = {"subscription": "Subscription", "ticket_updates": "Ticket updates",
          "per_ticket": "Per ticket", "inflight_jobs": "Inflight jobs",
          "incremental_exports": "Incremental exports", "cursor_exports": "Cursor exports"}


def interval(row, account):
    if not isinstance(row, dict) or row.get("account") != account or row.get("product") != "Support":
        raise ValueError("Check account and product")
    start, end = (date.fromisoformat(row[k]) for k in ("from", "to"))
    if end < start:
        raise ValueError("Invalid date range")
    return start, end, (end - start).days + 1


def peak(row, key):
    pair = row.get(key)
    if isinstance(pair, list) and len(pair) == 2 and all(map(count, pair)) and pair[1]:
        return pair


def show(row, key):
    if key in LIMITS:
        v = peak(row, key)
        if v:
            return f"{v[0]:,}/{v[1]:,} ({v[0]/v[1]:.1%})"
    elif count(row.get(key)):
        return f"{row[key]:,}"
    return "Unknown"


def series(row, key, length):
    values = row.get(key)
    if isinstance(values, list) and len(values) == length and all(map(count, values)):
        return values


def daily(row, days):
    data = series(row, "daily", days)
    if data and count(row.get("requests")) and sum(data) == row["requests"]:
        return data


def comparison(prev, account, start, days):
    try:
        _, end, n = interval(prev, account)
        return end + timedelta(days=1) == start and n == days
    except (ValueError, KeyError, TypeError):
        return False


def concentration(focus, account, start, end, daily_counts):
    first, last, n = interval(focus, account)
    if not start <= first <= last <= end or n < 2:
        raise ValueError
    totals, updates = focus["hourly"], focus["updates"]
    if not all(isinstance(m, list) and len(m) == n and
               all(isinstance(day, list) and len(day) == 24 and all(map(count, day))
                   for day in m) for m in (totals, updates)):
        raise ValueError
    per_day = list(map(sum, totals))
    offset = (first-start).days
    if not count(focus.get("requests")) or sum(per_day) != focus["requests"]:
        raise ValueError
    if daily_counts and per_day != daily_counts[offset:offset+n]:
        raise ValueError
    if any(u > t for a,b in zip(updates, totals) for u,t in zip(a,b)):
        raise ValueError
    sums = list(map(sum, zip(*updates)))
    if not sum(sums) or sums.count(max(sums)) != 1:
        return None
    h = sums.index(max(sums))
    wins = sum(d[h] > 0 and d[h] == max(d) and d.count(d[h]) == 1 for d in updates)
    if wins <= n / 2:
        return None
    hits = sum(d[h] for d in totals)
    return (f"From {first} through {last}, the hour beginning at {h:02d}:00 UTC had the most "
            f"updates on {wins} of {n} days. That hour accounted for {sums[h]:,} of "
            f"{sum(sums):,} update requests ({sums[h]/sum(sums):.1%}) and {hits:,} of "
            f"{sum(per_day):,} Support requests ({hits/sum(per_day):.1%}).")


def report(account, data):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", account):
        raise ValueError("Use a verified subdomain")
    cur = data["current"]
    start, end, days = interval(cur, account)
    prev = data.get("previous")
    prior = prev if comparison(prev, account, start, days) else None
    notes = []
    summary = []
    totals, errors = cur.get("requests"), cur.get("throttled")
    if count(errors) and count(totals) and errors > totals:
        raise ValueError("429 count exceeds requests. Recheck filters.")
    daily_counts = daily(cur, days)
    observed = [k for k in LIMITS if peak(cur, k)]
    reached = [LIMITS[k] for k in observed if cur[k][0] >= cur[k][1]]
    if count(errors) and errors:
        summary.append(f"The dashboard reported {errors:,} HTTP 429 " + ("response." if errors == 1 else "responses."))
        throttled = series(cur, "daily_429", days)
        if (days > 1 and cur.get("sync") == "current" and daily_counts and throttled
                and sum(throttled) == errors
                and all(n <= total for n, total in zip(throttled, daily_counts))):
            affected = sum(n > 0 for n in throttled)
            summary.append(f"Zendesk returned 429s on {affected} of {days} UTC days.")
        elif days > 1 and "daily_429" in cur:
            notes.append("Daily 429 counts could not be verified. No frequency inferred.")
        summary.append("Check the affected minutes and quota counters before changing capacity.")
    elif reached or (count(cur.get("breach_hours")) and cur["breach_hours"]):
        summary.append("Review the hours at or above a limit before changing capacity.")
    elif errors == 0 and count(errors) and count(totals) and totals and "subscription" in observed:
        used, limit = cur["subscription"]
        if used / limit >= 0.8:
            summary.append("Check how often subscription usage approaches the limit and whether requests are delayed.")
        else:
            summary.append("The reported usage gives no reason to increase subscription capacity.")
    else:
        summary.append("The available figures leave the capacity decision open.")
    if reached:
        summary.append("Reported at or above the limit for " + ", ".join(reached) + ".")
    if count(totals):
        sentence = f"The dashboard reported {totals:,} Support requests"
        if errors == 0 and count(errors):
            sentence += " and no rate-limited responses"
        summary.append(sentence + ".")
    if observed:
        top = max(observed, key=lambda k: cur[k][0]/cur[k][1])
        summary.append(f"The highest reported utilization was for {LIMITS[top].lower()} at {show(cur, top)}.")
    if prior and count(totals) and count(prior.get("requests")) and prior["requests"]:
        diff = totals - prior["requests"]
        direction = "fell" if diff < 0 else "rose"
        change = f"{direction} by {abs(diff):,} requests ({abs(diff)/prior['requests']:.1%})" if diff else "was unchanged"
        summary.append(f"Reported volume {change} compared with the previous {days} days.")
    if cur.get("sync") == "failed":
        summary.append("The last metrics refresh failed. These figures may be incomplete.")
    elif any(r.get("sync") != "current" for r in [cur, prior] if r):
        summary.append("A metrics refresh was unverified. These figures may be incomplete.")
    if not prior:
        notes.append("No matching previous period. No trend inferred.")
    for label, r in (("Current", cur), ("Previous", prior)):
        if not r:
            continue
        notes.append(f"{label} period covers {r['from']} through {r['to']} UTC.")
        timestamp = r.get("last_sync")
        if isinstance(timestamp, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2} UTC", timestamp):
            notes.append(f"Last reported sync was {timestamp}.")
        ds = daily(r, days)
        if ds:
            high = date.fromisoformat(r["from"]) + timedelta(days=ds.index(max(ds)))
            notes.append(f"All {days} daily totals reconcile. Median {median(ds):,.1f} per day. Peak {max(ds):,} on {high}.")
            other = series(r,"daily_other_4xx",days)
            if other and all(x <= y for x,y in zip(other,ds)):
                notes.append(f"Reported 4xx responses excluding 429s totaled {sum(other):,}.")
        elif "daily" in r:
            notes.append("Daily values could not be reconciled. Daily analysis omitted.")
        peaks = r.get("daily_update_peaks")
        if isinstance(peaks, list) and len(peaks) == days:
            missing = sum(not count(x) for x in peaks)
            if missing:
                notes.append(f"Ticket update peaks missing for {missing} day(s).")
            elif peak(r,"ticket_updates") and max(peaks) == r["ticket_updates"][0]:
                when = date.fromisoformat(r["from"]) + timedelta(days=peaks.index(max(peaks)))
                notes.append(f"Ticket update peak recorded on {when}.")
    if "focus" in data:
        try:
            focus = data["focus"]
            if not isinstance(focus, dict) or ("daily" in cur and not daily_counts) or (count(totals) and count(focus.get("requests")) and focus["requests"] > totals):
                raise ValueError
            detail = concentration(focus, account, start, end, daily_counts)
            notes.append(f"Hourly comparison from {focus['from']} through {focus['to']} UTC uses Support requests classified as updates. These counts differ from the ticket update quota metric.")
            if detail:
                summary.append("\n\n" + detail)
                if count(errors) and errors == 0 and not reached and not cur.get("breach_hours"):
                    summary.append("Check scheduled integration runs at that hour. If they overlap and cause delays, stagger their starts and compare peak usage.")
        except (ValueError, TypeError, KeyError):
            notes.append("Hourly scope or counts could not be verified. No timing inference.")
    if count(errors) and count(totals) and totals:
        notes.append(f"HTTP 429 share was {errors/totals:.4%}.")
    table = ["| Measure | Current | Previous |", "|---|---:|---:|"] if prior else ["| Measure | Current |","|---|---:|"]
    fields = {"requests":"Support requests","throttled":"HTTP 429","breach_hours":"Hours in breach",**LIMITS}
    for key,label in fields.items():
        if key in LIMITS and not peak(cur,key) and not peak(prior or {},key) and key not in ("subscription","ticket_updates","per_ticket"):
            continue
        row = f"| {label} | {show(cur,key)} |"
        table.append(row + (f" {show(prior,key)} |" if prior else ""))
    return "\n\n".join([f"# Support API review for {account}", f"{start} through {end} UTC",
                          " ".join(summary).replace(" \n", "\n"), "\n".join(table), "## Internal evidence",
                          "\n".join("- " + s for s in notes)]) + "\n"


if __name__ == "__main__":
    try:
        print(report(sys.argv[1], json.load(sys.stdin)), end="")
    except (IndexError, ValueError, TypeError, KeyError) as error:
        sys.exit(f"Check the subdomain, dates and scoped aggregates. {error}")
