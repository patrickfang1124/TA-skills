import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/api-audit/scripts"
sys.path.insert(0, str(SCRIPTS))
from incident import investigate

A, P, B = [f"2026-10-01T10:0{i}Z" for i in range(3)]


def example():
    return dict(account="demo", product="Support", grain="minute", complete=True, sampled=False,
                start=A, end="2026-10-01T10:03Z", controls=[A, B],
                rpm={A:125, P:211, B:125}, expected_peak=211,
                breakdown=dict(account="demo", product="Support", grain="minute",
                               dimension="caller", source="requests", complete=True, sampled=False,
                               counts={A:{"A":120,"B":5}, P:{"A":121,"B":90}, B:{"A":120,"B":5}}))


class Incident(unittest.TestCase):
    def setUp(self):
        self.data = example()
        self.detail = self.data["breakdown"]
        self.rows = self.detail["counts"]

    def result(self):
        return investigate("demo", self.data)

    def test_one_off_smaller_caller(self):
        r = self.result()
        self.assertEqual(r["peak_buckets"], [P])
        self.assertEqual(r["largest_contributor"], "B")
        self.assertEqual(r["changes"], {"A":1, "B":85})
        self.assertEqual(r["increase_rpm"], 86)
        self.rows[P] = {"A":206,"B":5}
        self.assertEqual(self.result()["largest_contributor"], "A")

    def test_controls_outside_exact_window(self):
        self.data.update(start=P, end=B)
        self.assertEqual(self.result()["largest_contributor"], "B")

    def test_route_is_separate(self):
        self.detail["dimension"] = "route"
        r = self.result()
        self.assertEqual(r["dimension"], "route")
        self.assertNotIn("caller", r)

    def test_tied_peak(self):
        self.data["rpm"][A] = 211
        self.assertEqual(self.result()["peak_buckets"], [A,P])
        self.assertNotIn("largest_contributor", self.result())

    def test_tied_or_unstable_contributors(self):
        for row in ({"A":163,"B":48}, {"A":165,"B":46}):
            self.rows[P] = row
            if row["A"] == 165:
                self.rows[B] = {"A":125,"B":0}
            self.assertNotIn("largest_contributor", self.result())

    def test_declines_are_preserved(self):
        self.rows[P] = {"A":100,"B":111}
        self.assertEqual(self.result()["changes"], {"A":-20,"B":106})

    def test_unknown(self):
        self.rows[P] = {"A":121,"B":5,"unknown":85}
        self.assertNotIn("largest_contributor", self.result())

    def test_unreconciled(self):
        for row in ({"A":120,"B":90}, {"A":212}, {"A":-1,"B":212}, {"A":True,"B":210}):
            self.rows[P] = row
            self.assertNotIn("largest_contributor", self.result())

    def test_bad_evidence(self):
        for patch in (dict(account="other"), dict(product="Support + Help Center"), dict(grain="hour"),
                      dict(source="spans"), dict(sampled=True), dict(complete=False), dict(dimension="user"),
                      dict(sampled=None), dict(counts={P:self.rows[P]})):
            self.data["breakdown"] = self.detail | patch
            self.assertNotIn("largest_contributor", self.result())

    def test_missing_data_or_unverified_peak(self):
        for patch in (dict(controls=[A]),dict(controls=[A,A]),dict(controls=[A,P]),dict(expected_peak=212),
                      dict(complete=False),dict(rpm={P:211, B:125}),dict(rpm={P:211,A:None,B:125})):
            self.assertNotIn("largest_contributor", investigate("demo", example() | patch))

    def test_scope_and_time(self):
        for patch in (dict(account="other"),dict(product="Help Center"),dict(start=A[:-1]),dict(end=A)):
            with self.assertRaises(ValueError):
                investigate("demo", example() | patch)

    def test_hourly_candidate_only(self):
        a,p,b,end = [f"2026-10-01T{h:02d}:00Z" for h in range(7,11)]
        self.data.update(start=a, end=end, grain="hour", complete=False,
                         controls=[a,b], rpm={a:1,p:211,b:9})
        self.detail.update(product="Support + Help Center", grain="hour", complete=False,
                           counts={a:{"X":15}, p:{"X":600}, b:{"X":40}})
        r = self.result()
        self.assertEqual(r["candidate"], "X")
        self.assertNotIn("largest_contributor", r)
        self.assertNotIn("increase_rpm", r)
        for patch in (dict(sampled=True), dict(account="other"), dict(counts={p:{"X":600}}),
                      dict(counts={a:{"X":15}, p:{"X":11}, b:{"X":40}})):
            self.data["breakdown"] = self.detail | patch
            self.assertNotIn("candidate", self.result())

    def test_peak_only_caller(self):
        a,p,b,end = [f"2026-10-01T{h:02d}:00Z" for h in range(7,11)]
        self.data.update(start=a, end=end, grain="hour", expected_peak=100,
                         controls=[a,b], rpm={a:5,p:100,b:5})
        self.detail.update(grain="hour",
                           counts={a:{"steady":10}, p:{"steady":11,"new":500}, b:{"steady":10}})
        result = self.result()
        self.assertEqual(result["candidate"], "new")
        self.assertEqual(result["hourly_requests"], {a:0, p:500, b:0})
        self.detail["complete"] = False
        self.assertEqual(self.result()["status"], "unresolved")
        for t in (a,b):
            self.detail["counts"][t]["new"] = 0
        self.assertEqual(self.result()["candidate"], "new")

    def test_peak_only_unassigned(self):
        a,p,b,end = [f"2026-10-01T{h:02d}:00Z" for h in range(7,11)]
        self.data.update(start=a, end=end, grain="hour", expected_peak=100,
                         controls=[a,b], rpm={a:5,p:100,b:5})
        self.detail.update(grain="hour", complete=False,
                           counts={a:{"steady":10}, p:{"steady":11,"unknown":500}, b:{"steady":10}})
        self.assertEqual(self.result()["status"], "unresolved")

    def test_hourly_partial_coverage_never_implies_zero(self):
        a,p,b,end = [f"2026-10-01T{h:02d}:00Z" for h in range(7,11)]
        self.data.update(start=a, end=end, grain="hour", expected_peak=100,
                         controls=[a,b], rpm={a:5,p:100,b:5})
        self.detail.update(grain="hour", complete=False,
                           counts={a:{"steady":10}, p:{"steady":11,"new":500}, b:{"steady":10,"new":0}})
        self.assertEqual(self.result()["status"], "unresolved")

    def test_sampled_total(self):
        for flag in (True, None):
            with self.assertRaises(ValueError):
                investigate("demo", example() | dict(sampled=flag))

    def test_anonymous_residual(self):
        self.rows[P] = {"A":121,"B":88,"other":2}
        self.assertNotIn("largest_contributor", self.result())

    def test_new_caller(self):
        self.rows[P] = {"A":120,"B":5,"C":86}
        self.assertEqual(self.result()["largest_contributor"], "C")

    def test_duplicate_timestamp_cli(self):
        run = subprocess.run([sys.executable, "-B", str(SCRIPTS/"incident.py"), "demo"],
                             input=json.dumps(self.data).replace('"rpm": {', '"rpm": {"' + A + '": 100, '),
                             text=True, capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("Duplicate", run.stderr)

    def test_cli(self):
        run = subprocess.run([sys.executable, "-B", str(SCRIPTS/"incident.py"), "demo"],
                             input=json.dumps(self.data), text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout), self.result())
