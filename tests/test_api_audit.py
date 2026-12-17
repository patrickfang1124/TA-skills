import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/api-audit/scripts"
sys.path.insert(0,str(SCRIPTS))
from audit import report
from review import evaluate, screen, throttle_scope


def sample():
    return dict(account="demo",product="Support",sync="current",requests=100,
                throttled=0,subscription=[20,200],ticket_updates=[99,100],
                **{"from":"2026-10-03","to":"2026-10-04"})


def focus():
    a = [1]*24
    a[6] = 27
    b = [0]*24
    b[6] = 20
    b[12:17] = [1]*5
    return sample() | {"hourly":[a[:],a[:]], "updates":[b[:],b[:]]}


class Audit(unittest.TestCase):
    def setUp(self):
        self.cur = sample()
        self.prev = self.cur | {"from":"2026-10-01","to":"2026-10-02","requests":200}

    def run_report(self, **optional):
        return report("demo", dict(current=self.cur,**optional))

    def test_partial_keeps_observations(self):
        self.cur["sync"] = "failed"
        result = self.run_report()
        self.assertIn("100 Support requests",result)
        self.assertIn("incomplete",result)
        self.assertIn("99/100",result)
        self.assertIn("Per ticket | Unknown",result)
        self.assertNotIn("insufficient",result)

    def test_known_429(self):
        self.cur["throttled"] = 1
        result = self.run_report()
        self.assertIn("1 HTTP 429",result)
        self.assertIn("1.0000%",result)
        self.assertNotIn("no reason",result)

    def test_affected_days(self):
        self.cur.update(throttled=3, daily=[50, 50], daily_429=[1, 2])
        self.assertIn("429s on 2 of 2 UTC days", self.run_report())
        self.cur["daily_429"] = [3, 0]
        self.assertIn("429s on 1 of 2 UTC days", self.run_report())

    def test_unverified_days_preserve_429_count(self):
        for patch in ({"daily_429": [3, None]}, {"daily_429": [2, 0]}, {"daily": [1, 99]},
                      {"daily": [49, 50]}, {"daily": None}, {"daily_429": [3]}, {"sync": "failed"}):
            self.cur.update(throttled=3, daily=[50, 50], daily_429=[3, 0], sync="current")
            self.cur.update(patch)
            result = self.run_report()
            self.assertIn("3 HTTP 429", result)
            self.assertNotIn("429s on", result)

    def test_missing_429(self):
        del self.cur["throttled"]
        result = self.run_report()
        self.assertIn("decision open",result)
        self.assertNotIn("0 rate-limited",result)

    def test_contradictory_totals(self):
        self.cur["throttled"] = 101
        with self.assertRaises(ValueError):
            self.run_report()

    def test_quota_independent(self):
        self.cur["ticket_updates"] = [300,300]
        self.assertIn("at or above", self.run_report())
        self.assertEqual(evaluate("02_ticket_pressure",dict(source="quota",account_updates_1m=300,account_limit=300)),"review")

    def test_both_exhausted(self):
        row = dict(source="response", complete=True, status=429, account_left=0, endpoint_left=0)
        self.assertIn("Both", throttle_scope(row))
        self.assertIn("unknown", throttle_scope(row | {"account_left":None}))
        self.assertEqual(screen({"01_endpoint_pressure":row}),{"01_endpoint_pressure":"review"})

    def test_scan_materiality(self):
        row=dict(source="workflow",complete=True,full_runs=2,records_read=1000000,changed=999999,
                 change_sync=True,reconciliation=False,unchanged_budget=50)
        self.assertEqual(evaluate("05_repeated_scan",row),"no_trigger")
        del row["unchanged_budget"]
        self.assertEqual(evaluate("05_repeated_scan",row),"insufficient")

    def test_account_required(self):
        self.cur["account"]="other"
        with self.assertRaises(ValueError):
            self.run_report()

    def test_prior_scope(self):
        for patch in ({"account":"other"},{"product":"Help Center"},{"to":"2026-10-03"},{"from":"2026-09-30"}):
            result = self.run_report(previous=self.prev | patch)
            self.assertNotIn("50.0%",result)
            self.assertIn("100 Support",result)

    def test_comparison(self):
        self.assertIn("50.0%",self.run_report(previous=self.prev))
        self.prev["requests"]=0
        self.assertNotIn("50.0%",self.run_report(previous=self.prev))

    def test_daily_mismatch(self):
        self.cur["daily"] = [50,51]
        self.assertNotIn("Median",self.run_report())

    def test_hourly(self):
        result = self.run_report(focus=focus())
        self.assertIn("06:00 UTC",result)
        self.assertIn("40 of 50",result)
        self.assertIn("54 of 100",result)

    def test_bad_hourly_is_local(self):
        self.cur["daily"]=[50,50]
        for patch in ({"account":"other"},{"requests":99},{"hourly":[[1]*23]*2},{"updates":[[100]*24]*2},{"to":"2026-10-05"}):
            result = self.run_report(focus=focus() | patch)
            self.assertNotIn("06:00 UTC",result)
            self.assertIn("100 Support",result)
        self.cur["daily"]=[49,51]
        self.assertNotIn("06:00 UTC",self.run_report(focus=focus()))

    def test_single_spike(self):
        f=focus()
        f["updates"][0]=[0]*24
        self.assertNotIn("06:00 UTC",self.run_report(focus=f))

    def test_cli(self):
        data = {"current":self.cur, "previous":self.prev, "focus":focus()}
        result = subprocess.run([sys.executable,"-B",str(SCRIPTS/"audit.py"),"demo"],
                                input=json.dumps(data),text=True,capture_output=True,check=True)
        self.assertEqual(result.stdout.strip(),report("demo",data).strip())

    def test_packaged_review_cli(self):
        fixture = Path(__file__).parent / "fixtures/api-audit-triggers.json"
        result = subprocess.run([sys.executable, "-B", str(SCRIPTS/"review.py")],
                                input=fixture.read_text(), text=True, capture_output=True, check=True)
        checks = json.loads(result.stdout)
        self.assertIn("HTTP 429", checks.pop("observation"))
        self.assertEqual(checks, {k: "review" for k in json.loads(fixture.read_text())})
