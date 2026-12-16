"""Check the usage counter used by the share-usage skill.

Run from the repository root: python3 -m unittest discover -s tests -v
"""
import datetime
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/ta-skills/skills/share-usage/scripts"))
import usage  # noqa: E402

TODAY = datetime.date(2026, 11, 30)
INSTALLED = "/home/someone/.codex/plugins/cache/zendesk-ta/ta-skills/0.6.0/skills"


def chat(home, day, *lines):
    folder = Path(home) / "sessions" / f"{day.year}" / f"{day.month:02d}" / f"{day.day:02d}"
    folder.mkdir(parents=True, exist_ok=True)
    name = f"rollout-{day}-{len(list(folder.iterdir()))}.jsonl"
    (folder / name).write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")


def opened(skill):
    return {"type": "response_item", "payload": {"type": "custom_tool_call", "input": f"cat {INSTALLED}/{skill}/SKILL.md"}}


LISTING = {"type": "response_item", "payload": {"type": "message", "role": "developer", "content":
           f"`r8` = `{INSTALLED}`\n- ta-skills:stakeholders: updates (file: r8/stakeholders/SKILL.md)"}}
SECRET = {"type": "response_item", "payload": {"type": "message", "role": "user", "content": "Acme Corp renewal is at risk"}}


class Usage(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.before = os.environ.get("CODEX_HOME")
        os.environ["CODEX_HOME"] = self.home.name
        self.addCleanup(lambda: os.environ.pop("CODEX_HOME") if self.before is None
                        else os.environ.__setitem__("CODEX_HOME", self.before))

    def test_counts_chats_per_skill_inside_the_period_only(self):
        chat(self.home.name, TODAY, LISTING, SECRET, opened("stakeholders"), opened("stakeholders"))
        chat(self.home.name, TODAY - datetime.timedelta(days=3), LISTING, opened("stakeholders"), opened("technical-discovery"))
        chat(self.home.name, TODAY - datetime.timedelta(days=5), LISTING, SECRET)
        chat(self.home.name, TODAY - datetime.timedelta(days=45), LISTING, opened("council"))
        first, last, per_skill, chats = usage.count(days=30, today=TODAY)
        self.assertEqual((first, last), (datetime.date(2026, 11, 1), TODAY))
        self.assertEqual(per_skill, {"stakeholders": 2, "technical-discovery": 1})
        self.assertEqual(chats, 2)

    def test_a_skill_that_is_only_listed_is_not_counted(self):
        chat(self.home.name, TODAY, LISTING, SECRET)
        self.assertEqual(usage.count(days=30, today=TODAY)[2:], ({}, 0))

    def test_text_in_a_chat_never_becomes_a_reported_skill_name(self):
        mention = {"type": "response_item", "payload": {"type": "message", "role": "user", "content":
                   f"please look at {INSTALLED}/example-customer/SKILL.md"}}
        chat(self.home.name, TODAY, LISTING, mention)
        self.assertEqual(usage.count(days=30, today=TODAY)[2:], ({}, 0))

    def test_a_path_the_user_types_is_not_a_use_but_a_skill_called_by_name_is(self):
        typed = {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [
            {"type": "input_text", "text": f"I could not find {INSTALLED}/bro/SKILL.md, where is it?"}]}}
        chat(self.home.name, TODAY, LISTING, typed)
        self.assertEqual(usage.count(days=30, today=TODAY)[2:], ({}, 0))
        called = {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [
            {"type": "input_text", "text": f"<skill>\n<name>ta-skills:bro</name>\n<path>{INSTALLED}/bro/SKILL.md</path>\n---\nname: bro"}]}}
        chat(self.home.name, TODAY, LISTING, called)
        self.assertEqual(usage.count(days=30, today=TODAY)[2:], ({"bro": 1}, 1))

    def test_a_skill_used_today_in_an_old_chat_is_counted_today(self):
        old_day = TODAY - datetime.timedelta(days=40)
        now = dict(opened("council"), timestamp=TODAY.isoformat() + "T12:00:00+00:00")
        long_ago = dict(opened("stakeholders"), timestamp=old_day.isoformat() + "T12:00:00+00:00")
        chat(self.home.name, old_day, LISTING, long_ago, now)
        self.assertEqual(usage.count(days=30, today=TODAY)[2:], ({"council": 1}, 1))

    def test_a_listing_with_full_paths_is_still_not_a_use(self):
        listing = {"type": "response_item", "payload": {"type": "message", "role": "developer", "content":
                   f"- ta-skills:council (file: {INSTALLED}/council/SKILL.md)"}}
        state = {"type": "world_state", "payload": {"skills": f"{INSTALLED}/stakeholders/SKILL.md"}}
        chat(self.home.name, TODAY, listing, state)
        self.assertEqual(usage.count(days=30, today=TODAY)[2:], ({}, 0))

    def test_no_chat_records_gives_an_empty_count(self):
        self.assertEqual(usage.count(days=30, today=TODAY)[2:], ({}, 0))


if __name__ == "__main__":
    unittest.main()
