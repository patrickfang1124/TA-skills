# Optional workflow checks

Run `python3 -B scripts/review.py` from the skill folder. Pass a JSON object on stdin containing only the selected keys. The examples below are independent synthetic triggers. Never use their numbers as policy. For 05 use a workflow-specific unchanged-record budget across the evaluated runs. For 11 use the agreed empty-cycle percentage and freshness requirement. For 15 use the actual latency objective. Skip those checks without a budget or target.

A known 429 is an observation even with missing counters. A measured quota hit survives a missing sibling panel. Other screens require complete evidence.

Use a separate run for each scoped observation. The caller must verify account, product, workflow, UTC range, environment, completeness and units before setting `complete` to true. For matched comparisons, verify both intervals and comparable workload. The program trusts those declarations. Supply only aggregate counts, durations, flags and budgets. Omit unknown checks or fields. Do not copy fixture defaults into an account review.

- `review` means the specific signal appeared. Investigate before recommending a change.
- `no_trigger` means the narrow predicate was false. An observed 429 always gets a separate scope assessment.
- `insufficient` means the check cannot support a conclusion. A sampled route count alone cannot establish any of these findings.

For check 16, use a client measurement from receipt of one 429 to dispatch of the next attempt for the same operation. Use the integer `Retry-After` delay in seconds and elapsed time in whole milliseconds. Exclude unrelated workers and coarse or uncertain timestamps. Omit the check when there was no retry. Check 01 covers the original response independently.

| # | Minimum evidence and unit | Trigger in the example | Single change that clears this trigger |
|---|---|---|---|
| 1 | Same response, HTTP status and remaining counters | 429, including when both counters are empty | HTTP 200 |
| 2 | Dashboard quota peaks and limits for one window | Same user and ticket hit the ten-minute limit | One fewer save, both under limit |
| 3 | Compatible user reads within one batch window | Fewer modeled calls after fallback reads | Incompatible permissions or timing |
| 4 | Exact matches and distinct results for one ordinary Search query | Full extract needs 1,001 results | Caller only needs the top results |
| 5 | Completed runs, records read and changed | Repeated full scans above the workflow’s unchanged-record budget | Deliberate reconciliation |
| 6 | Ticket operation and classified error type | Update conflict | Same operation without a classified conflict |
| 7 | Counts for one upstream operation intended to create one ticket | Two attempts created two tickets | Both attempts resolve to one ticket |
| 8 | Searches for the just-created record | Miss after receiving the ID | Search itself is required |
| 9 | Endpoint and synchronization design | Continuous audit tail expecting every change | One-time history review |
| 10 | Equivalent completed work, disjoint submissions, polls and retries | Bulk takes at least as many calls | Four polls bring cost below baseline |
| 11 | Completed cycles, chosen empty-poll budget and freshness target | Excess empty cycles with scheduling headroom | Poll interval already equals the freshness target |
| 12 | App reads tied to opens, field equivalence and state requirement | Required fields available locally | Persisted values required |
| 13 | One logical request with retry timing from both layers | App retries while framework retry pending | Framework finished first |
| 14 | Disjoint changed writes and required unchanged writes | One unchanged write remains unexplained | Required side effect accounts for it |
| 15 | Matched intervals, overlapping jobs and interactive latency | Recurrent overlap and p95 exceeds target only at peak | Peak meets target |
| 16 | Matched 429 and retry, with the original delay | Retry after 10,000 ms with a 30 s minimum | Retry at 30,000 ms |


```json
{
  "01_endpoint_pressure": {"source":"response","complete":true,"status":429,"account_left":40,"endpoint_left":0},
  "02_ticket_pressure": {"source":"quota","complete":true,"pair_saves_10m":30,"pair_limit":30,"account_updates_1m":150,"account_limit":300},
  "03_batchable_users": {"source":"workflow","complete":true,"reads":240,"users":180,"compatible":true,"batch_size":100,"fallback_reads":0},
  "04_search_ceiling": {"source":"workflow","complete":true,"matches":1001,"distinct":1000,"full_extract":true,"ordinary_search":true},
  "05_repeated_scan": {"source":"workflow","complete":true,"unchanged_budget":100,"full_runs":3,"records_read":9000,"changed":30,"change_sync":true,"reconciliation":false},
  "06_update_conflict": {"source":"response","complete":true,"ticket_update":true,"update_conflict_errors":1},
  "07_duplicate_create": {"source":"workflow","complete":true,"attempts":2,"distinct_tickets":2},
  "08_search_after_create": {"source":"workflow","complete":true,"returned_id":true,"followup_searches":3,"misses":2,"needs_search":false},
  "09_audit_tail": {"source":"workflow","complete":true,"list_all_audits":true,"continuous":true,"every_change_required":true},
  "10_bulk_overhead": {"source":"workflow","complete":true,"single_calls":100,"submissions":1,"polls":99,"retries":1,"expected":100,"successful":100,"same_effects":true},
  "11_empty_polls": {"source":"workflow","complete":true,"polls":100,"empty":81,"budget_pct":80,"interval_s":60,"freshness_s":300},
  "12_sidebar_reads": {"source":"workflow","complete":true,"opens":30,"rest_reads":30,"same_fields_in_zaf":true,"persisted_required":false},
  "13_retry_overlap": {"source":"workflow","complete":true,"framework_retries":1,"app_retries":1,"initial_retry_pending":true},
  "14_unchanged_write": {"source":"workflow","complete":true,"writes":30,"changed_writes":20,"required_unchanged":9},
  "15_job_contention": {"source":"paired","complete":true,"overlap_runs":3,"peak_p95_ms":800,"quiet_p95_ms":230,"target_ms":500},
  "16_early_retry": {"source":"workflow","complete":true,"status":429,"same_operation":true,"retry_after_s":30,"elapsed_ms":10000}
}
```
