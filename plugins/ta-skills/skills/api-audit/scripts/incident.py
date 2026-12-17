"""Find a reported Support subscription peak and compare two control buckets."""
import json
import sys
from datetime import datetime, timedelta

from review import count

FORMAT = "%Y-%m-%dT%H:%MZ"
UNKNOWN = {"unknown", "other", "(unknown path)", "direct api", "unassigned"}


def parse(stamp, grain):
    t = datetime.strptime(stamp, FORMAT)
    if t.strftime(FORMAT) != stamp or (grain == "hour" and t.minute):
        raise ValueError("Check UTC bucket boundaries")
    return t


def investigate(account, data):
    grain = data["grain"]
    if (not account or data["account"] != account or data["product"] != "Support"
            or grain not in ("minute", "hour")):
        raise ValueError("Check account, product and grain")
    start, end = (parse(data[key], grain) for key in ("start", "end"))
    if end <= start:
        raise ValueError("Check the exclusive end time")
    if data.get("sampled") is True or (grain == "minute" and data.get("sampled") is not False):
        raise ValueError("Use unsampled request totals")
    rpm = data["rpm"]
    observed = {t:n for t,n in rpm.items() if start <= parse(t, grain) < end and count(n)}
    if not observed:
        raise ValueError("No reported RPM in the requested interval")
    peak = max(observed.values())
    peaks = sorted(t for t,n in observed.items() if n == peak)
    result = dict(peak_rpm=peak, peak_buckets=peaks, grain=grain,
                  complete=data.get("complete") is True, status="unresolved")

    def stop(reason):
        return dict(result, reason=reason)

    step = timedelta(minutes=1) if grain == "minute" else timedelta(hours=1)
    if len(observed) != (end-start)//step:
        result["complete"] = False
        return stop("Missing or invalid buckets. Only the observed maximum is known.")
    expected = data.get("expected_peak", peak)
    if not count(expected) or expected != peak:
        return stop("The reported maximum and observed series disagree.")
    if not peak or len(peaks) != 1:
        return stop("No unique positive peak. Investigate tied intervals separately.")
    p = peaks[0]
    controls = data.get("controls", [])
    if not isinstance(controls, list) or len(controls) != 2 or controls[0] == controls[1]:
        return stop("Need two distinct comparable control buckets.")
    a,b = controls
    if not all(count(rpm.get(t)) and rpm[t] < peak for t in controls):
        return stop("Both controls must have lower observed RPM.")
    result["control_rpm"] = {t:rpm[t] for t in controls}
    detail = data.get("breakdown", {})
    dimension = detail.get("dimension")
    product = detail.get("product")
    if (detail.get("account") != account or detail.get("grain") != grain
            or product not in ("Support", "Support + Help Center")
            or dimension not in ("caller", "route", "caller_route")
            or detail.get("source") != "requests" or detail.get("sampled") is True
            or (grain == "minute" and detail.get("sampled") is not False)):
        return stop("Need aligned, unsampled request counts by caller or route.")
    rows = detail.get("counts", {})
    for t in (a,p,b):
        row = rows.get(t)
        if not isinstance(row, dict) or not all(k.strip() and count(n) for k,n in row.items()):
            return stop("Missing, rounded or invalid group counts.")
    result.update(dimension=dimension, breakdown_product=product)
    exact = (grain == "minute" and product == "Support" and result["complete"]
             and detail.get("complete") is True)
    if exact:
        if any(sum(rows[t].values()) != rpm[t] for t in (a,p,b)):
            return stop("Group totals do not reconcile to the same minute RPM.")
    elif grain != "hour":
        return stop("Minute coverage or product scope is unverified.")
    # An exhaustive partition omits zero-count callers. A top-N chart can omit active callers.
    if detail.get("complete") is True:
        labels = set().union(rows[a], rows[p], rows[b])
    else:
        labels = rows[p].keys()
        if any(k not in rows[a] or k not in rows[b] for k in labels if rows[p][k]):
            return stop("A peak group lacks a control count. Verify its baseline before ranking callers.")
    diffs = [{k:rows[p].get(k,0)-rows[t].get(k,0) for k in labels} for t in (a,b)]
    changes = {k:(diffs[0][k]+diffs[1][k])/2 for k in sorted(labels)}
    if exact:
        result.update(changes=changes, increase_rpm=peak-(rpm[a]+rpm[b])/2)
    if not changes:
        return stop("No comparable groups.")
    leader = max(changes, key=changes.get)
    if any(d[leader] <= 0 or any(n >= d[leader] for k,n in d.items() if k != leader) for d in diffs):
        return stop("No single group leads the increase against both controls.")
    if any(k.strip().lower() in UNKNOWN and rows[p].get(k,0) for k in labels):
        return stop("Unassigned traffic in the peak prevents reliable attribution.")
    if not exact:
        return dict(result, status="candidate", candidate=leader,
                    hourly_requests={t:rows[t].get(leader,0) for t in (a,p,b)},
                    reason="Hourly counts are a lead only. Verify the peak minute with Support counts.")
    return dict(result, status="measured", largest_contributor=leader)


def unique_keys(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("Duplicate timestamp or group")
    return values


if __name__ == "__main__":
    try:
        print(json.dumps(investigate(sys.argv[1], json.load(sys.stdin, object_pairs_hook=unique_keys)), indent=2))
    except (IndexError, ValueError, TypeError, KeyError, AttributeError) as error:
        sys.exit(f"Check scoped incident aggregates. {error}")
