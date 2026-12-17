# Which caller drove the peak?

Start from the account and incident time with zone, or find the highest reported subscription RPM in the requested period. For an unspecified period use the default current window in SKILL.md. The agent collects aggregates. Never ask the user to prepare script inputs.

## Find the right minute or hour

1. Follow [collection](collection.md) for dashboard scope and freshness. Use Subscription for an RPM question. Read the maximum in each daily tooltip, then the hourly maxima for each tied day. Reconcile to the scorecard. Never select by daily volume, ticket update peak, or a recurring schedule. A maximum alone does not establish an incident.
2. Keep the requested UTC window exact. Check the date range and grain on each chart after it loads. If the dashboard widens the interval, exclude extra buckets or report that the requested resolution is unavailable. An hourly maximum locates a minute somewhere in that hour. Never divide hourly volume by 60 or add separate callers' maximum rates.
3. Compare with two similar buckets outside the burst, ordinarily one before and one after. For a long burst use comparable quiet periods with similar business activity. Record the choice. If either is contaminated or missing, keep the observed peak and withhold attribution. For tied peaks retain each time and run each separately with its own controls.
4. Check Support request type, 429s and affected quotas in the same interval. Separately compare Top drivers by App and Endpoint at all three times. This chart combines Support and Help Center. Preserve no data, unknown paths and rounding. An app with a visible rise is a lead only. Do not assign requests to a person from a shared app label.
5. Where authorized, look for aggregate counts in approved Grafana or scrubbed Datadog views. Fix account, region, environment, Support API traffic, request definition and UTC minute boundaries. Count requests once, including retries as separate attempts. Group by stable app/integration label, then normalized method and route. Use a joint grouping to connect the two. A separate ranking for each cannot establish that connection. A sampled or retention-filtered span view can suggest where to check, never supply counts. Do not inspect payloads, raw logs or credentials.

## Compare changes

Run `python3 -B scripts/incident.py SUBDOMAIN` with JSON on stdin. The script works offline. This synthetic example has a steady, high-volume caller and a smaller caller driving the increase.

```json
{
  "account":"demo","product":"Support","grain":"minute","complete":true,"sampled":false,
  "start":"2026-10-01T10:00Z","end":"2026-10-01T10:03Z","expected_peak":211,
  "rpm":{"2026-10-01T10:00Z":125,"2026-10-01T10:01Z":211,"2026-10-01T10:02Z":125},
  "controls":["2026-10-01T10:00Z","2026-10-01T10:02Z"],
  "breakdown":{
    "account":"demo","product":"Support","grain":"minute","dimension":"caller",
    "source":"requests","complete":true,"sampled":false,
    "counts":{
      "2026-10-01T10:00Z":{"A":120,"B":5},
      "2026-10-01T10:01Z":{"A":121,"B":90},
      "2026-10-01T10:02Z":{"A":120,"B":5}
    }
  }
}
```

- Supply bucket starts from start inclusive to end exclusive. Include any external control times in rpm. Use null for gaps. Supply expected_peak when independently available for the same metric and window. For a focused replay of a larger maximum, verify the wider series separately. Omit breakdown if unavailable.
- Use grain `minute` for unsampled counts on the same boundaries as the RPM counter. Set both complete flags only after verifying coverage, filters, units and a mutually exclusive, exhaustive partition for all three times. Do not mark a top-N list complete. Use `caller`, `route` or `caller_route` as dimension. Use safe labels and map ambiguous identities, catchalls and unresolved joint keys to `unknown`.
- For dashboard evidence use grain `hour` throughout. Supply hourly subscription maxima in rpm and separate hourly request counts in breakdown. Use product `Support + Help Center` for Top drivers, complete false for partial coverage and sampled null when sampling is unknown. Record every visible peak group, including new or unknown callers. With a partial chart, omit missing control counts and leave attribution unresolved. Only an exhaustive breakdown where omitted keys mean zero can set breakdown.complete to true. Use only visible integer counts. Keep rounded values and sampled evidence outside the script.
- The script trusts source declarations. It checks interval coverage, control timestamps and group totals for minute attribution. Each change is the peak count minus the average of both controls. Retain decreases. A caller must lead the positive increase against each control independently. Here B adds 85 of the 86 extra RPM while A still has more requests in the peak minute.

## Give the shortest supported answer

- **Measured** identifies the largest measured contributor for the supplied dimension. Include the peak, controls and signed change. Report all material contributors. A route alone leaves the caller open. A contributing caller alone does not prove which job ran or why.
- **Candidate** identifies a rise among comparable visible hourly groups. State product scope, missing coverage and exact resolution. Never convert this into the app's share of subscription RPM.
- **Unresolved** preserves gaps, ambiguity or conflicting evidence. Say which fact would distinguish alternatives. If a valid peak is known but the input cannot be built, report the observation directly.

Test competing explanations such as a scheduled batch, retries, several concurrent integrations or ordinary workload growth against matching aggregate run times, attempts, statuses and business volume. Check whether the same behavior is absent in the controls. Attribute a specific job only with corroboration. Give the single next check that would most improve confidence and keep internal links separate. Never recommend changing an integration solely because of a peak.
