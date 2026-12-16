"""Check the billable work ledger validator against its documented contract.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/billable-hours"
sys.path.insert(0, str(SKILL / "scripts"))
import validate_ledger  # noqa: E402

# The example row published in the skill's own reference file.
DOC = (SKILL / "references/ledger-format.md").read_text(encoding="utf-8")
EXAMPLE_ROW = json.loads(re.search(r"```json\n(.*?)\n```", DOC, re.S).group(1))


def ledger(*rows):
    return {
        "period": {"start": "2026-10-01", "end": "2026-10-07", "timezone": "America/Chicago"},
        "coverage": [{"source": "calendar", "status": "checked", "detail": "All events 1 to 7 October."}],
        "entries": list(rows),
    }


class LedgerValidator(unittest.TestCase):
    def test_daily_grid_tracks_only_remaining_work_after_reconciliation(self):
        def part(n, **changes):
            return dict(EXAMPLE_ROW, id=str(n), work_id=f"activity-{n}", start=None, end=None,
                        overlap_review_note="Compared with the calendar.", **changes)

        rows = [part(1), part(2, minutes=15), part(3, project="Second project"),
                part(4, status="review", duration_basis="estimated"),
                part(5, date="2026-10-03"), part(6, milestone="Build")]
        before = validate_ledger.validate(ledger(*rows))["totals"]
        self.assertEqual(before["ready_minutes"], 135)
        rows[0].update(status="already_recorded", destination_ref="timecard:first")
        after = validate_ledger.validate(ledger(*rows))["totals"]
        by_day = after["ready_grid"]
        self.assertEqual(sum(r["minutes"] for r in by_day), after["ready_minutes"])
        self.assertEqual(after["ready_minutes"], 105)
        self.assertEqual(after["already_recorded_billable_minutes"], 30)
        self.assertEqual({tuple(r["row_ids"]) for r in by_day}, {("2",), ("3",), ("5",), ("6",)})
        self.assertIn(["1", "2"], [r["row_ids"] for r in before["ready_grid"]])
        self.assertEqual(by_day[-1]["date"], "2026-10-03")

    def test_documented_example_row_is_valid_and_counted(self):
        result = validate_ledger.validate(ledger(EXAMPLE_ROW))
        self.assertTrue(result["valid"], result["errors"])
        self.assertIn("30", json.dumps(result["totals"]))

    def test_same_work_counted_twice_is_rejected(self):
        duplicate = copy.deepcopy(EXAMPLE_ROW)
        duplicate["id"] = "row-02"
        result = validate_ledger.validate(ledger(EXAMPLE_ROW, duplicate))
        self.assertFalse(result["valid"])

    def test_ready_row_without_billing_evidence_is_rejected(self):
        row = copy.deepcopy(EXAMPLE_ROW)
        del row["billability_source_ref"]
        result = validate_ledger.validate(ledger(row))
        self.assertFalse(result["valid"])

    def test_estimate_counts_only_after_the_ta_accepts_it(self):
        row = copy.deepcopy(EXAMPLE_ROW)
        row.update(duration_basis="estimated", duration_source_ref="reasoning:review-took-half-an-hour")
        self.assertFalse(validate_ledger.validate(ledger(row))["valid"])
        row["estimate_approval_ref"] = "chat:ta-approved-grid"
        result = validate_ledger.validate(ledger(row))
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["totals"]["ready_accepted_estimate_minutes"], 30)

    def test_proposed_estimate_stays_out_of_the_ready_total(self):
        row = copy.deepcopy(EXAMPLE_ROW)
        row.update(duration_basis="estimated", status="review")
        result = validate_ledger.validate(ledger(row))
        self.assertTrue(result["valid"], result["errors"])
        self.assertEqual(result["totals"]["ready_minutes"], 0)
        self.assertEqual(result["totals"]["review_estimate_minutes"], 30)

    def test_overlapping_work_for_two_customers_is_rejected(self):
        other = copy.deepcopy(EXAMPLE_ROW)
        other.update(id="row-02", work_id="tracking-event-43", customer="Other Customer",
                     start="2026-10-02T10:15:00-05:00", end="2026-10-02T10:45:00-05:00")
        self.assertFalse(validate_ledger.validate(ledger(EXAMPLE_ROW, other))["valid"])

    def test_ledger_without_source_coverage_is_rejected(self):
        data = ledger(EXAMPLE_ROW)
        data["coverage"] = []
        self.assertFalse(validate_ledger.validate(data)["valid"])


if __name__ == "__main__":
    unittest.main()
