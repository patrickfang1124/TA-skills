"""Check the ledger validator's warnings for time that deserves a second look.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import copy
import unittest

from test_ledger_validator import EXAMPLE_ROW, ledger, validate_ledger


def row(ident, **changes):
    made = copy.deepcopy(EXAMPLE_ROW)
    made.update(id=ident, work_id="work-" + ident, **changes)
    return made


class LedgerGuards(unittest.TestCase):
    def test_counted_time_inside_excluded_time_is_flagged(self):
        leave = row("leave", status="excluded")
        result = validate_ledger.validate(ledger(EXAMPLE_ROW, leave))
        self.assertTrue(result["valid"], result["errors"])
        self.assertTrue(any("excluded interval" in warning for warning in result["warnings"]), result["warnings"])

    def test_more_than_twelve_counted_hours_in_a_day_is_flagged(self):
        long_rows = []
        for number in range(2):
            made = row(f"long-{number}", minutes=480, overlap_review_note="Checked against the calendar.")
            made.pop("start", None)
            made.pop("end", None)
            long_rows.append(made)
        result = validate_ledger.validate(ledger(*long_rows))
        self.assertTrue(any("12 counted hours" in warning for warning in result["warnings"]), (result["errors"], result["warnings"]))

    def test_a_lowercase_z_timestamp_is_accepted(self):
        made = copy.deepcopy(EXAMPLE_ROW)
        if isinstance(made.get("start"), str) and isinstance(made.get("end"), str):
            start, end = validate_ledger.instant(made["start"]), validate_ledger.instant(made["end"])
            made["start"] = start.strftime("%Y-%m-%dT%H:%M:%Sz")
            made["end"] = end.strftime("%Y-%m-%dT%H:%M:%Sz")
        self.assertTrue(validate_ledger.validate(ledger(made))["valid"])


    def test_fractional_seconds_parse_on_every_supported_python(self):
        for value in ("2026-10-02T10:00:00.5Z", "2026-10-02T10:00:00.123456789+02:00", "2026-10-02T10:00:00Z"):
            self.assertIsNotNone(validate_ledger.instant(value).tzinfo, value)


if __name__ == "__main__":
    unittest.main()
