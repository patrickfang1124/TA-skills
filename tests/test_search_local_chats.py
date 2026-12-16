"""Check the local chat search shared by customer-brief and billable-hours.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import io
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "plugins/ta-skills/skills/customer-brief"
sys.path.insert(0, str(SKILL / "scripts"))
import search_local_chats  # noqa: E402


def run(*args):
    out = io.StringIO()
    with redirect_stdout(out):
        search_local_chats.main(list(args))
    return json.loads(out.getvalue())


def chat(folder, name, *messages):
    path = folder / "sessions" / "2026" / (name + ".jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [{"type": "session_meta", "payload": {"id": name, "source": "cli"}}]
    for stamp, text in messages:
        lines.append({"timestamp": stamp, "payload": {"type": "user_message", "message": text}})
    path.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")


class SearchLocalChats(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def test_limited_search_returns_the_latest_instant_across_time_zones(self):
        chat(self.home, "one", ("2026-11-18T00:15:00+02:00", "Acme draft"),
             ("2026-11-17T23:15:00Z", "Acme sent"))
        result = run("--query", "Acme", "--codex-home", str(self.home), "--limit", "1")
        self.assertEqual(result["matches"][0]["excerpt"], "Acme sent")
        self.assertTrue(result["truncated"])

    def test_index_alone_cannot_prove_a_search_ran(self):
        db = sqlite3.connect(self.home / "state_1.sqlite")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE threads (id, rollout_path, source, title, first_user_message)")
        db.execute("INSERT INTO threads VALUES ('old', ?, 'cli', 'Acme', '')", (str(self.home / "missing.jsonl"),))
        db.commit()
        result = run("--query", "Acme", "--codex-home", str(self.home))
        self.assertFalse(result["searched"])
        self.assertTrue(result["not_searched_reason"])
        chat(self.home, "current", ("2026-11-17T23:15:00Z", "Acme sent"))
        partial = run("--query", "Acme", "--codex-home", str(self.home))
        self.assertTrue(partial["searched"])
        self.assertEqual(partial["coverage"]["unreadable_chats"], 1)
        self.assertEqual(partial["total_matches"], 1)

    def test_timestamps_parse_on_python_39(self):
        for value in ("2026-11-17T15:04:05Z", "2026-11-17T15:04:05.1Z", "2026-11-17T15:04:05.1234567+00:00",
                      1763391845, 1763391845000):
            with self.subTest(value=value):
                self.assertIsNotNone(search_local_chats.parse_timestamp(value))
        for value in (None, "", "yesterday", "2026-11-17T15:04:05", True):
            with self.subTest(value=value):
                self.assertIsNone(search_local_chats.parse_timestamp(value))

    def test_finds_an_alias_and_redacts_secrets(self):
        chat(self.home, "a", ("2026-11-17T15:00:00Z", "Acme order API key: sk-abcdefghijklmnopqrstu"))
        result = run("--query", "acme", "--codex-home", str(self.home), "--timezone", "UTC")
        self.assertTrue(result["searched"])
        self.assertEqual(result["total_matches"], 1)
        self.assertNotIn("sk-abcdefghijklmnopqrstu", result["matches"][0]["excerpt"])

    def test_defaults_to_this_computers_time_zone(self):
        chat(self.home, "a", ("2026-11-17T12:00:00Z", "Acme"))
        result = run("--query", "Acme", "--codex-home", str(self.home))
        self.assertEqual(result["period"]["timezone"], str(datetime.now().astimezone().tzinfo))

    def test_date_window_filters_by_local_date(self):
        chat(self.home, "a", ("2026-11-17T12:00:00Z", "Acme one"), ("2026-11-20T12:00:00Z", "Acme two"))
        result = run("--since", "2026-11-17", "--through", "2026-11-18", "--codex-home", str(self.home),
                     "--timezone", "UTC")
        self.assertEqual([m["local_date"] for m in result["matches"]], ["2026-11-17"])

    def test_a_result_cut_at_the_limit_says_it_is_partial(self):
        chat(self.home, "busy", *[("2026-11-17T15:%02d:00Z" % minute, "note %d" % minute) for minute in range(30)])
        result = run("--since", "2026-11-17", "--through", "2026-11-17", "--timezone", "UTC", "--codex-home", str(self.home))
        self.assertEqual((result["total_matches"], len(result["matches"]), result["truncated"]), (30, 12, True))
        self.assertTrue(any("partial" in warning for warning in result["warnings"]))
        whole = run("--since", "2026-11-17", "--through", "2026-11-17", "--timezone", "UTC", "--limit", "500",
                    "--codex-home", str(self.home))
        self.assertEqual((len(whole["matches"]), whole["truncated"]), (30, False))

    def test_it_searches_the_profile_in_use_and_hides_json_style_secrets(self):
        import os
        chat(self.home, "work", ("2026-11-17T15:00:00z", 'Acme config {"password": "fictional-demo-only"}'))
        before = os.environ.get("CODEX_HOME")
        os.environ["CODEX_HOME"] = str(self.home)
        try:
            result = run("--query", "Acme", "--since", "2026-11-17", "--through", "2026-11-17", "--timezone", "UTC")
        finally:
            if before is None:
                del os.environ["CODEX_HOME"]
            else:
                os.environ["CODEX_HOME"] = before
        self.assertEqual(result["total_matches"], 1)
        self.assertNotIn("fictional-demo-only", json.dumps(result))

    def test_reports_not_searched_when_there_are_no_chats(self):
        result = run("--query", "Acme", "--codex-home", str(self.home / "missing"))
        self.assertFalse(result["searched"])
        self.assertIn("no Codex chat folder", result["not_searched_reason"])


if __name__ == "__main__":
    unittest.main()
