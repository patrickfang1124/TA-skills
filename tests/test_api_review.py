import json
from pathlib import Path
import unittest

import sys

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/api-audit/scripts"
sys.path.insert(0, str(SCRIPTS))
from review import evaluate, RULES, screen

TRIGGERS = json.loads((Path(__file__).parent / "fixtures/api-audit-triggers.json").read_text())
CONTROLS = {
    "01_endpoint_pressure": {"status": 200},
    "02_ticket_pressure": {"pair_saves_10m": 29},
    "03_batchable_users": {"compatible": False},
    "04_search_ceiling": {"full_extract": False},
    "05_repeated_scan": {"reconciliation": True},
    "06_update_conflict": {"update_conflict_errors": 0},
    "07_duplicate_create": {"distinct_tickets": 1},
    "08_search_after_create": {"needs_search": True},
    "09_audit_tail": {"continuous": False},
    "10_bulk_overhead": {"polls": 4},
    "11_empty_polls": {"interval_s": 300},
    "12_sidebar_reads": {"persisted_required": True},
    "13_retry_overlap": {"initial_retry_pending": False},
    "14_unchanged_write": {"required_unchanged": 10},
    "15_job_contention": {"peak_p95_ms": 500},
    "16_early_retry": {"elapsed_ms": 30000},
}


class Review(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(RULES.keys(), TRIGGERS.keys())
        self.assertEqual(RULES.keys(), CONTROLS.keys())

    def test_empty(self):
        self.assertEqual(screen({}), {})

    def test_boundaries(self):
        cases = [
            ("01_endpoint_pressure", {"status": 200}, "no_trigger"),
            ("02_ticket_pressure", {"pair_saves_10m": 0, "account_updates_1m": 300}, "review"),
            ("02_ticket_pressure", {"pair_limit": 0}, "insufficient"),
            ("03_batchable_users", {"fallback_reads": 238}, "no_trigger"),
            ("03_batchable_users", {"users": 241}, "insufficient"),
            ("04_search_ceiling", {"matches": 1000}, "no_trigger"),
            ("04_search_ceiling", {"ordinary_search": False}, "no_trigger"),
            ("05_repeated_scan", {"full_runs": 1}, "no_trigger"),
            ("07_duplicate_create", {"distinct_tickets": 3}, "insufficient"),
            ("08_search_after_create", {"misses": 4}, "insufficient"),
            ("10_bulk_overhead", {"successful": 99}, "insufficient"),
            ("10_bulk_overhead", {"same_effects": False}, "insufficient"),
            ("11_empty_polls", {"empty": 80}, "no_trigger"),
            ("11_empty_polls", {"polls": 0, "empty": 0}, "insufficient"),
            ("14_unchanged_write", {"required_unchanged": 11}, "insufficient"),
            ("15_job_contention", {"quiet_p95_ms": 850}, "no_trigger"),
            ("16_early_retry", {"elapsed_ms": 29999}, "review"),
            ("16_early_retry", {"elapsed_ms": 30001}, "no_trigger"),
            ("16_early_retry", {"same_operation": False}, "insufficient"),
            ("16_early_retry", {"status": 503}, "insufficient"),
            ("16_early_retry", {"elapsed_ms": True}, "insufficient"),
            ("16_early_retry", {"retry_after_s": 0}, "no_trigger")
        ]
        for name, patch, expected in cases:
            with self.subTest(name=name, patch=patch):
                self.assertEqual(evaluate(name, TRIGGERS[name] | patch), expected)


def check_one(name):
    def test_trigger(self):
        self.assertEqual(evaluate(name, TRIGGERS[name]), "review")

    def test_control(self):
        self.assertEqual(evaluate(name, TRIGGERS[name] | CONTROLS[name]), "no_trigger")

    def test_quality(self):
        row = TRIGGERS[name]
        if name == "01_endpoint_pressure":
            self.assertEqual(evaluate(name, {"status": 429, "source":"response"}), "review")
            self.assertEqual(evaluate(name, {"status": 429, "source":"sampled_spans"}), "insufficient")
            self.assertEqual(evaluate(name, {"source":"response"}), "insufficient")
            return
        if name == "02_ticket_pressure":
            self.assertEqual(evaluate(name, row | {"complete": False}), "review")
            self.assertEqual(evaluate(name, row | {"pair_limit": None}), "insufficient")
            self.assertEqual(evaluate(name, row | {"source":"sampled_spans"}), "insufficient")
            return
        for field in row:
            with self.subTest(missing=field):
                self.assertEqual(evaluate(name, {k: v for k, v in row.items() if k != field}), "insufficient")
            with self.subTest(invalid=field):
                self.assertEqual(evaluate(name, row | {field: -1}), "insufficient")
        for patch in ({"source": "sampled_spans"}, {"complete": False}):
            self.assertEqual(evaluate(name, row | patch), "insufficient")

    for test in (test_trigger, test_control, test_quality):
        setattr(Review, test.__name__ + "_" + name, test)


for name in TRIGGERS:
    check_one(name)
