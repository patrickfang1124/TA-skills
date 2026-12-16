# Ledger JSON contract

The validator reads JSON and prints a JSON result; it never edits the input or a time system. Exit 0 means structural checks passed, exit 1 means invalid/unsafe totals, and exit 2 means an unreadable input or CLI error. A valid ledger may still contain review rows. Evidence authenticity, attendance, billability, and live assignment availability require agent verification.

Top-level fields:

- `period`: `start` and `end` inclusive ISO dates, and an IANA `timezone`.
- `coverage`: list of objects with `source`, `status` (`checked`, `partial`, `unavailable`, `not_requested`), and `detail` describing the checked window/gap. Never label a search as complete without checking its pagination and scope.
- `entries`: list of rows below. Extra fields such as destination mapping or review notes may be retained.

Each row:

| Field | Meaning |
| --- | --- |
| `id` | Unique row identifier. |
| `work_id` | Stable identity of the actual activity, shared across duplicate representations. Only one non-excluded row per work_id/local date. |
| `date` | Work date in the period timezone. |
| `customer`, `project`, `description` | Actual engagement and concise work performed; preserve substantive source descriptions. Unknown mapping stays review. |
| `milestone` | Exact milestone name when required. Omit or use null when none applies. If the required milestone is unknown, keep the row in review. |
| `minutes` | Positive number, or null for unquantified work; never NaN/infinity. |
| `duration_basis` | `tracked`, `user_reported`, `estimated`, `unknown`. Unknown requires null minutes. |
| `status` | `ready`, `review`, `already_recorded`, `excluded`. |
| `billability` | `confirmed`, `unresolved`, `nonbillable`. |
| `source_refs` | Nonempty list of source URLs or narrow file/message references supporting the activity. |
| `duration_source_ref` | Source supporting the time quantity, not just existence of the activity. Required for ready/already-recorded. |
| `billability_source_ref` | Current billing or explicit user instruction evidence. Required for ready and counted customer already-recorded rows. |
| `estimate_approval_ref` | Existing user acceptance of an estimated quantity. Required before an estimate can be ready/already-recorded. |
| `start`, `end` | Optional pair of offset-aware ISO timestamps. When supplied, their elapsed minutes must match the row and they must fit its local day; an end exactly at next midnight is allowed. |
| `overlap_review_note` | Required for ready/already-recorded rows without intervals. Explain how the unplaced duration was reconciled against other work and existing entries. This is an explicit manual-verification boundary. |

One activity crossing midnight becomes two rows with the same `work_id` and different dates. Overlapping recorded intervals are flagged even across customers or against already-recorded/review work. Excluded rows do not count or block. For unresolved shared allocations, use review rows and explain the allocation; do not invent disjoint clock intervals.

All ready rows need a customer, project, known duration, confirmed billability, and the evidence references above. `already_recorded` means a matching current destination entry was read back; add `destination_ref` pointing to that evidence. Nonbillable already-recorded rows can represent existing internal/PTO time for overlap checks but are excluded from customer-billable totals. Review rows can retain proposed estimates without acceptance. Excluded rows should explain why in `exclusion_reason`.

After reconciliation, validate again. `totals.ready_grid` groups only ready
minutes by date, customer, project and milestone. Use each group's `row_ids`
to compose its note from the original entries. Already recorded, review and
excluded work never appears in this grid. Invalid ledgers have no totals.

Example of one ready row inside `entries`:

```json
{
  "id": "row-01",
  "work_id": "tracking-event-42",
  "date": "2026-10-02",
  "customer": "Example Customer",
  "project": "Integration review",
  "description": "Reviewed the documented integration flow and sent the customer the outstanding mapping questions.",
  "minutes": 30,
  "duration_basis": "tracked",
  "status": "ready",
  "billability": "confirmed",
  "source_refs": ["calendar:event-42", "gmail:sent-message-19"],
  "duration_source_ref": "calendar:event-42",
  "billability_source_ref": "user:approved-project-scope",
  "start": "2026-10-02T10:00:00-05:00",
  "end": "2026-10-02T10:30:00-05:00"
}
```
