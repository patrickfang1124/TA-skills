"""Check that the billable-hours run log never lets a rerun repeat an action.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/billable-hours"
sys.path.insert(0, str(SKILL / "scripts"))
import run_log  # noqa: E402

WEEK = "2026-11-16"
PLAN = {
    "week": WEEK,
    "entries": [{"project": "Order lookup", "date": "2026-11-17"},
                {"project": "Order lookup", "date": "2026-11-18"},
                {"project": "Messaging", "date": "2026-11-18"}],
    "messages": [{"recipient": "Sam Lee"}],
}


def actions():
    keys = [run_log.entry_key(WEEK, e["project"], e["date"]) for e in PLAN["entries"]]
    return keys + [run_log.message_key(WEEK, m["recipient"]) for m in PLAN["messages"]]


class RunLog(unittest.TestCase):
    def setUp(self):
        self.log = Path(tempfile.mkdtemp()) / "hours.log.json"

    def test_keys_ignore_case_and_spacing(self):
        self.assertEqual(run_log.entry_key(WEEK, "Order  Lookup", "2026-11-17"),
                         run_log.entry_key(WEEK, "order lookup", "2026-11-17"))
        self.assertEqual(run_log.message_key(WEEK, "Sam Lee", "Messaging"),
                         run_log.message_key(WEEK, " sam  lee", "MESSAGING"))
        self.assertNotEqual(run_log.entry_key(WEEK, "Order lookup", "2026-11-17"),
                            run_log.entry_key(WEEK, "Order lookup", "2026-11-18"))

    def test_one_message_per_recipient_and_project_even_if_planned_twice(self):
        plan = dict(PLAN, messages=PLAN["messages"] * 2)
        run_log.start(self.log, WEEK)
        self.assertEqual(len([k for _, k in run_log.plan(run_log.load(self.log, WEEK), plan) if k.startswith("message")]), 1)

    def test_a_rerun_after_a_stop_at_any_point_repeats_nothing(self):
        keys = actions()
        # Each action goes started, then done. Stop after every possible step.
        steps = [(key, status) for key in keys for status in ("started", "done")]
        for stop in range(len(steps) + 1):
            with self.subTest(stop=stop):
                if self.log.exists():
                    self.log.unlink()
                run_log.start(self.log, WEEK)
                for key, status in steps[:stop]:
                    run_log.mark(self.log, WEEK, key, status)
                decisions = dict((k, d) for d, k in run_log.plan(run_log.load(self.log, WEEK), PLAN))
                last = dict(steps[:stop])
                for key in keys:
                    expected = {"done": "skip", "started": "hold", None: "todo"}[last.get(key)]
                    self.assertEqual(decisions[key], expected, key)

    def test_one_person_gets_one_message_however_their_projects_are_listed(self):
        self.assertEqual(run_log.message_key(WEEK, "Sam Lee", "Alpha, Beta"), run_log.message_key(WEEK, "sam lee", "Beta"))

    def test_marking_an_entry_needs_its_milestone(self):
        run_log.start(self.log, WEEK)
        with self.assertRaises(SystemExit):
            run_log.main(["mark", str(self.log), "--week", WEEK, "--kind", "entry", "--project", "Order lookup",
                          "--date", "2026-11-17", "--status", "started"])

    def test_saving_a_draft_does_not_count_as_submitting_it(self):
        plan = {"week": WEEK, "entries": [
            {"project": "Order lookup", "date": "2026-11-17", "milestone": "Build", "stage": "draft"},
            {"project": "Order lookup", "date": "2026-11-17", "milestone": "Build", "stage": "submit"}]}
        run_log.start(self.log, WEEK)
        draft = run_log.entry_key(WEEK, "Order lookup", "2026-11-17", "Build", "draft")
        run_log.mark(self.log, WEEK, draft, "done")
        decisions = [d for d, _ in run_log.plan(run_log.load(self.log, WEEK), plan)]
        self.assertEqual(decisions, ["skip", "todo"])

    def test_two_milestones_on_one_project_and_day_are_two_actions(self):
        plan = {"week": WEEK, "entries": [
            {"project": "Order lookup", "date": "2026-11-17", "milestone": "Build"},
            {"project": "Order lookup", "date": "2026-11-17", "milestone": "Testing"}]}
        run_log.start(self.log, WEEK)
        self.assertEqual(len(run_log.plan(run_log.load(self.log, WEEK), plan)), 2)

    def test_marking_without_a_log_is_refused(self):
        with self.assertRaises(ValueError):
            run_log.mark(self.log, WEEK, run_log.entry_key(WEEK, "Order lookup", "2026-11-17"), "started")
        self.assertFalse(self.log.exists())

    def test_a_blocked_action_is_held_for_the_ta(self):
        run_log.start(self.log, WEEK)
        run_log.mark(self.log, WEEK, actions()[0], "blocked", "milestone unavailable")
        self.assertEqual(run_log.plan(run_log.load(self.log, WEEK), PLAN)[0][0], "hold")

    def test_a_missing_log_holds_everything(self):
        self.assertTrue(all(d == "hold" for d, _ in run_log.plan(None, PLAN)))

    def test_start_keeps_an_existing_log(self):
        run_log.start(self.log, WEEK)
        run_log.mark(self.log, WEEK, actions()[0], "done")
        run_log.start(self.log, WEEK)
        self.assertEqual(run_log.plan(run_log.load(self.log, WEEK), PLAN)[0][0], "skip")

    def test_a_log_for_another_week_is_refused(self):
        run_log.start(self.log, WEEK)
        with self.assertRaises(ValueError):
            run_log.load(self.log, "2026-11-23")


if __name__ == "__main__":
    unittest.main()
